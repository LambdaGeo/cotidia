# 0098. Limite de tentativas de login por conta e por endereço, com o IP real atrás do Tailscale

- Status: Aceita
- Data: 2026-12-10
- Relacionadas: 0022 (modo desktop), 0095 (PostgreSQL no servidor), 0096 (papéis)

## Contexto e problema

O servidor pode passar a ficar aberto na internet pelo Tailscale Funnel, para os alunos da
disciplina. Isso traz robôs tentando senhas. Já havia um limite simples em
`tracker/login.py` (5 erros por usuário, 20 por endereço, 15 minutos), sem ADR, com três
falhas:

1. **Todos tinham o mesmo endereço.** O `tailscale serve` (e o Funnel) roda na VM e
   repassa ao container; o Django via em `REMOTE_ADDR` o endereço do proxy (a rede do
   Docker, 172.x), nunca o do aluno. Bastavam 20 senhas erradas, de qualquer pessoa, para
   travar o login de todo mundo por 15 minutos.
2. **O `/admin` tinha outro login**, sem limite nenhum.
3. **Um aluno podia travar a conta de outro** errando a senha dele 5 vezes, e o limite por
   endereço era apertado para uma turma inteira saindo pelo mesmo IP da universidade.

## Opções consideradas

- **django-axes**: completo (registro em banco, painel no admin), mas é uma dependência a
  mais, guarda cada tentativa no banco e pede a mesma configuração de proxy (via
  `django-ipware`). Para uma turma, é mais do que precisamos.
- **`--forwarded-allow-ips` do uvicorn**: o uvicorn reescreveria o endereço, mas a regra
  ficaria no comando do container, sem teste automático.
- **Melhorar a implementação própria, com cache, e resolver o IP no Django (escolhida)**:
  poucas linhas, testável, sem dependência.

## Decisão

- **Endereço do cliente** (`ip_do_cliente`): só acreditamos no `X-Forwarded-For` quando
  quem conectou é um proxy confiável (`AT_PROXIES_CONFIAVEIS`, padrão
  `127.0.0.0/8,::1,172.16.0.0/12`: o loopback e as redes do Docker). O cabeçalho é lido da
  direita para a esquerda, e vale o primeiro endereço que não é proxy confiável; o que vem
  antes pode ter sido escrito pelo cliente. O Tailscale substitui o cabeçalho pelo endereço
  de quem conectou (o IP público, no Funnel; o 100.x, na rede privada), então não há como
  forjar. Quem conecta direto, de fora dessas redes, não tem o cabeçalho considerado.
- **Três contagens**, num prazo de `AT_LOGIN_BLOQUEIO_MINUTOS` (15):
  - conta + endereço: `AT_LOGIN_TENTATIVAS` (5). É o caso de quem esqueceu a senha e
    só bloqueia aquela pessoa naquele endereço;
  - conta, de qualquer endereço: `AT_LOGIN_TENTATIVAS_CONTA` (20). Pega quem troca de
    endereço para adivinhar uma senha; para travar a conta de um colega, é preciso errar 20
    vezes;
  - endereço, em qualquer conta: `AT_LOGIN_TENTATIVAS_IP` (50). Pega quem testa muitas
    contas e deixa folga para uma sala inteira atrás do mesmo IP.
- O erro que atinge um limite já mostra o bloqueio, e a pausa dura o prazo inteiro a partir
  dele. Durante a pausa, nem a senha certa é conferida (resposta 429).
- **Mensagens:** a dois erros do bloqueio, a tela avisa ("Restam 2 tentativas antes de o
  login desta conta ficar pausado por 15 minutos"). No bloqueio, diz até que horas
  ("pausado até às 16:42") e, se for a conta, que quem esqueceu a senha fala com quem
  administra. As mensagens não revelam se a conta existe: a contagem é pelo nome digitado.
- **`/admin/login/` redireciona para `/entrar/`** (com o `next`), então o admin passa pelo
  mesmo limite. No modo desktop, que não tem tela de login, o admin fica como estava.
- Continua no cache em memória do processo: o container roda um processo do uvicorn.

## Consequências

- Atrás do `tailscale serve` ou do Funnel na mesma VM, nada a configurar: o padrão cobre o
  caminho. Com outro proxy (Nginx em outra máquina), é preciso pôr o endereço dele em
  `AT_PROXIES_CONFIAVEIS`.
- Quem tiver endereço nas redes do padrão e conectar direto ao container (sem passar pelo
  proxy) consegue escolher o próprio endereço e escapar da contagem por endereço. As
  contagens por conta continuam valendo. Publicar a porta só em `127.0.0.1` (como o README
  recomenda) fecha esse caminho.
- Reiniciar o app zera as contagens. Com mais de um processo, cada um contaria à parte;
  aí será preciso um cache compartilhado (banco ou Redis).
- Não há registro das tentativas nem tela para desbloquear: para liberar antes, reinicia-se
  o app.
