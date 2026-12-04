# 0050 — Segunda rodada de usabilidade

- Status: aceito
- Data: 2026-12-04

## Contexto

Uma nova passada pelas telas do celular (`docs/ux/analise-2026-12.md`, segunda rodada)
encontrou cinco ajustes depois da ADR 0048.

## Decisão

1. **Coleção**: a troca de visão usa o mesmo menu "Cards ▾" da Biblioteca no celular;
   os itens fora das seções vão para o **fim** ("Fora das seções"), e a numeração da trilha
   segue essa ordem; o "▸ seção" virou um ⋯ ("Opções da seção"); a seção vazia diz só
   "Vazia. Use o ⋯ de um item para trazê-lo para cá.".
2. **Ofensiva**: "🔥 18 **semanas de ofensiva**", com "cumprindo a meta de Tudo" pequeno
   embaixo.
3. **Item**: sai o título "Estudo" (repetia a aba); fica "⏱ 15h15 no total". "Atualizar
   dados" vai para o ⋯ do item ("✏️ Editar dados do item").
4. **Alvos de toque**: cabeçalhos de ordenar da Tabela e os resumos "Meta… · alterar" e
   "acompanhar o progresso" ganham altura de ~44 px.
5. **Revisar**: no celular, o cartão ocupa a altura que sobra (sem empurrar os botões para
   baixo da barra de abas); a dica fica "Toque no cartão para virar", e "(ou tecle espaço)"
   só aparece com mouse. Ao virar, se os botões ficarem sob a barra, a página rola até eles.
   `.so-mouse`/`.so-toque` passam a valer na página toda.

## Consequências

- Coleção e Biblioteca falam a mesma língua visual.
- A ordem "seções, depois o resto" vale também para a exportação em Markdown da coleção.
