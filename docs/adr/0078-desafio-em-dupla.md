# 0078 — Desafio da semana em dupla

- Status: Aceita
- Data: 2026-12-08

## Contexto

Depois da comparação de minutos (ADR 0077), o dono do app quis uma meta semanal com um amigo.
Ranking entre amigos continua descartado. A ideia é cooperação: os dois cumprem ou os dois
não cumprem, um puxando o outro, como as missões em dupla do Duolingo.

## Decisão

- **Tipo único por enquanto: "os dois estudam N dias por semana"**, N de 3 a 7. Não depende de
  minutos (os dias já aparecem nas bolinhas) nem de quem tem mais tempo livre.
- **Propor** no perfil de um amigo mútuo ("Propor um desafio da semana", 5 dias pré-escolhido).
  **Aceitar** ou "Agora não" no Início e na aba Amigos. Convite não respondido expira no domingo.
- **Começa** na semana do aceite se ainda restam dias suficientes; senão, na segunda seguinte.
- **Renova sozinho** toda semana até um dos dois encerrar (recolhível "Encerrar desafio";
  quem propôs pode cancelar o convite).
- **Cartão**: as bolinhas dos dois, "N de M" cada, e uma linha de estado: cumprido, não dá
  mais nesta semana, "Bruno já estudou hoje. Falta você.", ou quantos dias faltam. Na segunda,
  o resultado da semana passada. A **sequência** conta semanas seguidas cumpridas pelos dois.
- Só entre amigos que se seguem nos dois sentidos; um desafio aberto por dupla; até 3 por pessoa.
- Sem notificações: aparece quando se abre o app.
- Modelo `Desafio` (proponente, convidado, dias, status pendente/ativo/recusado/encerrado,
  início, criado em, encerrado em), migração 0040. O progresso não é guardado: sai das sessões
  (`tracker/desafios.py`).

## Consequências

- Competição cooperativa, entre duas pessoas que escolheram, sem expor minutos.
- Se alguém deixar de seguir, o desafio continua até ser encerrado.
- Para depois: tipo "juntos somam X horas" (exige compartilhar minutos, ADR 0077).

## Adendo (2026-12-08): o que conta, por item; e ajustes da rodada 13 de UX

- **O que conta**: "Qualquer estudo" (como antes) ou **um item de cada um**. Quem propõe escolhe
  o próprio item; quem aceita escolhe o seu (item em andamento ou em "Quero fazer"). Só as
  sessões nesses itens contam. Se os dois escolhem o mesmo item do catálogo, o cartão vira
  **"Lendo juntos"**. Campos `escopo`, `registro_proponente`, `registro_convidado` (migração
  0041). O título do item aparece para o parceiro; o formulário avisa.
- **Meta continua em dias.** Páginas não servem para e-book (porcentagem, posições do Kindle)
  nem comparam livros diferentes. O progresso aparece em **porcentagem**, com a unidade de
  cada um ao lado ("24% · 132 de 560 páginas"); sem total, sem barra.
- Recorte por tipo de item foi descartado: 12 tipos é lista longa, e o caso real (ler um livro)
  é melhor atendido por item.
- **Cartão completo só no perfil do amigo** (`#desafio`); no Início e na aba Amigos, **uma
  linha** que leva até lá (convite de "qualquer estudo" se responde na própria linha; por item,
  "Escolher meu item e responder"). Resolve a dobra do Início e a repetição de "Sua semana".
- Estado em metas: "Faltam 2 dias para cada um", "Você já cumpriu. Falta 1 para Lucia".
  "Encerrar" avisa que a sequência se perde. ✓ no lugar do emoji de festa.
- Ideia para depois: meta de prazo ("os dois terminam até 31/01"), que funciona com qualquer
  unidade.

## Adendo 2 (2026-12-08): tipo em lista curta, item a partir do próprio item

- O menu com todos os itens ficava longo e misturava coisas. Agora:
  - **No perfil do amigo**, "O que conta" em botões: Qualquer estudo, Livros, Artigos, Cursos,
    Podcasts, Práticas (lista fixa e curta de tipos estudados com constância). Escopo `tipo`.
    Se os dois estão no mesmo item (o do amigo precisa ser público), aparece primeiro o botão
    "Juntos: *título*" e a dica "Vocês dois estão em…".
  - **Por item, a partir do item**: menu ⋯ → "Fazer junto com um amigo" (página com os amigos
    mútuos e os dias). Vale para livro, curso, podcast.
  - **Aceitar por item**: "Também estou fazendo · aceitar" ou "Adicionar à biblioteca e aceitar"
    (o item entra em andamento); "Prefiro outro item meu" mostra só os 5 mais recentes.
- "Lendo juntos" passa a "Fazendo juntos", que serve a cursos e podcasts.
- Campo `tipo` no `Desafio` (migração 0042).
