# 0028 — Página do item enxuta (campos opcionais recolhidos)

- Status: aceito
- Data: 2026-11-30

## Contexto

A página do item foi acumulando campos opcionais: medida, posição, total, datas, visibilidade, lançamento manual de sessão, histórico, formulário de cartão e de coleção. No celular, mesmo um item sem dados ocupava cerca de 3.500 px. Quase sempre a pessoa abre o item só para começar uma sessão, mudar o status ou escrever uma nota.

## Decisão

Usar revelação progressiva com `<details class="recolhivel">`. Ficam sempre à vista:

- o tempo total e o botão "Começar agora";
- a barra de progresso e a previsão, apenas quando há um total;
- status e avaliação, lado a lado, além de notas, tópicos e Salvar.

Ficam recolhidos:

- lançar sessão manual e o histórico de sessões;
- "Mais detalhes": medida, posição, total, datas e visibilidade (esta só no modo social). A seção abre sozinha quando algum desses campos tem erro;
- o novo cartão e o "Pôr em uma coleção".

## Consequências

- A página caiu para cerca de metade da altura no celular, sem perder nenhuma função.
- O progresso continua visível quando é configurado; antes disso, aparece só como um convite discreto.
- O padrão `details.recolhivel` fica disponível para outras páginas.
