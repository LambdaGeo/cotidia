# 0029: Início pelas coleções e itens arquivados

- Status: aceito
- Data: 2026-12-01

## Contexto

A lista de itens só cresce. Com o tempo, ela fica longa como página inicial, e a pessoa chega ao app pensando no que está estudando (uma trilha, um projeto), não numa lista plana. Além disso, itens que já não interessam (pausados há muito tempo, abandonados ou concluídos antigos) continuam poluindo as abas de status.

## Decisão

- **Página inicial:** quem tem pelo menos uma coleção começa em **Coleções**; quem ainda não tem começa em **Itens**, que é onde ficam os primeiros passos. O app instalado (PWA) e o login vão para `/`, que decide. Na navegação, Coleções vem antes de Itens.
- **Arquivar:** `Registro.arquivado` é um campo à parte do status. Um item arquivado:
  - sai de Meus itens (todas as abas, tabela e kanban), da escolha "Adicionar da minha lista" e da listagem do MCP;
  - continua nas coleções, com a marca "arquivado" para o dono, no histórico de sessões, no Progresso e na exportação;
  - fica acessível em "Arquivados (N)", no fim de Meus itens. Ali, abrindo o item, dá para desarquivar.

Arquivar não é um status novo: um item continua "Concluído" ou "Pausado". Arquivar só diz que ele não precisa aparecer na lista do dia a dia.

## Consequências

- A lista de itens fica restrita ao que está vivo, sem perder dados.
- O JSON exportado leva `arquivado`, e a importação o respeita.

## Adendo: confirmação antes de remover (2026-12-02)

"Remover da minha lista" apagava com um clique o registro e, em cascata, as sessões, as anotações e a presença nas coleções. Agora o link abre uma página de confirmação que diz quantas sessões e quanto tempo serão perdidos, quantas sessões têm anotação e em quantas coleções o item está. A página oferece **Arquivar** em primeiro lugar, porque é o que quase sempre se quer, e **Remover de vez**. O `POST` só apaga com `confirmar=1`; sem isso, mostra a confirmação. Item de outra pessoa continua dando 404.

## Adendo: menu ⋯ no topo do item (2026-12-02)

Arquivar e Remover ficavam no fim da aba Anotações, onde ninguém os procura. Agora há um menu **⋯** ao lado do título do item, visível em todas as abas, com **Arquivar** (ou Desarquivar), **Pôr em uma coleção…** (abre a aba Anotações já com o seletor de coleção aberto, pelo link `#por-em-colecao`) e, por último e em vermelho, **Remover da minha lista…**, que leva à confirmação. Os links do fim de Anotações saíram. O menu é o mesmo `details.menu-acoes` das coleções e funciona sem JavaScript.
