# 0130. Filtro da Biblioteca com escolha múltipla

- **Status:** Proposta
- **Data:** 2026-12-24
- **Relacionadas:** 0048 (filtros no celular), 0109 (filtro de visibilidade), 0114 e seu adendo
  ("Produzindo" como botão de ligar e desligar)

## Contexto

Depois que Produção virou um botão de ligar e desligar, a pessoa perguntou se os outros grupos
deveriam mudar também e se o "Todos" deveria sair. A análise de usabilidade de 24/12/2026 achou
sete problemas no filtro; os maiores eram abrir o painel do celular uma vez para cada escolha,
não haver jeito de limpar tudo de uma vez, "Tudo" e "Todos" para a mesma ideia e Visibilidade
funcionando de um jeito no celular e de outro no computador. O caso de uso que decidiu foi ver
Artigos e Livros juntos, que a escolha única não permite.

## Decisão

1. **Várias escolhas em Tipo, Status e Visibilidade.** Cada ficha marca ou desmarca. Nada
   marcado num grupo mostra todos daquele grupo, então "Tudo" e "Todos" saem. Públicos e
   Privados marcados juntos valem como nenhum marcado.
2. **Na URL**, os três parâmetros aceitam vários valores (`tipo=artigo&tipo=livro`). Valores
   desconhecidos são ignorados. Um link antigo com um valor só continua valendo.
3. **Painel do celular como formulário.** As fichas são caixas de marcar com ✓. As escolhas só
   valem ao tocar **Mostrar**, então dá para combinar vários grupos numa abertura. **Limpar**, no
   topo, aparece quando há filtro: desmarca tudo e liga Produzindo. Uma linha diz "Nada marcado
   num grupo mostra todos."
4. **Produção continua interruptor** (ADR 0114, adendo). Ligado põe as obras na lista, como uma
   ficha marcada. No formulário, a chave manda "0" e "" quando ligada e só "0" quando desligada;
   vale o último valor.
5. **Computador no mesmo modelo.** Nas faixas, cada toque marca ou desmarca (`aria-pressed`).
   "Limpar filtros" aparece no fim da linha quando há filtro.
6. **Resumo do botão "Filtrar".** Até dois valores de um grupo aparecem juntos ("Artigos +
   Livros · Em andamento"); três ou mais viram a contagem ("3 tipos"), para não cortar.
7. **Filtro lembrado.** A sessão guarda listas nos três grupos. O formato antigo, um texto por
   grupo, é lido como lista de um.
8. **Contagens.** Ficam como antes: Tipo conta a biblioteca inteira; Status conta dentro dos
   tipos, da visibilidade e de Produção; Visibilidade, dentro dos status.

## Consequências

- Sem migração. No servidor, `git pull` e reiniciar.
- Com dois status marcados, a capa volta a mostrar o status de cada item; com um só, não repete.
- `servicos.meus_registros` aceita um valor ou uma lista em status, tipo e visibilidade.

## Alternativas consideradas

- **Manter uma escolha por grupo e só dar Mostrar e Limpar ao painel.** Resolve abrir o painel
  várias vezes, mas não junta Artigos e Livros.
- **Tudo como interruptor, igual a Produção.** Ver "só livros" exigiria desligar os outros tipos
  um por um; o uso mais comum ficaria o mais trabalhoso.
- **Tirar o "Todos" mantendo a escolha única.** Sem o "Todos", não haveria como voltar a todos
  num grupo.
- **Contagens de Tipo que acompanham os outros filtros.** Útil, mas fica para depois; muda o que a
  faixa do computador mostra hoje.

## Adendo (2026-12-24): tudo marcado por padrão

Ao usar o filtro no servidor, a pessoa esperou o contrário: "para mostrar tudo por padrão deveria
estar tudo selecionado; se nada está selecionado, não deveria mostrar nada". A avaliação de UX do
mesmo dia (rodada 43) apontou ainda que a frase "Nada marcado num grupo mostra todos" explicava
uma regra que o painel deveria mostrar sozinho. Ela escolheu **tudo marcado**.

1. **As fichas começam marcadas.** Sem filtro, todas aparecem marcadas no painel do celular e nas
   faixas do computador; desmarcar esconde. Um grupo sem nada marcado **não mostra nada**.
2. **"Desmarcar todos" / "Marcar todos"** em cada grupo (no celular, com JavaScript; no computador,
   um link no fim da faixa). Ver só livros leva dois toques.
3. **Na URL**, continua valendo "sem parâmetro = todos". O novo valor `nenhum` quer dizer "nada
   marcado" (`tipo=nenhum`). O painel manda `opcoes_<grupo>` com as fichas que estavam à vista; o
   servidor troca "todas marcadas" por "sem parâmetro" e "nenhuma" por `nenhum`, e redireciona
   para a URL limpa. Links antigos continuam valendo.
4. **"Mostrar N itens"**: o painel conta, enquanto a pessoa marca, quantos itens vão aparecer
   ("Nenhum item" desabilita o botão). A conta usa só tipo, status, visibilidade e produção dos
   itens da busca atual, sem títulos.
5. **"Limpar"** volta a tudo marcado e também tira a busca, o tópico e a coleção da lupa. A lista
   sem resultado diz "Nenhum item com esses filtros." e oferece "Limpar filtros".
6. **O painel cabe na tela**: altura máxima e "Mostrar" fixo no fim dele, no celular pequeno.

Alternativa descartada outra vez: manter "nada marcado = todos" e só trocar a frase por "Tipo:
todos". Resolvia a explicação, mas não a expectativa de quem abre o painel pela primeira vez.

## Adendo de 25/12/2026: grupo Autoria

O filtro ganha o grupo Autoria, com as fichas "Minhas publicações" e "Outras obras", as duas
marcadas no começo, como os outros grupos. Desmarcar "Minhas publicações" lista só o que não é
da pessoa; desmarcar "Outras obras" lista só as suas. Contam como suas as obras em que o autor
ligado à conta ("Sou eu", ADR 0090) está entre os autores. O grupo só aparece para quem tem
alguma obra sua na Biblioteca. Um interruptor como o de Produzindo foi descartado porque só
cobriria "só as minhas", e o pedido era também ver o que não é seu.

### Correção do mesmo dia: botão "Minhas publicações"

Sérgio preferiu que a autoria funcione como o Produzindo: um botão "Minhas publicações", ligado
por padrão. Ligado inclui as suas obras; desligado (`minhas=0`) as esconde, e a lista fica só com
o que não é dele. As fichas "Minhas publicações" e "Outras obras" saíram. Os dois botões ficam
juntos em "Suas obras" no painel do celular e na mesma linha no computador; o resumo do botão
mostra "Publicações ocultas".
