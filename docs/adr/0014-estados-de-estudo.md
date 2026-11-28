# 0014. Cinco estados de estudo

- **Status:** Aceita
- **Data:** 2026-11-28

## Contexto

Os estados iniciais eram Quero estudar, Estudando e Concluído. Itens interrompidos ficavam como "Estudando" para sempre, e desistir exigia apagar o item, perdendo tempo e notas.

## Decisão

Usar cinco estados: **Quero estudar, Estudando, Pausado, Concluído, Abandonado**. Só *Concluído* conta para o progresso das trilhas.

## Consequências

- A lista de "Estudando" reflete o que está de fato em andamento.
- Abandonado preserva o histórico. Itens abandonados públicos aparecem no perfil.

## Alternativas consideradas

- **Arquivar em vez de abandonar:** menos explícito sobre o motivo.
