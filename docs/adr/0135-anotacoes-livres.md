# 0135. Anotações livres no Caderno

Data: 2026-12-30.

## Decisão

Modelo `Anotacao` privado do usuário, com ID portátil estável independente da PK,
título opcional, texto Markdown, tópicos, fixação, datas e vínculos opcionais a um
registro e uma coleção do dono. Excluir o item da biblioteca ou a coleção desvincula
a nota, sem excluí-la. O Caderno ganha a aba Anotações nos dois modos Django.
A lista tem busca, filtro por tópico e paginação de 30 registros. A visualização
usa o renderizador Markdown existente, sem imagens remotas nem HTML ativo.
A criação de um cartão começa pelo formulário, não altera a nota original.

O JSON v1 inclui a extensão `_anotacoes`, conforme o Flutter 1.0.0, e o marcador
`_cotidia_offline: 1` quando exporta notas, pois o Flutter 1.0 só lê esse campo no
modo nativo. O ID do arquivo não é uma PK; é único por dono e permite repetir
importações sem duplicação nem sobrescrever o conteúdo. A importação é transacional
e valida referências e limites, inclusive na prévia. Exportação parcial leva apenas
notas ligadas às coleções ou itens exportados; vínculos fora do recorte não vão.
Não há sincronização, compartilhamento público nem resolução de conflitos.

## Limites

Importação/exportação Markdown em lote e backup ZIP com capas são etapas posteriores.
O teste completo de ida e volta em um aparelho Android ainda precisa ser feito.
