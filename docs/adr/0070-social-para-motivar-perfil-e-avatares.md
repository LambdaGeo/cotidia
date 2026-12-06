# 0070 — Social para motivar: perfil, avatares e conexões

- Status: Aceita
- Data: 2026-12-06

## Contexto

O social do Cotidia (seguir, perfil, feed) existia desde o começo, mas nunca tinha sido usado.
Ao ligá-lo, faltava ver quem te segue e quem você segue; o perfil era só nome e itens públicos,
e o feed ficava vazio quando ninguém publicava itens.

A intenção não é uma rede social, mas o empurrão dos amigos, como no Duolingo: ver que a
pessoa estudou, há quanto tempo está firme, sem fotos e sem conversa.

## Decisão

Princípios, para esta e as próximas etapas:

1. **O que se compartilha são números**: ofensiva, horas e dias de estudo, calendário.
   Títulos de itens só se o item for público; anotações e cartões, nunca.
2. **Nenhuma imagem enviada por pessoas no social**: avatares desenhados pelo app; capas
   enviadas não aparecem para os outros (o perfil já não mostra capas).
3. **Pouca interação**: sem comentários nem chat.

Nesta etapa (1 de 3):

- **Avatares** (`tracker/avatares.py`): 12 bichos em SVG (gato, urso, coelho, raposa,
  coruja, panda, sapo, pinguim, leão, cachorro, ratinho, pintinho) e 8 cores de fundo. Sem
  escolha, segue a inicial. Escolha em Conta; aparece no cabeçalho, no perfil e nas listas.
  `Perfil.avatar`, `Perfil.cor_avatar` (migração `0037_perfil_avatar`).
- **Perfil** no molde do Duolingo: avatar grande, nome, @, "aqui desde", **seguindo ·
  seguidores** (tocáveis), botão Seguir largo; **Visão geral** com ofensiva atual, maior
  ofensiva (`estudo.maior_ofensiva`), horas e dias com estudo no ano, e o calendário de
  constância (`estudo.constancia`).
- **Privacidade**: `Perfil.mostrar_constancia` (ligado por padrão). Desligado, os outros não
  veem a visão geral; a própria pessoa vê, com um aviso.
- **Listas** `u/<nome>/seguidores/` e `u/<nome>/seguindo/`, com avatar e Seguir.

Próximas etapas: 2) aba Amigos no lugar do Feed, com a semana de cada um; 3) aplauso de um
toque e marcos. Ranking por minutos fica de fora (incentivaria inflar o cronômetro).

## Consequências

- O social passa a mostrar constância mesmo para quem não publica itens.
- Avatares não trazem risco de imagem imprópria nem de direitos de terceiros.

## Adendo (2026-12-06): números de itens no perfil

A Visão geral passa a ter quatro cartões — ofensiva, horas no ano, **em andamento** e
**concluídos no ano** — e uma linha menor com os em andamento por tipo ("3 práticas · 2 livros
· 1 curso"), a maior ofensiva e os dias com estudo. Itens privados entram só como número; ao
tocar em "concluídos", vai-se à lista dos concluídos públicos (o cartão só vira link se houver
algum). "Quero fazer" e "Em espera" ficam de fora: no perfil, parecem pendência, não
motivação. Tudo sob a mesma chave, agora "mostrar minha constância e meus números".
