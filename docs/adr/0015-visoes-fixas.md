# 0015. Três visões fixas (Cards, Tabela, Kanban), lembradas por página

- **Status:** Aceita
- **Data:** 2026-11-28

## Contexto

Inspirado no Notion, a pessoa queria ver os itens de formas diferentes. Visões configuráveis à la Notion (escolher colunas, agrupar por qualquer campo, várias visões com nome) multiplicariam a complexidade.

## Decisão

Oferecer três visões fixas em Meus itens e nas coleções: **Cards**, **Tabela** (colunas ordenáveis; status ordenado pelo fluxo de estudo; itens sem nota por último) e **Kanban** (colunas por estado; nos projetos, por situação). No kanban, mover cartões arrastando (no computador, via `fetch` com CSRF) ou pelo menu "mover para…", que funciona em qualquer tela e até sem JavaScript. A visão escolhida fica salva **no perfil, por página** (`{"meus": "tabela", "colecao:12": "kanban"}`), valendo em qualquer aparelho.

## Consequências

- Cobertura dos casos de uso reais sem um motor de visões.
- Editar seção, nota e ordem continua sendo feito na visão Cards.

## Alternativas consideradas

- **Visões configuráveis:** poder demais para o problema.
- **Guardar a visão na sessão do navegador:** não acompanharia a pessoa entre aparelhos.
