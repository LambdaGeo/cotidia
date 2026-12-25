# Desempenho: como medimos e o que mudou

Este documento guarda o método usado em dezembro de 2026 para achar o que fica lento com o
crescimento dos dados, os números antes e depois das correções e como repetir a medição. O
porquê de cada correção está no [ADR 0097](adr/0097-desempenho-com-muitos-dados.md); aqui fica o
como.

## Por que medir com dados falsos

Com o volume real de hoje (cerca de 300 registros no servidor de uso pessoal), toda página responde em menos de 0,12 s e
nada aparece. Os problemas só surgem quando os dados crescem, então simulamos alguns anos de
uso num banco à parte e medimos ali. Nenhum dado real entra nessa medição.

## O método, em quatro passos

1. **Gerar os dados** com [`scripts/desempenho/semear.py`](../scripts/desempenho/semear.py), num
   banco vazio. Há duas escalas:
   - `ESCALA=hoje`: perto do volume atual (150 itens, 6 pessoas, 380 sessões).
   - `ESCALA=grande`: alguns anos de uso. 15 mil itens no catálogo, 8 mil autores, 300
     pessoas; na conta "eu", 600 itens, 5 mil sessões em 3 anos, 1.500 cartões, seguindo 100
     pessoas e 30 coleções de 40 entradas.
   Usamos PostgreSQL ([ADR 0095](adr/0095-postgresql-opcional-no-servidor.md)), o banco do
   servidor, mas o script também roda no SQLite.
2. **Medir as páginas no servidor** com [`medir.py`](../scripts/desempenho/medir.py): para 23
   páginas, logado como "eu", ele mostra o número de consultas SQL, o tempo mediano de 5
   acessos (depois de um para aquecer) e o tamanho do HTML. Com `DETALHE=40`, nas páginas
   com mais de 40 consultas, lista as que se repetem: é assim que aparece uma consulta feita
   uma vez por linha da lista (o problema "N+1").
3. **Separar SQL de Python** com [`perfil.py`](../scripts/desempenho/perfil.py) nas páginas
   lentas: mostra quanto do tempo foi banco, as 3 consultas mais caras e as funções do app
   que mais pesaram (cProfile). Isso decide onde mexer: na consulta ou no template.
4. **Medir no celular** com o Lighthouse (perfil padrão: celular simulado em 4G lento), com
   o app rodando em `AT_DEBUG=0`, para ver o que a pessoa sente: tempo até aparecer algo
   (FCP), bytes transferidos, número de elementos na página e a nota.

Também conferimos a concorrência: uma página lenta não travou as outras no uvicorn.

### Um detalhe que custou tempo

`CaptureQueriesContext` mostra 0 consultas com o `Client` de teste, porque o sinal
`request_started` limpa o registro de consultas no começo de cada requisição. Os scripts usam
`connection.execute_wrapper`, que vê cada consulta de verdade.

## O que achamos e o que mudou

Na base grande, em PostgreSQL 16. Detalhes da solução de cada um no ADR 0097.

| problema | causa | correção | antes | depois |
|---|---|---|---|---|
| Coleção lenta | a tag `topicos_sugeridos` rodava uma vez por entrada, e `topicos_em_uso` juntava numa consulta as ligações tópico–item e tópico–cartão, multiplicando as linhas (130 ms por chamada) | calcular uma vez por página, contando itens e cartões em duas consultas e somando em Python | 5,8 s, 228 consultas | 0,38 s, 190 consultas |
| Cartões e Editar item | a mesma consulta de tópicos | idem | 0,6 s e 0,32 s | 0,24 s e 0,05 s |
| Caderno sem limite | abria com todas as anotações | abre nos últimos 90 dias, "tudo" a um toque; se o período estiver vazio, mostra tudo | 5,2 MB de HTML, 1,5 s; no celular, 27 s até aparecer algo, nota 25 | 456 KB (53 KB comprimido), 0,13 s; no celular 0,9 s, nota 100 |
| Peso fixo de toda página | 108 KB de CSS dentro do `base.html` e nenhuma compressão (o uvicorn não comprime e o `tailscale serve` só repassa) | CSS num arquivo estático com hash e cache de um ano (WhiteNoise) e `GZipMiddleware` | Início no celular: 414 KB, 2,9 s, nota 89; Progresso: 154 KB, 1,5 s | Início: 42 KB, 0,9 s, nota 100; Progresso: 37 KB, 0,9 s |
| Biblioteca (Meus itens) sem paginação | 600 itens viram 10 mil elementos na página | **ainda em decisão**: muda a tela, terá ADR próprio | 864 KB, 0,28 s; no celular 3,7 s, nota 76 | — |

O JavaScript embutido (25 KB, 6 KB comprimido) ficou no `base.html`: parte dele usa variáveis
do template, e juntá-lo num arquivo faria um erro num trecho parar todos os outros.

### O que ainda cresce com os dados

Rápido hoje, mas vale olhar de novo na próxima medição:

- Coleção: ainda 3 consultas pequenas por entrada (tópicos do contexto de cada item).
- Amigos: 2 consultas por pessoa seguida (0,18 s com 100).
- Coleções: 4 consultas por coleção (0,13 s com 30).

## Como medir de novo

Use sempre um banco novo e vazio, **nunca o da VM**: o `semear.py` cria contas com a mesma
senha conhecida. Com SQLite basta um arquivo temporário:

```bash
python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev,postgres]"
export AT_BANCO=/tmp/medir/teste.db            # ou AT_BANCO_URL=postgres://... (banco vazio)
export AT_DEBUG=0 AT_HOSTS=testserver,localhost AT_CHAVE_SECRETA=$(openssl rand -hex 32)
mkdir -p /tmp/medir && python manage.py migrate

ESCALA=grande python manage.py shell < scripts/desempenho/semear.py    # alguns minutos
python manage.py shell < scripts/desempenho/medir.py
DETALHE=40 python manage.py shell < scripts/desempenho/medir.py        # com as repetidas
PAGS=colecao,caderno python manage.py shell < scripts/desempenho/perfil.py
```

`AT_DEBUG=0` importa: com o modo de depuração ligado, o Django guarda cada consulta e os
tempos ficam piores do que no servidor. Por isso também a chave secreta e o `testserver` em
`AT_HOSTS`, que o modo de produção exige.

Para o Lighthouse, suba o app com os mesmos dados (`python manage.py collectstatic --noinput`
e `uvicorn config.asgi:application`), entre como "eu" (senha em `semear.py`) e rode, por
exemplo, `npx lighthouse http://localhost:8000/caderno/ --only-categories=performance
--extra-headers='{"Cookie":"sessionid=..."}'`, com o `sessionid` copiado do navegador.

Compare com as tabelas acima. Uma página nova ou um recurso que liste coisas (itens, pessoas,
anotações) é o candidato natural a medir antes de ir para a VM.
