# 0111. Indicar um item a um amigo

- **Status:** Aceita; o item 5 foi mudado pela ADR 0112 (quem indica fica sabendo quando o amigo quer estudar)
- **Data:** 2026-12-11
- **Relacionadas:** 0022 (recursos por modo), 0071 (aba Amigos), 0078 (desafio em dupla e "fazer junto"), 0096 (quem vê cada item), 0105 (notas sempre privadas)

## Contexto

Para mostrar um livro ou curso a um amigo, o caminho era tornar o item público e esperar que
o amigo o achasse no perfil ou no Feed. Não havia como mandar um item a uma pessoa.

Uma mensagem junto com a indicação seria o jeito mais comum de fazer isso, mas traria de volta
o problema que levou à ADR 0105: texto livre que alguém teria de moderar.

## Decisão

1. **Sem texto livre.** O amigo recebe só "Sérgio indicou *O mítico homem-mês*", com o tipo, os
   autores e o ano do item, e os botões **Quero estudar** e **Dispensar**. Uma nota curta e
   privada entre os dois pode vir depois, se fizer falta.
2. **Onde se indica:** no menu ⋯ do item na Biblioteca, em "Indicar a um amigo", logo acima de
   "Fazer junto com um amigo". A tela segue a de Fazer junto, com caixas de marcar para indicar
   a vários amigos de uma vez. Quem já recebeu aquele item aparece apagado, com "Já indicado em
   dd/mm".
3. **Onde se recebe:** no Início, na seção "Indicado para você" (as três mais novas e um link
   para o resto), e no topo da aba Amigos, em "Indicações". O item Amigos da navegação ganha um
   selo com o número de indicações sem resposta.
4. **Quero estudar** põe o item na biblioteca como "Quero estudar", com a visibilidade padrão
   da pessoa. **Dispensar** só tira a indicação da tela. Se o item já está na biblioteca, o
   cartão diz "Já está na sua biblioteca: Estudando" e oferece só "Ok, tirar daqui".
5. **Quem indica não fica sabendo da resposta**, nem se o amigo já tinha o item. O que o amigo
   guarda como privado continua privado.
6. **Regras:** só entre amigos que se seguem nos dois sentidos; um mesmo item vai uma vez para
   cada amigo; no máximo 20 indicações por pessoa em 24 horas; a indicação sem resposta some
   depois de 30 dias; deixar de seguir quem indicou esconde o que veio dele.
7. **Quem vê o item:** quem recebeu a indicação passa a poder abrir a página do item, mesmo que
   ele só exista em registros privados de quem indicou. O título foi mostrado de propósito,
   como já acontece em Fazer junto.
8. Tudo some sem o recurso `social` (app de desktop).

Também foi considerado mostrar a quem indicou "Ana quis estudar". Ficou de fora, porque
revelaria um status que a pessoa pode ter deixado privado e transformaria a indicação numa
cobrança.

## Consequências

- Modelo `Indicacao` (de, para, item, estado, datas), único por (de, para, item); migração 0051.
- Serviço em `tracker/indicacoes.py`; `servicos.item_visivel` aceita o item indicado ao leitor.
- Novo processador de contexto `tracker.contexto.indicacoes`, que só conta as indicações quando
  a página usa o selo (uma consulta a mais por página de quem está logado).
- As indicações não entram no admin nem na exportação de dados: não são conteúdo de quem
  recebe, e quem indica não precisa delas depois.
- Não há aviso por push nem por e-mail: a indicação espera a pessoa abrir o app.
