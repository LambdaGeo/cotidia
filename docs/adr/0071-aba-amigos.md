# 0071 — Aba Amigos no lugar do Feed

- Status: Aceita
- Data: 2026-12-06
- Continua: [0070](0070-social-para-motivar-perfil-e-avatares.md)

## Contexto

O Feed listava itens públicos de quem você segue. Como quase tudo é privado, ficava vazio, e
mesmo cheio não respondia à pergunta que motiva: "meus amigos estão estudando?".

## Decisão

A aba vira **Amigos** (`/amigos/`; `/feed/` redireciona):

- Uma lista com **você** no topo e depois quem você segue, cada um com avatar, a **semana em
  bolinhas** (S T Q Q S S D: preenchida se estudou, contorno no dia de hoje, apagada nos dias
  que ainda não chegaram), a **ofensiva** e quando estudou pela última vez ("estudou hoje",
  "há 3 dias", "ainda sem estudo").
- Ordem: quem estudou mais recentemente primeiro; quem escondeu a constância
  (`mostrar_constancia`, ADR 0070) vai para o fim, sem números ("constância oculta").
- Os itens públicos de quem você segue continuam, recolhidos embaixo ("Itens públicos
  recentes").
- `estudo.amigos(usuario, hoje)` monta as linhas com três consultas e a ofensiva de cada um.

## Consequências

- A aba mostra algo útil mesmo quando ninguém publica itens.
- Próxima etapa: o aplauso de um toque e os marcos.

## Adendo (2026-12-06): "Sua semana" separada

Na lista, você aparecia como se fosse um amigo, e sozinho quando não seguia ninguém. Sua linha
vai para um cartão próprio, **Sua semana**, e a lista passa a se chamar **Quem você segue**.

No computador, a barra do cronômetro também fica numa linha só (o título é cortado, os
botões não descem), e o menu da conta aberto passa por cima dela.

## Adendo (2026-12-06): seguir de volta

Quem segue você e você ainda não segue aparece em **Seguem você**, entre "Sua semana" e "Quem
você segue", com o botão **Seguir de volta** (até 10, os mais recentes). No fim da aba, um
link "N pessoas seguem você ›" leva à lista completa de seguidores.
