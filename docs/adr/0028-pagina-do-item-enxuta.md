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

## Extensão às outras páginas (2026-11-30)

O mesmo padrão foi aplicado em outras três páginas:

- **Progresso:** "Onde foi o seu tempo" mostra os 5 itens com mais tempo e lista o resto em "Todos os itens". "Por tópico", "Por coleção" e "Sessões recentes" ficam recolhidos. A página caiu de cerca de 4.200 para 2.700 px. Também foi corrigido o eixo do gráfico semanal, que transbordava a tela no celular: lá, só metade das datas aparece.
- **Coleção:** "Adicionar da minha lista" e "Nova seção" ficam num só cartão, recolhidos. O primeiro já vem aberto quando a coleção está vazia.
- **Meus itens:** a nota de cada item aparece com no máximo 3 linhas.

## Adendo: aba "Anotações" (2026-12-02)

A aba Notas passou a se chamar **Anotações** (Estudo · Anotações · Cartões). Num app acadêmico, "notas" lembra nota de prova, e o nome também confundia com a anotação da sessão. "Anotações" é o mesmo termo usado no cronômetro, na sessão e no Diário de leitura. O link da aba passou a ser `#anotacoes`. Como ainda não há usuários, `#notas` deixou de existir, sem alias.

## Adendo: progresso na aba Estudo (2026-12-03)

Assim como a meta do hábito (ADR 0037), o progresso (medida, onde estou e total) ficava em Anotações → Mais detalhes, e ninguém o achava: quem lia no Play Livros não encontrava onde trocar para porcentagem. Agora ele fica na aba **Estudo**, junto da barra:

- com progresso definido, "alterar progresso" aparece logo abaixo da barra;
- sem progresso, aparece "📏 acompanhar o progresso (páginas, %, capítulos…)";
- tem formulário próprio (`POST meus/<id>/progresso/`), e ao escolher porcentagem o campo "Total" some, porque é sempre 100;
- o formulário das anotações não toca mais nesses campos;
- práticas continuam sem progresso;
- "Mais detalhes" em Anotações fica só com datas e visibilidade.
