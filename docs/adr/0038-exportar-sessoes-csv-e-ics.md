# 0038: Exportar sessões para time trackers (CSV) e calendário (.ics)

- Status: aceito
- Data: 2026-12-02

## Contexto

Queremos que o tempo de estudo possa sair do app, para uma integração futura ou só para não ficar preso a ele. Não existe formato padrão entre os time trackers. Na prática, eles se entendem por CSV:

- o **Toggl Track** tem um importador universal que mapeia colunas, e reconhece os cabeçalhos do próprio relatório detalhado;
- o **Clockify** exige Email, Start date, Start time e Duration, com cabeçalhos em inglês (a importação de tempo é dos planos pagos);
- o **Kimai** importa planilhas no formato do Toggl e do Clockify.

Todos pedem a hora de início, que o app não guardava: a sessão tinha só data e minutos.

## Decisão

- **`Sessao.inicio`:** sessões do cronômetro passam a guardar a hora em que começaram, calculada como o fim menos o tempo contado, sem as pausas. Sessões lançadas à mão continuam sem hora.
- **CSV** (`/progresso/sessoes.csv`), com os cabeçalhos do relatório detalhado do Toggl: User, Email, Client, Project, Task, Description, Billable, Start/End date, Start/End time, Duration (hh:mm:ss) e Tags. O mapeamento:
  - Project é a primeira coleção do item (em ordem alfabética), ou o tipo do item;
  - Description é o título, mais a nota da sessão numa linha só;
  - Tags são os tópicos;
  - Client é "Academic Tracker".
- **iCalendar** (`/progresso/sessoes.ics`): um evento por sessão, em UTC, com UID estável (`sessao-<id>@academic-tracker`), linhas dobradas e texto escapado segundo a RFC 5545. Abre no Google Agenda e no Outlook.
- **Sessões sem hora** entram com horário nominal: a partir das 08:00 do dia, uma depois da outra, sem sobreposição.
- O acesso é pelo bloco "Levar as sessões para outro app", no fim de Progresso. O backup JSON também passou a levar `inicio`.

## Consequências

- Dá para migrar para o Toggl, o Clockify ou o Kimai, ou levar as sessões para uma planilha, sem perder item, coleção, tópicos ou nota.
- O horário das sessões antigas é fictício, e a interface avisa.

## Corrigir o tempo e modo foco (2026-12-02)

Mais dois recursos vindos dos time trackers:

- **Corrigir o tempo:**
  - No painel de "Parar", os minutos são editáveis: é o caso de quem esqueceu o cronômetro ligado.
  - Se o cronômetro fica mais de 2 h rodando sem pausa (fora do modo foco), a barra pergunta "Ligado há 2h50. Ainda estudando?".
  - No Histórico do item, cada sessão abre a página **Editar sessão**, com minutos, dia, anotações e "parei em", além de apagar. Mudar o dia apaga a hora de início guardada, que deixa de valer.
- **Modo foco (Pomodoro):**
  - "🍅 Foco 25′" ao lado de "Começar agora" (e `foco=True` no MCP) inicia um bloco com contagem regressiva e a barra em tom de vermelho.
  - No fim do bloco, o celular vibra e toca três bipes, e aparecem "☕ Pausa de 5 min", "+25 min" e "Parar".
  - A pausa tem contagem própria e, no fim, oferece "🍅 Próximo bloco".
  - A sessão grava só o tempo de foco: as pausas não contam.
  - `Cronometro.foco_minutos` guarda a meta acumulada de minutos contados; cada novo bloco soma 25 ao tempo já contado.
  - Limitação: o sinal depende da página aberta. Com a tela apagada, o navegador pode segurar o aviso até a pessoa voltar, mas o estado continua certo, porque é calculado no servidor.

## Página de sessões, dia a dia (2026-12-02)

As "Sessões recentes" ficavam escondidas num bloco recolhido no fim de Progresso. Agora Progresso tem duas abas, **Resumo · Sessões**, e a segunda é um timesheet:

- as sessões aparecem agrupadas por dia (Hoje, Ontem, Seg 30/11…), com o total de cada dia;
- cada linha mostra o horário de início e fim (ou "sem hora", nas lançadas à mão), o item, os minutos, o "parei em" e o começo da anotação, e um toque abre a edição da sessão;
- os períodos são 7 dias, 30 dias e 3 meses, e `?item=<id>` filtra um item só, restrito aos itens da própria pessoa;
- a exportação (CSV e .ics) passou para essa aba.

A barra de navegação não ganhou uma quinta aba: o timesheet fica dentro de Progresso.
