# 0086. Posse dos dados do item: passa adiante e não trava a exclusão de contas

- Status: Aceita
- Data: 2026-12-08

## Contexto e problema

Um item do catálogo é compartilhado por todos que o registraram, mas só quem o cadastrou pode
editar os dados dele (título, autores, ano…). Dois problemas apareceram:

1. "Remover da minha lista" apagava só o registro da pessoa. Mas, se ela era a dona, continuava
   sendo a única que podia editar um item que nem tinha mais, e quem ainda o usava não conseguia
   corrigi-lo.
2. O vínculo do item com quem o cadastrou era `PROTECT`: apagar essa conta (hoje, só pelo painel
   de administração) dava erro enquanto houvesse itens dela.

## Decisão

1. **A posse passa adiante.** Ao remover o registro, se a pessoa era a dona, a posse passa para
   quem registrou o item há mais tempo. Se ninguém mais tem o item, nada muda.
2. **Para editar é preciso ter o item.** `responsavel_pelo_item` responde quem pode editar: o
   dono, se ainda tem o item na lista; senão, quem o registrou há mais tempo; sem ninguém com o
   item, ninguém edita.
3. **O vínculo com quem cadastrou passa a `SET_NULL`** (migração 0044). Apagar a conta deixa o
   item sem dono, e a regra acima escolhe quem cuida dele.
4. **Uma regra só.** Os templates usam o filtro `editavel_por`, que chama `pode_editar_item`, a
   mesma função do servidor. O link "Atualizar dados" aparece exatamente para quem pode editar.

## Consequências

- Positivas: o item não fica preso a quem o abandonou; a exclusão de contas não trava.
- Negativas: com o dono ativo, os outros continuam sem poder corrigir. Isso é a pendência maior,
  "Dados do item no catálogo compartilhado", em `docs/ux/analise-2026-12.md`.
- Remover e registrar de novo não devolve a posse: ela fica com quem a recebeu.
