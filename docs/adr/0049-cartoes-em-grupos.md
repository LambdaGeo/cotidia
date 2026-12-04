# 0049 — Cartões em grupos, por tópico ou por fonte

- Status: aceito
- Data: 2026-12-04

## Contexto

A página de Cartões era uma lista corrida (35 linhas iguais, e crescendo). O principal
uso é revisar; a lista é secundária. Coleção e tipo só chegam ao cartão através do item:
por coleção, o mesmo cartão cairia em vários grupos ou em nenhum; tipo ("Práticas") diz
pouco do conteúdo.

## Decisão

- Sem filtro, a página mostra **grupos**, com "Agrupar por **tópico** | **fonte**":
  - por tópico (padrão): o assunto, que junta cartões de fontes diferentes; um cartão com
    dois tópicos conta nos dois; "sem tópico" fica no fim;
  - por fonte: o item de onde veio; "sem fonte" no fim.
- Cada grupo mostra quantos cartões tem e um botão **Revisar N** (os que vencem hoje),
  que abre a revisão só daquele grupo; tocar no nome abre a lista do grupo.
- "Revisar tudo" continua no topo; "Ver todos os cartões em lista" (`?ver=todos`) mantém
  a lista corrida.
- Filtros especiais: `topico=-` (sem tópico) e `item=-1` (sem fonte).
- Cartão novo de um item, sem tópico informado, **herda os tópicos do item** (vale para a
  página, o compartilhar do Android, o favorito e o MCP).
- Correções: o bloco de título da página tinha HTML dentro; "cartõão" no singular.

## Consequências

- A tela de Cartões cabe numa tela e responde "o que revisar agora?".
- Cartões antigos sem tópico ficam em "sem tópico" até ganharem um.
