# 0056 — Tópicos no topo da página do item

- Status: aceito
- Data: 2026-12-04

## Contexto

Os tópicos do item só podiam ser mudados na aba Anotações, abaixo do editor de notas.
Quem abria o item para arrumá-lo não achava onde.

## Decisão

- Os tópicos aparecem **logo abaixo do título**, em todas as abas, como pílulas que levam à
  Biblioteca filtrada por aquele tópico.
- Ao lado, **✎** (ou **+ tópicos**, se não houver nenhum) abre o campo com as sugestões
  (ADR 0006) e "Salvar tópicos", que envia para `meus/<id>/topicos/`.
- O ⋯ do item ganha **🏷️ Tópicos**, que abre o mesmo campo.
- O campo sai da aba Anotações. O salvamento automático das anotações só mexe nos tópicos
  se o campo vier no envio; sem ele, os tópicos ficam como estão.

## Adendo: tópicos também na coleção

- Na coleção, cada item mostra seus tópicos (só para o dono), como pílulas que levam à
  Biblioteca filtrada.
- O ⋯ de cada item ganha o campo de tópicos com sugestões e "Salvar tópicos"; ao salvar,
  volta para o mesmo item na coleção (`next` com `#entrada-<id>`).
