# 0072 — Aba Estudo do item enxuta; ações no ⋯

- Status: Aceita
- Data: 2026-12-06

## Contexto

A análise de usabilidade de 06/12 (heurísticas de Nielsen H4 e H8, lei de Hick) achou a aba
Estudo do item com cinco recolhíveis seguidos (alterar progresso, lançar sessão, calendário,
histórico, meta do hábito), todos com o mesmo peso, e três jeitos de mostrar "mais opções"
no app: o menu ⋯, o link com ▸ e o "+ algo · mudar".

## Decisão

- À vista na aba: tempo e semana, **Começar / Foco**, **Abrir**, meta e força do hábito
  (práticas e itens com meta), a **barra de progresso** com "alterar progresso" junto dela e o
  **calendário** (sempre aberto, com "Últimos 6 meses · N dias com estudo").
- No **⋯ do item**, acima das ações de sempre e separadas por uma linha:
  - **Lançar uma sessão feita** → a página geral (`sessoes/nova/?item=…`), que passa a ter
    "Parei em (opcional)";
  - **Sessões deste item** → Progresso › Sessões filtrado pelo item (3 meses);
  - **Meta do hábito…** (livros e cursos sem meta) → abre o formulário no fim da aba.
- O formulário próprio de lançar sessão e a tabela de histórico saem da aba.

## Consequências

- A aba mostra o que se usa todo dia; o resto fica a um toque no ⋯, o mesmo lugar das
  outras ações do item.
- Um jeito a menos de esconder opções; o "▸" fica só onde o conteúdo pertence ao bloco
  (alterar progresso, junto da barra).
