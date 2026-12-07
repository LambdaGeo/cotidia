# 0075 — Visibilidade à vista: Detalhes na aba Estudo, atalho no ⋯ e indicador no topo

- Status: Aceita
- Data: 2026-12-07

## Contexto

Pela segunda vez, o dono do app não achou onde tornar um item público. Ele procurou em
"Editar dados do item", que muda a ficha **compartilhada** do catálogo; a visibilidade é do
**registro**, pessoal, e estava recolhida em "Mais detalhes: datas, visibilidade", no fim da
aba Anotações. A aba misturava duas coisas: o texto (anotações das sessões e nota geral) e a
ficha (status, avaliação, datas, visibilidade).

Heurísticas: visibilidade do estado do sistema (não se via se o item era público) e
correspondência com o mundo real (quem procura "editar" espera achar tudo ali).

Uma quarta aba "Detalhes" foi descartada por medição: a 390 px, "Cartões 2" quebra em duas
linhas; a 360 px, a quarta aba vai para outra linha.

## Decisão

- **Detalhes no fim da aba Estudo**, à vista: status e avaliação lado a lado, visibilidade
  com a explicação ("anotações e cartões continuam só seus"); só as datas ficam recolhidas.
  Os campos pertencem ao mesmo `<form id="form-registro">` pelo atributo `form=`, e o
  salvamento automático passa a ouvir o documento (`e.target.form === form`), mostrando
  "Salvo ✓" nos dois lugares.
- **Aba Anotações só com texto**: anotações das sessões, nota geral e coleções.
- **Menu ⋯**: "Tornar público" ou "Tornar privado", que troca na hora
  (`POST /meus/<id>/visibilidade/`, só com o recurso social).
- **Indicador no topo**, na linha de tipo, autores e ano: ícone de cadeado ou globo com
  "privado" ou "público", que leva a `#detalhes`. Ícones novos `cadeado` e `globo`.
- **"Dados do item"** ganha uma linha: status, avaliação e visibilidade são seus e ficam em
  Detalhes, com link.

## Consequências

- Três caminhos para a mesma coisa, todos visíveis; o estado aparece sem abrir nada.
- A aba Estudo fica um pouco mais longa (um cartão a mais no fim).
- Sem JavaScript, as seções aparecem em sequência e o botão Salvar envia também os campos de
  Detalhes (atributo `form=`).
- Teste novo cobre o atalho, o indicador, o salvamento pelo form e o 404 para item alheio.

## Adendo (2026-12-07): o ← de "Dados do item"

O link de volta no topo de "Dados do item" ia sempre para a página pública do item, enquanto o
Salvar voltava para onde a pessoa estava. Agora os dois usam o mesmo destino: o `next` (se for
deste site), senão o meu item (aba Estudo), senão a página pública, só quando não registrei o
item. A página pública passa `next` no link "atualizar dados". Helper `_destino_seguro`.
