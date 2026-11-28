# 0001. Registrar decisões de arquitetura em ADRs

- **Status:** Aceita
- **Data:** 2026-11-28

## Contexto

As decisões do projeto estavam espalhadas entre a especificação, o README, as mensagens de commit e conversas. O porquê de cada escolha se perdia, e quem chega ao projeto (inclusive estudantes da disciplina) não tem como saber o que já foi pensado e descartado.

## Decisão

Cada decisão que afeta a estrutura, a segurança, os dados ou a experiência de uso é registrada em `docs/adr/` como um ADR no formato **MADR** (Markdown Architectural Decision Records): contexto, decisão, consequências e alternativas. Os arquivos são numerados e nunca reescritos: uma decisão que muda é marcada como *Substituída por NNNN* e ganha um ADR novo. Propostas ainda não implementadas entram com status *Proposta*.

A visão geral do sistema fica em [`docs/arquitetura.md`](../arquitetura.md), no modelo arc42, e aponta para os ADRs.

## Consequências

- O histórico de raciocínio passa a acompanhar o código e aparece no mesmo pull request da implementação.
- Custa alguns minutos por decisão. Decisões pequenas (nome de um botão) não precisam de ADR.
- Os ADRs de 0002 a 0017 foram escritos retroativamente em 2026-11-28, a partir do histórico; as datas indicam quando a decisão foi tomada.

## Alternativas consideradas

- **Só a especificação:** descreve o sistema como está, mas não o que foi descartado nem por quê.
- **Wiki do GitHub:** fica fora do repositório e não versiona junto com o código.
