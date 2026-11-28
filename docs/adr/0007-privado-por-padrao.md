# 0007. Privado por padrão, com visibilidade padrão configurável

- **Status:** Aceita (ajustada em 2026-11-28)
- **Data:** 2026-11-27

## Contexto

O sistema é social, mas anotações de estudo podem ser pessoais. Errar para o lado público expõe a pessoa; errar para o lado privado só deixa o feed vazio.

## Decisão

Registros e coleções nascem **privados**. Cada pessoa pode mudar o padrão para *público* em Conta (e na boas-vindas); o padrão vale para itens novos, inclusive os adicionados pelo MCP, e pode ser alterado item a item. Numa coleção pública, itens registrados como privados continuam escondidos, inclusive no BibTeX exportado. Sessões de estudo e metas são sempre privadas. A lista de Pessoas mostra só quem tem algo público; quem não publicou nada só é achado pelo username exato.

## Consequências

- Ninguém publica algo por engano.
- A rede social só ganha conteúdo quando as pessoas escolhem publicar; a visibilidade padrão configurável reduz esse atrito.

## Alternativas consideradas

- **Público por padrão:** mais conteúdo no feed, risco de exposição.
- **Perfil inteiro público ou privado:** granularidade grossa demais para notas de estudo.
