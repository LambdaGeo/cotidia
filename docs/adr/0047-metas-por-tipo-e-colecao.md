# 0047 — Metas da semana por tipo e por coleção

- Status: aceito
- Data: 2026-12-04

## Contexto

A meta da semana era uma só, do estudo todo ("3 dias"). Itens podiam ter a sua
("Busuu: 7 dias"), mas não dava para dizer "quero ler livros 3 h por semana" ou
"Inglês 5 dias". O filtro do gráfico (ADR 0046) já separa tudo, tipo, coleção e item.

## Decisão

- Novo modelo `MetaRecorte` (usuário, recorte, tipo, valor), com o mesmo recorte do
  filtro: `t:<tipo>` ou `c:<coleção>`. Medida em **dias** ou **horas** (guardadas em
  minutos, como a meta de Tudo).
- A meta de **Tudo** continua em `MetaEstudo`, e a de **item** continua em
  `Registro.meta_semanal`; nada migra.
- No Progresso, o cartão da 🔥 lista a de Tudo e as dos recortes, cada uma com
  "feito de meta", ✓ e barra; a de recorte tem ⋯ → Remover.
- As metas de **item** (hábitos) não entram na lista: com muitos hábitos, ela viraria
  uma parede de barras, e o Início já os mostra dia a dia. No Progresso viram uma linha:
  "Hábitos: N de M no ritmo esta semana · Início ›". "No ritmo" = cumprido ou ainda
  possível até domingo (dias feitos + dias que restam, contando hoje se ainda não houve
  sessão). Início responde "o que falta hoje?"; Progresso, "como foi a semana?".
- Um formulário numa linha: `[n] [dias|horas] de [Tudo | tipo | coleção] [Salvar]`.
  Salvar de novo no mesmo recorte troca a meta.
- No máximo **5** metas além da de Tudo, para não virar cobrança.
- A **sequência** continua seguindo só a meta de Tudo.
- Com o gráfico filtrado, o ✓ das semanas aparece quando o recorte (ou item) tem meta.
- Exportação e importação levam as metas; a coleção vai pelo nome.

## Consequências

- "Quero ler livros" vira uma meta visível, sem mexer na sequência.
- Coleção apagada leva a meta junto (limpa na próxima visita ao Progresso).
- O "mínimo por dia" (só conta como dia a partir de X min) fica para depois.

## Adendo (2026-12-06): linha dos hábitos em palavras

"2 de 3 no ritmo esta semana · 2 cumpridos" era difícil de ler. A linha passa a dizer só o que foi
cumprido: "2 de 3 cumpridos esta semana". Uma primeira versão também contava o que "ainda dá
até domingo" e o que "não dá mais"; ficou pesado e negativo, e o detalhe de cada hábito já
está no Início.
