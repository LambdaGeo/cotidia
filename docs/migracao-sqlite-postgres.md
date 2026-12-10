# Migração do SQLite para o PostgreSQL: a rotina

Passo a passo para levar os dados de um servidor Docker do SQLite para o PostgreSQL, com o
que aconteceu na primeira migração real (a VM, em 10/12/2026). O porquê da escolha está no
[ADR 0095](adr/0095-postgresql-opcional-no-servidor.md); o resumo dos comandos, no README
("Migrar do SQLite para o PostgreSQL").

O SQLite continua o padrão e é o do app desktop. Migrar só faz sentido no servidor.

## O que a migração leva e o que não leva

- **Leva** tudo o que está no banco: contas e senhas (são hashes), perfis, itens, autores,
  veículos, registros, sessões, cartões, coleções, tópicos, quem segue quem, assinaturas de
  avisos e sessões de login abertas.
- **Não leva** a mídia (capas): ela continua em `/data/midia`, no mesmo volume, e o app a
  acha no mesmo lugar.
- **Não apaga** o SQLite: `/data/academic_tracker.db` fica intacto, para voltar atrás.

## Como o `copiar_do_sqlite` trabalha

O comando (`tracker/management/commands/copiar_do_sqlite.py`) faz, nesta ordem:

1. Confere se o SQLite está na mesma versão das migrações do app. Se não estiver, para e
   pede para subir o app uma vez com ele.
2. Cria as tabelas no PostgreSQL (`migrate`) e se recusa a continuar se o banco já tiver
   dados (só os grupos de papéis, que o `migrate` cria, são tolerados).
3. Exporta o SQLite com `dumpdata --natural-foreign --natural-primary`, num processo à parte,
   com o arquivo aberto só para leitura. Ficam de fora `contenttypes` e `auth.permission`,
   que o `migrate` já recriou.
4. Importa com `loaddata`, que também acerta as sequências de id do PostgreSQL.
5. Compara, modelo por modelo, quantos registros saíram e quantos chegaram. Qualquer
   diferença é erro.

## A rotina

Na VM, todo comando `docker` leva `sudo`. Rode na pasta do app (`~/apps/academic-tracker`).

### 1. Atualizar ainda no SQLite

```bash
git pull
sudo docker compose up -d --build     # aplica as migrações novas no SQLite
```

### 2. Fazer duas cópias de segurança

```bash
sudo docker compose exec web python manage.py backup      # cópia em /data/backups
sudo docker compose exec -T web cat /data/academic_tracker.db > ~/antes-do-postgres.db
ls -lh ~/antes-do-postgres.db                               # deve ter o tamanho do banco
```

A segunda cópia fica fora do volume do Docker. Repare que o `>` é do seu shell, não do
`sudo`: o arquivo nasce como seu.

**O que não funcionou na VM:** `sudo docker compose cp web:/data/academic_tracker.db
./antes-do-postgres.db` falhou com `openat antes-do-postgres.db: permission denied`, tanto na
pasta do app quanto em `~`, mesmo com `sudo`. Quem grava o arquivo nesse caso é o próprio
Docker, e alguma restrição dele na VM impede gravar ali (não investigamos a causa; uma
instalação do Docker por snap, por exemplo, tem esse confinamento). O `exec -T ... cat >`
contorna, porque quem grava é o shell. O mesmo vale para copiar os backups para fora:
`sudo docker compose exec -T web tar -C /data -cf - backups | tar -xf -`.

### 3. Ligar o PostgreSQL no `.env`

```bash
echo "COMPOSE_FILE=compose.yaml:compose.postgres.yaml" >> .env
echo "AT_PG_SENHA=$(openssl rand -hex 24)" >> .env
```

**Guarde a `AT_PG_SENHA` fora da VM também.** Ela só existe no `.env`, e o volume `postgres`
só abre com ela.

### 4. Copiar com o app parado

```bash
sudo docker compose stop web          # ninguém escreve durante a cópia
sudo docker compose run --rm web python manage.py copiar_do_sqlite /data/academic_tracker.db
```

O `run` já sobe o serviço `db` e espera ele ficar saudável. Na VM, a saída foi:

```
Criando as tabelas no postgresql…
Exportando do SQLite…
Importando…
  auth.user: 4
  sessions.session: 11
  tracker.assinatura: 1
  tracker.autor: 42
  tracker.autoria: 46
  tracker.cartao: 30
  tracker.colecao: 4
  tracker.cronometro: 1
  tracker.desafio: 7
  tracker.entrada: 14
  tracker.item: 21
  tracker.metaestudo: 4
  tracker.metarecorte: 1
  tracker.perfil: 4
  tracker.registro: 24
  tracker.secao: 2
  tracker.seguir: 7
  tracker.sessao: 46
  tracker.topico: 9
  tracker.veiculo: 11
Pronto: 289 registros copiados, contagens iguais.
```

Só siga se a última linha for `Pronto: ... contagens iguais.` Se o comando parar com erro, o
app ainda pode voltar ao SQLite (passo "Voltar ao SQLite"), que não foi tocado.

### 5. Subir e conferir

```bash
sudo docker compose up -d
sudo docker compose ps                # db "healthy", web "running"
sudo docker compose exec web python manage.py shell -c \
  "from django.db import connection as c; print(c.vendor, c.settings_dict['NAME'])"
```

A última linha deve mostrar `postgresql cotidia`. Depois, entre no app pelo celular e pelo
computador e confira itens, coleções, sessões e cartões. As sessões de login foram copiadas,
então ninguém precisa entrar de novo.

No dia seguinte, confira se o backup diário passou a gerar `.dump` (o `pg_dump`):

```bash
sudo docker compose exec web ls -lh /data/backups
```

## Voltar ao SQLite

Apague as linhas `COMPOSE_FILE` e `AT_PG_SENHA` do `.env` e rode `sudo docker compose up -d`.
O app volta a usar `/data/academic_tracker.db` como estava antes da cópia. O que foi feito
depois da troca fica só no PostgreSQL; para trazer, use Conta → Exportar no PostgreSQL e
Importar no SQLite. O volume `postgres` continua lá até um `docker volume rm`.

Se o próprio arquivo SQLite se perder, a cópia `~/antes-do-postgres.db` volta com
`sudo docker compose exec -T web sh -c 'cat > /data/academic_tracker.db' < ~/antes-do-postgres.db`,
com o app parado.

## Restaurar um backup do PostgreSQL

```bash
sudo docker compose exec -T db pg_restore -U cotidia -d cotidia --clean --if-exists \
  < academic_tracker-AAAA-MM-DD.dump
```

## Para quem mexe no código

- O CI roda toda a suíte também em PostgreSQL (job `postgres`). Para rodar localmente:
  `AT_BANCO_URL=postgres://usuario:senha@localhost:5432/nome pytest -q`.
- Diferenças já encontradas entre os bancos, e que valem para código novo: o `NULL` vem
  primeiro no SQLite e por último no PostgreSQL (use `nulls_first`/`nulls_last` quando a
  ordem importar), e o PostgreSQL não aceita criar linhas e alterar a tabela na mesma
  migração sem `SET CONSTRAINTS ALL IMMEDIATE`. Detalhes no ADR 0095.
- O servidor PostgreSQL do compose (17) não pode passar da versão do `postgresql-client` da
  imagem web, que faz os backups. Subir de versão maior pede `pg_dump`/`pg_restore`.
