# 0109. Filtro de visibilidade na Biblioteca

- **Status:** Aceita
- **Data:** 2026-12-11
- **Relacionadas:** 0022 (recursos por modo), 0048 (filtro único no celular), 0089 (seleção de vários e mudar visibilidade em lote)

## Contexto

Cada item da Biblioteca é público (aparece no perfil) ou privado. A lista já mostrava o selo
"Público" e a seleção de vários já mudava a visibilidade em lote (ADR 0089), mas não havia como
ver só os públicos ou só os privados. Para conferir o que o perfil mostra, ou achar o que ainda
está privado, era preciso rolar a lista inteira.

## Decisão

1. **Celular:** um terceiro grupo, **Visibilidade**, no menu "Tudo ▾", depois de Tipo e Status,
   com as fichas Todos, Públicos e Privados, cada uma com a contagem. Com o filtro ativo, o
   botão mostra o nome dele ("Privados ▾"), como já faz com tipo e status.
2. **Computador:** duas fichas, 🌐 Públicos e 🔒 Privados, depois das fichas de status,
   separadas por uma linha fina. Tocar na ficha ativa tira o filtro.
3. As contagens se cruzam: a de visibilidade conta dentro do status escolhido; a de status
   conta dentro da visibilidade escolhida.
4. O filtro usa o parâmetro `vis` (`publico` ou `privado`; outro valor é ignorado) e é lembrado
   ao voltar para Itens, como os demais (`FILTROS_ITENS`).
5. Só aparece com o recurso `social` ligado. No app de desktop, onde nada é público, o filtro
   some e o parâmetro é ignorado.

Também foi considerado um terceiro menu ao lado de "todos os tópicos", no formulário da busca.
Ficou de fora: são só duas opções fixas, como tipo e status, e no menu "Tudo" bastam um toque e
nenhuma busca aberta. O formulário da busca no celular já tem três campos.

## Consequências

- `servicos.meus_registros` ganha o argumento `visibilidade`; a view `meus_itens` conta por
  visibilidade e passa `vis_atual` e `visibilidades` ao template.
- Nenhuma migração.
- No computador, com muitos status, o botão "Selecionar" pode passar para a linha de baixo.
