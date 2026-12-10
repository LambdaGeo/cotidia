# 0095. PostgreSQL opcional no servidor, SQLite continua o padrão

- Status: Aceita
- Data: 2026-12-10
- Relacionadas: 0002 (Django e SQLite), 0016 (Docker, imagem única), 0022 (modo desktop),
  0023 (sincronização pessoal)

## Contexto e problema

O Cotidia nasceu com SQLite ([0002](0002-django-e-sqlite.md)): um arquivo, nada a instalar.
Isso continua certo para o app desktop e para um Docker de uso pessoal. Mas o servidor na
VM passou a ser usado todo dia, pelo celular e pelo computador, com o laço de avisos
([0093](0093-avisos-do-cronometro-por-push.md)) escrevendo ao mesmo tempo que as páginas.
O PostgreSQL lida melhor com escritas simultâneas, tem ferramentas de backup próprias e é
o banco que se espera de um servidor. A pergunta é como oferecê-lo sem perder o modo
simples e sem obrigar ninguém a migrar, e como levar os dados que já estão no SQLite.

## Opções consideradas

1. **Trocar de vez para PostgreSQL.** Obriga um servidor de banco até no desktop, que
   deve abrir com um clique. Descartada.
2. **`dj-database-url` para ler a URL do banco.** Uma dependência para um parse de
   vinte linhas. Descartada.
3. **SQLite por padrão; PostgreSQL quando `AT_BANCO_URL` estiver definida (escolhida).**

## Decisão

- **Configuração.** Sem `AT_BANCO_URL`, nada muda: SQLite em `AT_BANCO`. Com
  `AT_BANCO_URL=postgres://usuario:senha@host:5432/nome`, o Django usa PostgreSQL
  (psycopg 3, no extra `postgres` do `pyproject.toml`; a imagem Docker já traz).
  `AT_BANCO` continua dizendo onde ficam a mídia (capas) e, no Docker, os backups: `/data`.
- **Docker.** `compose.postgres.yaml` acrescenta o serviço `db` (`postgres:17-alpine`,
  com volume próprio e healthcheck) e aponta o `web` para ele. Liga-se no `.env` com
  `COMPOSE_FILE=compose.yaml:compose.postgres.yaml` e `AT_PG_SENHA`, sem mudar comandos.
- **Backup diário.** Com PostgreSQL, o mesmo laço e o comando `backup` usam
  `pg_dump --format=custom` e gravam `academic_tracker-AAAA-MM-DD.dump` (volta com
  `pg_restore`), guardando os 30 mais recentes. A senha vai pela variável `PGPASSWORD`,
  nunca na linha de comando. A imagem instala o `postgresql-client` do Debian (17 no
  trixie); a versão do servidor no compose não pode passar dela.
- **Migração dos dados:** `python manage.py copiar_do_sqlite /data/academic_tracker.db`.
  Ele recusa um SQLite em outra versão das migrações e um destino com dados; cria as
  tabelas; exporta com `dumpdata --natural-foreign --natural-primary` (sem
  `contenttypes` e `auth.permission`, que o `migrate` recria) num processo à parte, com o
  arquivo aberto só para leitura; importa com `loaddata` (que acerta as sequências de id
  no PostgreSQL) e confere, modelo por modelo, se as contagens batem. Senhas vão junto,
  porque são hashes, e a mídia não sai do lugar.
- **Testes nos dois bancos.** O CI ganha um job que roda toda a suíte com PostgreSQL.
  Rodá-la achou três diferenças, corrigidas:
  - Ordem de `NULL`: o SQLite põe primeiro, o PostgreSQL por último. Nas coleções, as
    entradas sem seção agora vêm antes de forma explícita (`nulls_first`).
  - A migração 0035 cria linhas e altera a tabela na mesma transação; o PostgreSQL só
    aceita isso conferindo as chaves estrangeiras antes (`SET CONSTRAINTS ALL IMMEDIATE`,
    só nele). Bancos que já passaram por ela não rodam de novo; nada muda para eles.
  - Dois testes dependiam de o SQLite em memória dividir a conexão entre threads ou de
    sobrar tabela antiga ao fim; passaram a gravar de fato e a voltar à última migração.

## Consequências

- O modo offline e o desktop seguem sem servidor de banco; o servidor pode ter PostgreSQL.
- Toda mudança passa a ser testada nos dois bancos, o que segura diferenças como a do
  `NULL` antes de chegarem à VM.
- A imagem cresce alguns MB com o `postgresql-client`, mesmo para quem usa SQLite.
- Atualizar o PostgreSQL de versão maior (17 → 18) pede `pg_dump`/`pg_restore`, não
  só trocar a imagem; o cliente da imagem web precisa acompanhar.
- O backup com SQLite pode ser aberto direto; o do PostgreSQL precisa de `pg_restore`.

## Alternativas consideradas

- **Backup em JSON (`dumpdata`) para os dois bancos:** independente de versão, mas lento
  e sem as garantias de um `pg_dump`. Continua disponível em Conta → Exportar.
- **Rodar o `pg_dump` dentro do container `db`:** evitaria o cliente na imagem web, mas o
  laço de backup roda no `web` e precisaria de acesso ao Docker. Descartada.
