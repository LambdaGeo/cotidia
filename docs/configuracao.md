# Configuração: as variáveis `AT_`

O Cotidia se configura por variáveis de ambiente que começam com `AT_`. No Docker, elas ficam
no arquivo `.env` (copie de [`.env.exemplo`](../.env.exemplo)); sem Docker, exporte-as no
terminal. Depois de mudar o `.env`, rode `docker compose up -d` para valer. O código que lê cada
uma está em [`config/settings.py`](../config/settings.py).

## O mínimo para um servidor

```
AT_CHAVE_SECRETA=   # gere com: openssl rand -hex 32
AT_HOSTS=seu.dominio,localhost,127.0.0.1
AT_ORIGENS_CONFIAVEIS=https://seu.dominio
AT_HTTPS=1          # atrás de HTTPS
```

Com `AT_DEBUG=0` (o padrão da imagem Docker), o app não sobe sem uma `AT_CHAVE_SECRETA`
própria de 32 caracteres ou mais.

## Básico

| Variável | Padrão | Para quê |
|---|---|---|
| `AT_CHAVE_SECRETA` | chave de desenvolvimento | `SECRET_KEY` do Django. Obrigatória com `AT_DEBUG=0` |
| `AT_DEBUG` | `1` fora do Docker; `0` na imagem | `1` só para desenvolver: mostra erros e desliga as exigências de produção |
| `AT_HOSTS` | `127.0.0.1,localhost` | nomes e IPs aceitos, separados por vírgula. O primeiro que não for localhost vira o endereço dos links de senha |
| `AT_ORIGENS_CONFIAVEIS` | vazio | origens aceitas no CSRF, ex. `https://seu.dominio` |
| `AT_PUBLICAR` | `8000` | só no `compose.yaml`: onde a porta é publicada. `127.0.0.1:8000` deixa o app visível só na própria máquina (atrás de um proxy ou do Tailscale) |

## Banco, arquivos e backup

| Variável | Padrão | Para quê |
|---|---|---|
| `AT_BANCO` | `academic_tracker.db` (no Docker, `/data/academic_tracker.db`) | arquivo SQLite. A pasta dele também guarda a mídia |
| `AT_BANCO_URL` | vazio | `postgres://usuario:senha@host:5432/nome` usa PostgreSQL ([ADR 0095](adr/0095-postgresql-opcional-no-servidor.md), [migração](migracao-sqlite-postgres.md)) |
| `AT_PG_SENHA` | (obrigatória com `compose.postgres.yaml`) | senha do PostgreSQL do compose. Gere com `openssl rand -hex 24` e guarde fora do servidor também |
| `AT_MIDIA` | pasta `midia/` ao lado do banco | onde ficam as capas e outros arquivos enviados |
| `AT_BACKUPS` | vazio (no Docker, `/data/backups`) | pasta do backup diário automático do banco. Vazio desliga |
| `AT_BACKUPS_GUARDADOS` | `30` | quantos backups diários ficam |
| `AT_ENVIO_MAXIMO_MB` | `10` | maior envio aceito (capas, importação). Acima disso, o envio é cortado antes de chegar ao disco |

## Quem entra e o que aparece

| Variável | Padrão | Para quê |
|---|---|---|
| `AT_CADASTRO` | `1` | `0` fecha o cadastro: só entra quem tem conta criada pelo administrador |
| `AT_SOCIAL` | `1` | `0` desliga feed, pessoas, perfis e seguir (servidor de uso pessoal) |
| `AT_VITRINE` | `1` | `0` pede login nas páginas de item, autor e coleção pública ([ADR 0122](adr/0122-vitrine-fechavel.md)) |
| `AT_SESSAO_HORAS` | `336` (2 semanas) | quanto dura o login. Em computadores de laboratório, `12` |
| `AT_LINK_SENHA_HORAS` | `72` | validade do link de criar ou trocar senha que o administrador gera ([ADR 0099](adr/0099-link-de-senha-gerado-pelo-admin.md)) |
| `AT_OFFLINE` | `1` | `0` não guarda cópia das páginas no aparelho (computadores compartilhados). A fila da revisão continua ([ADR 0133](adr/0133-uso-sem-rede.md)) |

## Turma de disciplina

O passo a passo está em [Usar o Cotidia numa turma](turma.md).

