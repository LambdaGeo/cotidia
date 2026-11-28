# 0006. Catálogo compartilhado (Item) separado do registro pessoal (Registro)

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto

Várias pessoas estudam o mesmo artigo. Se cada uma tiver sua própria cópia dos metadados, não há como somar avaliações nem mostrar "quem também está lendo isto".

## Decisão

Separar o **Item** (catálogo: título, autores, ano, tipo, DOI, URL), compartilhado por todos, do **Registro** (a relação de uma pessoa com o item: estado, avaliação, notas, tópicos, visibilidade). Um item é reaproveitado pelo **DOI**; sem DOI, pela **URL**; itens só com título não são deduplicados. Um registro por pessoa e item. Só quem cadastrou o item pode corrigir seus metadados.

## Consequências

- Média de avaliações públicas e lista de quem registrou o item publicamente (página do item).
- Uma correção de metadados vale para todos que registraram o item; a página de edição avisa isso.
- Tópicos ficam no registro, não no item: cada pessoa classifica do seu jeito.

## Alternativas consideradas

- **Cópia por pessoa:** mais simples, mas perde a dimensão social.
- **Edição colaborativa do catálogo (estilo wiki):** exigiria moderação e histórico de versões.
