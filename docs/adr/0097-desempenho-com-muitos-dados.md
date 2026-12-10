# 0097. Desempenho com muitos dados: tópicos por página, Caderno em 3 meses, CSS em arquivo e gzip

- Status: Aceita
- Data: 2026-12-10
- Relacionadas: 0006 (tópicos), 0026 (PWA), 0061 (Caderno), 0095 (PostgreSQL)

## Contexto e problema

Nenhum teste media velocidade. Com os 289 registros de hoje, toda página responde em menos
de 0,12 s, mas o volume cresce com o uso. Para saber o que quebra primeiro, geramos dados
falsos de alguns anos de uso (15 mil itens no catálogo, 300 pessoas; numa conta, 600 itens,
5 mil sessões, 1.500 cartões e 30 coleções de 40 entradas) num PostgreSQL e medimos 22
páginas: consultas, tempo no servidor, tamanho do HTML e, no Lighthouse, o celular em 4G
lento. Os scripts estão em `scripts/desempenho`, e o método, em
[docs/desempenho.md](../desempenho.md).

Os quatro problemas encontrados:

1. **Coleção: 5,8 s e 228 consultas.** O campo de tópicos de cada entrada recalculava os
   tópicos mais usados. A consulta juntava, numa só, as ligações tópico–item e
   tópico–cartão; as linhas se multiplicam (130 ms por chamada) e ela rodava 40 vezes.
   A mesma consulta pesava em Editar item (0,32 s) e Cartões (0,6 s).
2. **Caderno sem limite.** Abria com todas as anotações: 5,2 MB de HTML, 1,5 s no servidor,
   27 s até aparecer algo no celular (nota 25 no Lighthouse).
3. **Peso fixo de toda página.** O `base.html` trazia 108 KB de CSS dentro do HTML, e nada
   comprimia as respostas (o uvicorn não comprime e o `tailscale serve` só repassa). A página
   mais leve tinha 154 KB e levava 1,5 s para aparecer no celular.
4. **Biblioteca sem paginação.** Com 600 itens, 10 mil elementos e 3,7 s no celular.

## Opções consideradas

- Para 1: guardar em cache entre requisições (exige invalidar ao editar tópicos; descartada)
  ou **calcular uma vez por página e contar itens e cartões em consultas separadas
  (escolhida)**.
- Para 2: paginar (muda a leitura, que é contínua, por dia) ou **abrir nos últimos 3 meses,
  com "tudo" a um toque (escolhida)**.
- Para 3: comprimir no proxy (depende de como cada um publica o app) ou **comprimir no
  Django e servir o CSS como arquivo estático versionado (escolhida)**. O JavaScript
  embutido (25 KB, 6 KB comprimido) ficou onde está: parte dele usa variáveis do template, e
  juntá-lo num arquivo faria um erro num trecho parar todos os outros.
- Para 4: muda a tela; fica para uma decisão própria.

## Decisão

- **Tópicos sugeridos.** `topicos_em_uso` conta as ligações tópico–item e tópico–cartão em
  duas consultas agrupadas e soma em Python; a ordem não muda (mais usados, depois nome).
  A tag `topicos_sugeridos` guarda o resultado na requisição: numa coleção, ele sai uma vez.
- **Caderno.** Sem `periodo` na URL, abre nos últimos 90 dias. Se não houver nada nesse
  período, mostra tudo, para não exibir uma página vazia a quem tem anotações antigas.
  `?periodo=tudo` (e o `?periodo=` dos links antigos) mostra tudo; o filtro por um item
  também abre com tudo, porque um item tem poucas anotações. O `.md` baixado segue o período
  da tela; sem período, continua levando tudo.
- **CSS.** Saiu do `base.html` para `tracker/static/tracker/cotidia.css`. Na imagem Docker,
  o `collectstatic` roda com `AT_ESTATICOS_COM_HASH=1` e usa o
  `CompressedManifestStaticFilesStorage` do WhiteNoise: o nome do arquivo leva o hash do
  conteúdo e vai com `Cache-Control: immutable` de um ano, além da versão `.gz`. Depois, o
  servidor liga esse modo ao achar o manifesto (`staticfiles.json`). Sem ele
  (desenvolvimento, testes, desktop), os nomes continuam simples.
- **Compressão.** `GZipMiddleware` no topo da pilha. O Django já acrescenta bytes aleatórios
  às respostas comprimidas contra o ataque BREACH, e o token CSRF muda a cada página.

## Consequências

Na mesma base grande, medindo de novo:

| página | antes | depois |
|---|---|---|
| Coleção (40 entradas) | 5,8 s, 228 consultas | 0,38 s, 190 consultas |
| Caderno | 1,5 s, 5,2 MB | 0,13 s, 456 KB (53 KB comprimido) |
| Cartões | 0,6 s | 0,24 s |
| Editar item | 0,32 s | 0,05 s |
| Progresso no celular (Lighthouse) | 154 KB, 1,5 s, nota 100 | 37 KB, 0,9 s, nota 100 |
| Caderno no celular | 5,2 MB, 27 s, nota 25 | 53 KB, 0,9 s, nota 100 |
| Início no celular | 414 KB, 2,9 s, nota 89 | 42 KB, 0,9 s, nota 100 |

- A coleção ainda faz 3 consultas pequenas por entrada (os tópicos do contexto de cada item).
- Mudar o CSS exige rodar `collectstatic` de novo, o que a imagem Docker já faz a cada build.
- Ficam pendentes a paginação da Biblioteca e duas páginas que crescem com o número de
  pessoas ou coleções, ainda rápidas: Amigos (2 consultas por pessoa seguida, 0,18 s com 100)
  e Coleções (4 por coleção, 0,13 s com 30).