| Variável | Padrão | Para quê |
|---|---|---|
| `AT_TERMO` | `0` | `1` pede o aceite do termo de participação antes de usar o app ([ADR 0120](adr/0120-termo-de-participacao.md)) |
| `AT_TERMO_DISCIPLINA` | vazio | nome da disciplina, mostrado no termo |
| `AT_TERMO_INICIO` | vazio | início do uso, `AAAA-MM-DD` |
| `AT_TERMO_FIM` | vazio | fim do uso, `AAAA-MM-DD`. Uma semana antes, o app avisa e leva à página Leve seus dados |
| `AT_TERMO_CONTATO` | vazio | e-mail de contato mostrado no termo |
| `AT_TERMO_ARQUIVO` | vazio | caminho de um arquivo HTML com o texto próprio do termo. Vazio usa o texto que vem no app. Editar o arquivo pede o aceite de novo. Veja [Usar numa turma](turma.md#o-texto-do-termo) |

## Segurança e rede

| Variável | Padrão | Para quê |
|---|---|---|
| `AT_HTTPS` | `0` com `AT_DEBUG=1`; senão `1` | cookies só por HTTPS e confiança no `X-Forwarded-Proto` do proxy. `0` para testar sem HTTPS |
| `AT_REDIRECIONAR_HTTPS` | `0` | `1` manda http para https. Pede `AT_HTTPS=1` e um proxy que avise que é HTTPS |
| `AT_HSTS_SEGUNDOS` | `0` | liga o HSTS. Comece com `3600` e suba para `31536000` depois de uma semana sem problema |
| `AT_CSP` | `1` (no desktop, `0`) | Content-Security-Policy. `relatorio` só avisa no console do navegador; `0` desliga ([ADR 0117](adr/0117-perfil-com-login-admin-restrito-e-csp.md)) |
| `AT_ADMIN_CAMINHO` | `admin` | endereço do painel de administração, ex. `gestao-7f3k` |
| `AT_ADMIN_REDES` | vazio (qualquer rede) | redes de onde o painel abre, ex. `100.64.0.0/10,fd7a:115c:a1e0::/48` (as do Tailscale). Fora delas, 404 |
| `AT_PROXIES_CONFIAVEIS` | `127.0.0.0/8,::1,172.16.0.0/12` | proxies cujo `X-Forwarded-For` vale como endereço de quem acessa (limite de login e `AT_ADMIN_REDES`) |
| `AT_LOGIN_TENTATIVAS` | `5` | senhas erradas seguidas, por conta e endereço, antes de pausar o login ([ADR 0098](adr/0098-limite-de-tentativas-de-login.md)) |
| `AT_LOGIN_TENTATIVAS_CONTA` | 4 × `AT_LOGIN_TENTATIVAS` | o mesmo, por conta, de qualquer endereço |
| `AT_LOGIN_TENTATIVAS_IP` | `50` | o mesmo, por endereço, em qualquer conta |
| `AT_LOGIN_BLOQUEIO_MINUTOS` | `15` | quanto dura a pausa |

## Avisos do cronômetro (Web Push)

Sem as três, os avisos ficam desligados ([ADR 0093](adr/0093-avisos-do-cronometro-por-push.md)).
Gere as chaves com `docker compose run --rm web python manage.py gerar_vapid`.

| Variável | Padrão | Para quê |
|---|---|---|
| `AT_VAPID_PUBLICA` | vazio | chave pública |
| `AT_VAPID_PRIVADA` | vazio | chave privada. Trate como senha |
| `AT_VAPID_CONTATO` | vazio | `mailto:` de quem cuida do servidor, pedido pelos serviços de push |

## Internas

Estas o próprio app ou a imagem definem. Não costuma ser preciso mexer.

| Variável | Para quê |
|---|---|
| `AT_MODO` | `web` ou `desktop`. O lançador do desktop põe `desktop` |
| `AT_SEGREDO_JANELA` | segredo que a janela do desktop usa para entrar. O lançador sorteia a cada abertura |
| `AT_PASTA_LOCAL` | pasta de dados do app desktop (usada nos testes e no CI) |
| `AT_ESTATICOS_COM_HASH` | o `collectstatic` da imagem usa `1` para dar hash e compressão aos estáticos ([ADR 0097](adr/0097-desempenho-com-muitos-dados.md)) |
