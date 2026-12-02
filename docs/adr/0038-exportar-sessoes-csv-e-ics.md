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
