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
