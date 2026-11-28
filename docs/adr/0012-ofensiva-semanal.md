# 0012. Ofensiva conta semanas cumprindo uma meta semanal

- **Status:** Aceita
- **Data:** 2026-11-27
- **Relacionadas:** 0013

## Contexto

Para ajudar a manter o ritmo, a ideia era algo como a ofensiva do Duolingo. Mas estudo acadêmico é irregular (bancas, viagens, prazos), e uma ofensiva diária quebraria por motivos que não são falta de disciplina, desanimando mais do que ajudando.

## Decisão

Cada pessoa define uma **meta semanal**, em dias de estudo (padrão: 4) ou em minutos. A **ofensiva** conta semanas seguidas (segunda a domingo, no fuso do sistema) com a meta cumprida. A semana atual entra na conta quando a meta é batida, mas não quebra a sequência antes de domingo.

## Consequências

- Uma semana difícil não zera meses de constância.
- O retorno é menos imediato que uma ofensiva diária.

## Alternativas consideradas

- **Ofensiva diária:** mais parecida com o Duolingo, frágil para o público.
- **Diária com dias de descanso:** mais regras para explicar.
