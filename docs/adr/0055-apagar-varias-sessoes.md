# 0055 — Apagar várias sessões

- Status: aceito
- Data: 2026-12-04

## Contexto

Em Sessões a lista cresce rápido (hábitos de 3 minutos todo dia) e testes deixam sessões
soltas. Apagar exigia abrir uma por uma.

## Decisão

- A seleção da Biblioteca (ADR 0045) vale também em **Sessões**: segurar uma sessão ou
  tocar em "☑ Selecionar várias"; cada toque marca ou desmarca; voltar ou ✕ sai.
- A barra embaixo tem uma ação só, **🗑 Apagar…**, que leva a uma confirmação com a lista e
  o total de minutos ("Apagar 3 sessões? Somam 32 min"). "Apagar de vez" confirma.
- Um POST (`sessoes/remover/`), até 200 ids, só sessões da própria pessoa.
- O rótulo da contagem fica no feminino ("3 selecionadas"), via `data-um`/`data-varios`.

## Sobre sessões sem horário

Sessões do cronômetro guardam início e fim; as lançadas à mão ("✓ feito" no Início,
"Lançar uma sessão feita") guardam só os minutos e a data. Por isso umas mostram
"17:22–17:42" e outras não. É intencional: um horário inventado seria pior que nenhum.
