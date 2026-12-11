# 0110. Prática sem autores: salvar a edição os remove

- **Status:** Aceita
- **Data:** 2026-12-11
- **Relacionadas:** 0108 (edição de prática sem ano e autores), 0021 (autores compartilhados)

## Contexto

A ADR 0108 escondeu Ano e Autores na edição de prática, mas deixou os valores no formulário
para não perder dados. Uma prática de escrita já tinha o nome de Sergio como autor e, com o
campo escondido, não havia mais como tirá-lo.

## Decisão

Prática não tem autores. Ao salvar "Dados do item" com o tipo **Prática**, a lista de autores
é substituída por uma lista vazia, qualquer que seja o conteúdo do campo escondido.

Também foi considerado mostrar o campo Autores só quando a prática já tem autor. Sergio
preferiu apagar.

## Consequências

- O item é do catálogo compartilhado: os autores somem para todas as pessoas que registraram a
  mesma prática.
- Quem muda o tipo de prática para outro não recupera os autores depois de salvar como prática.
- O ano continua guardado (só escondido), como na ADR 0108.
- Mudança só na view `editar_item`; nenhuma migração.
