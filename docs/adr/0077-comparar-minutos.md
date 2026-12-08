# 0077 — Comparar minutos com amigos: competição leve, opcional e só entre amigos mútuos

- Status: Aceita
- Data: 2026-12-08
- Revê, em parte, a ADR 0070 (sem minutos para os outros)

## Contexto

As bolinhas da semana dizem **se** a pessoa estudou, não **quanto**. O dono do app quis um
pouco de competição, como o "Progresso da semana" do Duolingo: ver se o amigo já estudou hoje
e quanto, e se comparar. A ADR 0070 tinha deixado os minutos de fora para não virar vitrine.

Opções: (1) minutos de hoje na aba Amigos; (2) você × amigo no perfil, por dia da semana;
(3) ranking semanal entre amigos. A 3 foi descartada: pressiona mais, favorece quem tem mais
tempo livre e é o que mais puxa para rede social.

## Decisão

- Preferência **"Comparar minutos com amigos"** em Conta, **desligada por padrão**.
- Os minutos de alguém aparecem para mim só se: os dois ligaram a opção, nós nos seguimos nos
  dois sentidos e a pessoa não escondeu a constância. Quem não compartilha não vê os dos outros.
- **Aba Amigos**: "· hoje 35 min" ao lado de quem estudou hoje; os meus, sempre.
- **Perfil do amigo**, no cartão "Esta semana": barras por dia de segunda a domingo, dele
  (cor de acento) e minhas (cinza), com o total da semana de cada um. Sem ranking.
- Só o total por dia: minutos por item, anotações e cartões continuam de fora.
- `estudo._minutos_visiveis_para`, `estudo.comparacao`, `Amigo.minutos_hoje`;
  campo `Perfil.compartilhar_minutos` (migração 0039).

## Consequências

- Competição entre duas pessoas que escolheram isso; nada muda para quem não liga a opção.
- Minutos lançados à mão podem ser inflados. Entre amigos e família não pesa; se pesar, dá
  para contar só sessões do cronômetro.
- Ideia para depois: desafio da semana em dupla (meta conjunta).
