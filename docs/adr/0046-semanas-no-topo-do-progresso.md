# 0046 — "Esta semana" e as 12 semanas no topo do Progresso, com filtro

- Status: aceito
- Data: 2026-12-04

## Contexto

O gráfico "Minutos por semana" ficava no meio do Progresso, depois da Constância e do
resumo do ano, e só mostrava o total. No Strava, a tela de progresso abre com
"Esta semana" (distância, tempo, elevação), um gráfico das últimas 12 semanas e um
seletor de esporte. A pergunta de quem estuda é parecida: "quanto inglês fiz por semana?".

## Decisão

- O Progresso abre com um cartão **Esta semana**: tempo, sessões e dias (de 7), e
  abaixo as **barras das últimas 12 semanas**, com média e "ver como tabela".
- Um seletor **Tudo ▾** filtra o cartão e o gráfico por **tipo** (Livros, Práticas…),
  **coleção** (ex.: Inglês) ou **item** (os 12 mais estudados nas últimas 12 semanas).
  Vai na URL (`?ver=t:pratica`, `c:<id>`, `i:<id>`); valor estranho ou alheio mostra tudo.
- Com filtro, o ✓ de meta some: a meta da semana vale para o estudo todo.
- Barras, não linha: cada semana é um total separado; a linha sugere uma continuidade
  que não existe.
- O cartão da 🔥 sequência vem logo depois e passa a dizer "Meta da semana".

## Consequências

- O que mais se olha fica no topo, sem rolar.
- `estudo._semanas` ganhou um filtro opcional e a contagem de sessões; a sequência
  continua usando o total.
- Uma versão menor no Início fica para depois, se fizer falta.

## Adendo (2026-12-04)

- A **ofensiva** (com a lista de metas) sobe para o topo da aba Semana; "Esta semana" e o
  gráfico vêm logo depois. A ofensiva é o que motiva; o gráfico é o detalhe.
- A **média** conta a partir da primeira semana com estudo: quem começou há pouco não vê
  "média 0 min por semana". Sem semana anterior com estudo, a média não aparece.
