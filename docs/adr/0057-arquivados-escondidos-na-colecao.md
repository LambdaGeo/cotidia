# 0057 — Arquivados escondidos na coleção

- Status: aceito (substitui, na ADR 0029, "continua nas coleções, com a marca arquivado")
- Data: 2026-12-04

## Contexto

Pela ADR 0029, um item arquivado continuava aparecendo nas coleções, com a pílula
"arquivado". No uso, a coleção ficou com itens que você já tinha tirado da frente, e a
trilha contava esses itens no progresso.

## Decisão

- O item arquivado **continua na coleção** (nada é apagado), mas fica **escondido**.
- No fim da coleção, para o dono: "Mostrar N arquivados" (`?arquivados=1`) e, com eles à
  vista, "Ocultar os arquivados". Visitantes nunca veem arquivados.
- O **progresso** da coleção e das seções ("3/5 concluídos") não conta arquivados.
- O título do item na coleção ganha espaço à direita para não passar por baixo do ⋯.

## Consequências

- Desarquivar traz o item de volta à coleção, no mesmo lugar.
