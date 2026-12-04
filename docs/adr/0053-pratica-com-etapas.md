# 0053 — Prática pode acompanhar etapas (seção 3 de 8)

- Status: aceito
- Data: 2026-12-04

## Contexto

A prática (ADR 0024) foi pensada sem fim: Duolingo, conversa com IA. Por isso não tinha
"onde estou / total". Mas os cursos do Duolingo e do Busuu têm seções e unidades, e saber
"estou na seção 3 de 8" dá a mesma sensação de avanço de um livro.

## Decisão

- Prática passa a ter o mesmo "📏 acompanhar etapas (ex.: seção 3 de 8)" dos outros tipos,
  recolhido e opcional. A unidade padrão da prática é **seções**; entra a medida
  **unidades**.
- Com total definido, "Lançar uma sessão feita" e o encerramento do cronômetro pedem "parei
  em", como nos outros tipos.
- Prática continua sem "concluído" no progresso da coleção.

## Consequências

- Prática mostra só "Faltam N seções", sem estimativa de tempo: o ritmo varia demais
  (uma seção do Duolingo pode levar uma semana). Ver o adendo da ADR 0024.
