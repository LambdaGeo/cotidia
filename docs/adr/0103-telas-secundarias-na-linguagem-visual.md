# 0103. Telas secundárias na linguagem visual: coleção, Kanban, Tabela, Continuar e Sessões

- Status: Aceita
- Data: 2026-12-10

## Contexto e problema

A avaliação de 10/12/2026 (trigésima segunda rodada em `docs/ux/analise-2026-12.md`) percorreu
o app inteiro depois de 16 ADRs novas. As telas principais estavam coerentes, mas cinco telas
secundárias continuavam no visual de antes da ADR 0081:

- **Página da coleção.** Cartões com borda, "Livro · autor", pílulas de status, "só você vê" e
  "0 de 3 concluídos (0%)".
- **Kanban.** Cada cartão tinha um seletor "mover para", que pesava visualmente e exigia dois
  toques num menu do sistema.
- **Tabela.** No celular, a coluna de status em pílula ficava cortada ("Em and…"), e as colunas
  Nota e Tópicos apareciam quase sempre com "–".
- **Continuar, no Início.** Os cartões cortavam o título ("Understanding S…") e mostravam
  datas soltas ("29/11").
- **Sessões, no Progresso.** Cada dia ficava numa caixa com borda.

## Decisão

1. **A página da coleção usa a linha da Lista:**
   - número da trilha discreto;
   - lombada na cor e na forma do item;
   - frase de metadados ("Livro de Max Kanat-Alexander");
   - status em texto colorido e "Público" com o globo.

   No topo, a visibilidade vem com ícone ("Só você vê" ou "Pública"), seguida da barra dividida
   pela situação dos itens (`colecoes.resumo`) e de uma frase de resumo. O painel de adicionar
   perde o cartão.
2. **O Kanban usa cartões compactos:**
   - lombada, título em tinta e uma frase ("Prática, 13h39 de estudo");
   - o cabeçalho da coluna vira o status em texto;
   - o seletor "mover para" vira um ⋯ que abre os outros status como botões (`_mover_menu.html`),
     funcionando sem JS. No computador, arrastar continua.
3. **Na Tabela da Biblioteca, o status vira texto colorido, sem quebrar linha.** No celular
   ficam só Título (com o tipo embaixo), Status, Tempo e Progresso; Tipo, Nota, Tópicos e
   Adicionado aparecem a partir de 40rem.
4. **Continuar vira lista, no mesmo padrão de Hábitos de hoje:**
   - lombada e título inteiro (até duas linhas);
   - "Última sessão há 3 dias; 25 min nesta semana. 32%";
   - o botão redondo de começar.
5. **Sessões perdem a caixa:** cada sessão é uma linha fina com a lombada do item. Os "·"
   viram frase ("25 min, das 08:10 às 08:35, até 84 páginas").

## Consequências

- Positivas: a lombada passa a identificar o item em todas as listas do app (Biblioteca,
  coleção, Kanban, Continuar, Sessões, Coleções). O Kanban fica mais leve e o mover continua
  a um toque de distância.
- Negativas: no celular, a Tabela esconde colunas; quem quiser vê-las gira o aparelho ou usa
  o computador.
- Seguem pendentes da mesma avaliação:
  - o perfil de quem ainda não estudou;
  - a página pública do item;
  - o "+ Novo" no Início;
  - Minha conta;
  - os rótulos de revelação com maiúscula e minúscula misturadas;
  - `/meus/adicionar/` em branco quando aberto direto.
