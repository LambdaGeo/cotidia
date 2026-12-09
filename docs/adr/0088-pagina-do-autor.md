# 0088. Página do autor (e do veículo) na nova linguagem visual

- Status: Aceita
- Data: 2026-12-09

## Contexto e problema

A página do autor existe desde a ADR 0021 (`/autores/<id>/`), mas quase ninguém chegava nela:
o nome só era link na página pública do item. No cabeçalho do seu próprio item, que é a página
aberta a partir da Biblioteca, "Livro de Max Kanat-Alexander, 2020" era texto puro.

Ela também tinha ficado no visual antigo: cada item num cartão com borda, "Autor · citado
como…" com "·", sem lombada e sem nada sobre quem estuda. A página de veículo era igual.

## Decisão

1. **O nome do autor vira link no cabeçalho do seu item.** Nas linhas de lista e nas capas,
   não: a linha inteira já leva ao item, e dois alvos de toque juntos atrapalham no celular.
2. **Cabeçalho:** o nome como título, "Citado como Sobrenome, Nome" com o link do ORCID, e um
   resumo em frase ("3 itens no catálogo, de 1996 a 2005."). A página não diz "Autor", porque a
   mesma tabela guarda instrutores e palestrantes.
3. **Na sua biblioteca:** só aparece se você tiver algo do autor. Usa a mesma linha da
   Biblioteca (lombada na cor da capa, status, progresso) e a mesma ordem (ADR 0087).
4. **No catálogo:** os outros itens visíveis, sem repetir os seus, do mais recente para o mais
   antigo pelo ano. Abaixo de cada um, "4 pessoas estudam. ★ 4,5 em 3 avaliações.", contando
   **só registros públicos**, como na página do item. Essa linha some sem o recurso social.
5. **Escreveu com:** os coautores (até 12, por número de itens em comum), como links. Só entram
   coautores de itens visíveis ao leitor, para não revelar um item privado de outra pessoa. No
   computador, fica numa coluna à direita (ADR 0084).
6. **Estados vazios:** sem nada visível, "Nenhum item público deste autor ainda."; sem itens
   seus ou sem coautores, a seção não aparece.
7. **A página de veículo usa o mesmo modelo** (`servicos.vitrine` e `_vitrine.html`), sem a
   seção de coautores. O antigo `_lista_itens.html`, com cartões, foi removido.

## Consequências

- Positivas: o autor vira um caminho para descobrir outros itens do catálogo; a página segue a
  linguagem das outras (sem cartões, sem "·", números com `num`).
- Negativas: a página faz mais consultas (contagem de pessoas e média por item, coautores).
  Com o tamanho atual do catálogo isso não pesa; se crescer, a lista pode ganhar paginação.
- Os nomes nas listas continuam texto puro (ver decisão 1).
