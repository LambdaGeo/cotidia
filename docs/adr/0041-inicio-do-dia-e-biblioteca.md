# 0041: Início é o dia; Biblioteca junta Itens e Coleções

- Status: aceito (substitui o ADR 0036)
- Data: 2026-12-02

## Contexto

Com a lista Hoje (hábitos do dia, ADR 0037), o Continuar e a revisão espaçada dos cartões (ADR 0027), a página Itens passou a fazer dois papéis: dizer o que fazer agora e guardar as coisas. No celular, Hoje e Continuar ocupavam a primeira tela inteira, e a biblioteca começava lá embaixo. Coleções, ao contrário, tinha uma página própria e quase vazia: três cartões e espaço sobrando.

## Decisão

A navegação passa a ser **Início · Biblioteca · Cartões · Progresso**.

- **Início (`/`): o que fazer hoje, numa tela.**
  - A semana numa linha: tempo estudado e ofensiva.
  - Primeiros passos, enquanto houver.
  - **Hoje**, que mostra só os hábitos que faltam. Os feitos viram uma linha que abre ("+ 2 feitos"; "✓ tudo feito").
  - "**N cartões para revisar hoje** · Revisar".
  - O **Continuar** mais baixo, com o título numa linha e o ⏱ ao lado.
- **Biblioteca: abas Itens · Coleções.**
  - Itens (`/meus/`) e Coleções (`/colecoes/`) continuam com as mesmas URLs, agora como abas da mesma página. A barra de navegação marca Biblioteca nas duas, na página do item e na da coleção.
  - Itens fica só com a biblioteca: tipos, status, 🔍 e visões.
  - No celular, a troca de visão (Estante, Cards, Tabela, Kanban) vira um menu compacto ("Kanban ▾") na mesma linha da 🔍, porque é uma escolha que se faz uma vez e fica lembrada. No computador, continua na barra. (Primeiro ela foi para dentro da 🔍, mas a lupa sugere busca, e ninguém procurava a visão ali.)
  - O "+" segue a aba: novo item ou nova coleção.
- Cartões e Progresso ficam como estavam.

## Consequências

- Abrir o app responde "o que falta hoje?" sem rolar a tela, e a biblioteca aparece na primeira tela da aba Itens.
- Coleções perde a página própria na barra. Quem usa muito coleções tem um toque a mais (Biblioteca → Coleções), mas os itens podem ser filtrados por coleção.
- O ADR 0036 ("início pela biblioteca") fica substituído. Ele fez sentido quando não havia hábitos, revisão diária nem lista do dia.
