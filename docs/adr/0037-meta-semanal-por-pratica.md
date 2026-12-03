# 0037: Meta semanal por prática (hábito)

- Status: aceito
- Data: 2026-12-01

## Contexto

Apps de hábito (Streaks, Loop) dão uma frequência a cada hábito. Aqui só havia a meta global de dias de estudo por semana. Com o tipo Prática (ADR 0031), Duolingo e Gemini são hábitos de fato, com ritmos diferentes: um todo dia, o outro 3× por semana.

Cogitamos registrar a sessão com um toque ("✓ fiz hoje", com duração padrão), mas a ideia foi descartada. A duração varia muito (3 minutos num dia, 20 no outro), e o cronômetro já atende bem.

## Decisão

- `Registro.meta_semanal` (1–7, onde 7 significa "todo dia"). O campo **Meta** só aparece na página de itens do tipo Prática.
- A meta conta os **dias com sessão** na semana (de segunda a domingo). Várias sessões no mesmo dia contam uma vez.
- As **bolinhas da semana** (feito, hoje, futuro e a contagem "2/3") aparecem no item e no bloco Continuar. Quando a meta é atingida, ficam verdes com ✓.
- Os itens com meta sempre aparecem no Continuar, mesmo sem sessão recente (até 5 itens no total).

## Consequências

- Não há mudança na forma de registrar o estudo.
- A força do hábito (nota que cai devagar em vez de zerar a sequência) fica como próximo passo possível.

## Força do hábito e calendário por item (2026-12-01)

- **Força do hábito** (só para itens com meta): uma média móvel exponencial, com peso 0,25 por semana, do cumprimento semanal da meta (dias feitos ÷ meta, limitado a 1). A conta começa na semana da primeira sessão e olha no máximo 26 semanas. A semana atual só entra quando a meta já foi cumprida, para não punir quem está no meio da semana. Faixas: até 39% é "começando", de 40% a 69% é "em formação", e 70% ou mais é "firme". Exemplo: oito semanas cumprindo a meta dão cerca de 90%; uma semana falhada depois disso baixa para cerca de 67%, sem zerar. É o modelo do Loop Habit Tracker, preferido a uma sequência que zera com a primeira falha.
- **Calendário por item:** o mapa de calor de Progresso, filtrado por item, com os últimos 6 meses. Fica num bloco recolhível na página do item, aberto por padrão para os itens com meta. O SVG virou um include (`_calendario_svg.html`), usado nas duas páginas.

## Meta do hábito em qualquer tipo (2026-12-02)

Um curso que se pratica todo dia, como o Duolingo, tem progresso (seções, unidades) **e** hábito, e antes era preciso escolher entre os dois tipos. Agora a meta do hábito existe para qualquer tipo:

- nas práticas, e em qualquer item que já tenha meta, o campo aparece em destaque;
- nos demais, fica em "Mais detalhes … hábito".

Bolinhas, força, calendário aberto e presença no Continuar seguem a meta, não o tipo.

Também foi cogitado tirar "Concluído" das práticas, mas a ideia foi descartada: o ganho seria só de rótulo, e status diferentes por tipo complicariam o Kanban, os filtros e a IA. Para encerrar uma prática, o caminho é Pausado + Arquivar.

## Adendo: lista Hoje e meta na aba Estudo (2026-12-02)

Dois problemas apareceram no uso. A meta do hábito ficava na aba Anotações, onde ninguém a procura, e não havia como saber rapidamente "já fiz o Busuu hoje?".

- **Meta na aba Estudo.** A meta aparece junto da semana, da força do hábito e do calendário, como "🎯 definir meta do hábito" ou "Meta: todo dia · alterar". Ela tem um formulário próprio (`POST meus/<id>/meta/`) e saiu do formulário grande do item, de modo que salvar as anotações não a toca.
- **Lista Hoje, no topo de Itens.** Mostra só os itens com meta, primeiro os que faltam (○) e depois os feitos (✓, com os minutos), mais o andamento da semana ("2/3 na semana") e um contador ("1 de 3"; "✓ tudo feito" quando acabou). Os que faltam têm ▶ para começar o cronômetro e **✓ feito**, que registra uma sessão de hoje sem cronômetro (`POST meus/<id>/feito/`) e só pergunta os minutos, sugerindo os da última sessão. Isso é para quem fez a prática no app do Busuu e esqueceu de ligar o cronômetro.
- **Continuar sem hábitos.** Itens com meta saem do Continuar, para não aparecerem duas vezes. O Continuar fica com o que está em andamento sem meta.
