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
