# 0076 — Página do amigo: semana e metas primeiro; "Pessoas" sai do menu da conta

- Status: Aceita
- Data: 2026-12-07

## Contexto

A página de perfil respondia "o que a pessoa tem" (números, calendário, coleções, listas por
status), mas não "como ela está indo". O dono do app quis ver se o amigo estudou e como vão
as metas, com a página mais organizada. No menu da conta, "Pessoas" duplicava o "+ Encontrar
pessoas" da aba Amigos, com outro nome.

## Decisão

- Perfil reorganizado, de cima para baixo:
  1. topo (avatar, seguindo e seguidores, Seguir);
  2. **Esta semana**: as bolinhas de segunda a domingo (as mesmas da aba Amigos), ofensiva,
     quando estudou e "N de M dias · meta da semana" (se a meta é em minutos, só "cumprida" ou
     "em andamento", sem o número de minutos);
  3. **Hábitos**: itens públicos em andamento com meta semanal, "N de M nesta semana";
  4. **Estudando agora**: os demais itens públicos em andamento, **com a barra de progresso**
     (páginas, aulas), que antes só a dona via;
  5. **Constância** (antes "Visão geral"), depois os outros status, e **Coleções** por último.
- Semana e hábitos seguem a mesma regra da constância: somem se a pessoa a esconde.
- `estudo.semana_de(usuario)` monta a semana de uma pessoa reaproveitando `Amigo`.
- "Pessoas" sai do menu da conta (fica para visitantes sem login, que não têm a aba Amigos).

## Consequências

- O progresso de itens públicos fica visível para outras pessoas; anotações, cartões e minutos
  por item continuam de fora.
- Nenhuma comparação ou ranking entre pessoas (ADR 0070).
- Menu da conta com quatro opções: Meu perfil, Conta e backup, Tema, Sair.

## Adendo (2026-12-07): constância antes dos hábitos

A pedido do dono do app, a ordem passou a ser: Esta semana, Constância, Hábitos, Estudando
agora, os outros status e Coleções. A semana continua no topo; o resumo de constância vem
logo abaixo dela, e a lista de itens fica depois dos números.
