# 0032: Tipos ordenados pelo uso; tese e dissertação num tipo só

- Status: aceito
- Data: 2026-12-01

## Contexto

A lista de tipos tinha 13 opções em ordem fixa. O tipo novo, "Prática", ficou no fim, embora seja um dos que mais usamos. Além disso, "Tese (doutorado)" e "Dissertação (mestrado)" ocupavam duas linhas, e a diferença entre elas só importa para a referência BibTeX.

## Decisão

- **Ordem pelo uso:** em "Novo item" (na lista e na coleção) e em "corrigir dados", os tipos aparecem do mais registrado pela pessoa para o menos registrado. Quem ainda não usou nenhum segue uma ordem inicial (`ORDEM_TIPOS`): livro, artigo, curso, prática, vídeo, documentação, podcast, palestra, capítulo, tese, repositório, outro. "detectar" continua no topo.
- **Tese ou dissertação:** passa a ser um tipo só (`tese`). O campo `Item.grau` (mestrado ou doutorado) aparece em "corrigir dados" só para esse tipo. No BibTeX, mestrado vira `@mastersthesis` e o resto vira `@phdthesis`.
- **Migração 0020:** as teses existentes recebem grau doutorado. As dissertações viram tese com grau mestrado. A importação de JSON antigo com `"tipo": "dissertacao"` faz a mesma conversão.

## Consequências

- São 12 tipos, e os que a pessoa usa ficam ao alcance do dedo.
- Teses vindas por DOI (Crossref `dissertation`) entram sem grau e saem como `@phdthesis`, até alguém informar o grau.
