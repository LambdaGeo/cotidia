# 0063 — Cor da barra do cronômetro pelo estado

- Status: aceito
- Data: 2026-12-05

## Contexto

A barra do cronômetro era sempre amarela. Era a única cor quente fixa num app azul, ciano e
verde, e com as anotações abertas ocupava um terço da tela. O amarelo fazia dois papéis:
"sessão rodando" (o estado normal) e alerta ("ligado há 17h").

## Decisão

A cor passa a dizer o estado:

| Estado | Claro | Escuro |
|---|---|---|
| Rodando | ciano claro `#e6f6f8` (da marca) | azul petróleo `#12303a` |
| Pausado | cinza `#eef0f3` | cinza `#1e242c` |
| **Esquecido** (ligado há muito tempo) | **amarelo** `#fff7d6`: o alerta | âmbar escuro |
| Foco 🍅 | salmão (como antes) | (como antes) |

O painel de encerrar perde a borda amarela e usa a linha comum.

## Consequências

- O amarelo volta a significar "olha isso".
