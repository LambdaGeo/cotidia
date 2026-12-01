# 0037: Meta semanal por prática (hábito)

- Status: aceito
- Data: 2026-12-01

## Contexto

Apps de hábito (Streaks, Loop) dão uma frequência a cada hábito. Aqui só havia a meta global de dias de estudo por semana. Com o tipo Prática (ADR 0031), Duolingo e Gemini são hábitos de fato, com ritmos diferentes: um todo dia, o outro 3× por semana.

Cogitamos registrar a sessão com um toque ("✓ fiz hoje", com duração padrão), mas a ideia foi descartada. A duração varia muito (3 minutos num dia, 20 no outro), e o cronômetro já atende bem.

## Decisão

- `Registro.meta_semanal` (1–7, onde 7 significa "todo dia"). O campo **Meta** só aparece na página de itens do tipo Prática.
- A meta conta os **dias com sessão** na semana (de segunda a domingo). Várias sessões no mesmo dia contam uma vez.
- As **bolinhas da semana** (feito, hoje, futuro e a contagem "2/3") aparecem no item e no bloco Continuar. Quando a meta é atingida, ficam verdes com ✓.
- Os itens com meta sempre aparecem no Continuar, mesmo sem sessão recente (até 5 itens no total).

## Consequências

- Não há mudança na forma de registrar o estudo.
- A força do hábito (nota que cai devagar em vez de zerar a sequência) fica como próximo passo possível.
