# 0099. Senha esquecida: link de uso único gerado pelo administrador, sem e-mail

- **Status:** Aceita
- **Data:** 2026-12-10
- **Relacionadas:** 0080 (telas de acesso), 0096 (papéis), 0098 (limite de login)

## Contexto

O Cotidia não tinha "esqueci minha senha". Quem esquecia dependia de o administrador trocar a
senha no `/admin` ou com `manage.py changepassword` e mandar a senha nova à pessoa, que a
lia numa mensagem e talvez nunca a trocasse. Com o limite de login (ADR 0098), a mensagem de
bloqueio já mandava falar com o administrador.

A recuperação por e-mail do Django pede um serviço de envio (Gmail com senha de app, Brevo),
com credenciais e entrega a configurar. Para uma turma, que já tem um canal com o professor,
basta o administrador gerar um link e mandá-lo por esse canal.

O app pode ficar aberto na internet pelo Tailscale Funnel, então o link é uma credencial:
quem o tiver entra na conta.

## Decisão

- **Onde se gera:** na conta da pessoa no `/admin`, o botão "Gerar link para criar senha
  nova" leva a uma página que explica o link e pede confirmação (POST). Só superusuário
  gera; curadoria e moderação (ADR 0096), mesmo com `change_user`, recebem 403. Conta
  desativada não recebe link. O histórico da conta registra quem gerou e quando, sem o link.
- **O código é o token do Django** (`PasswordResetTokenGenerator`): depende da senha atual e
  do último login, então deixa de valer quando a senha muda (vale uma vez) e vence em
  `AT_LINK_SENHA_HORAS` (72 por padrão, `PASSWORD_RESET_TIMEOUT`). Não há tabela nova.
- **O código vai depois do `#`**: `/senha/nova/#<uid>.<token>`. O navegador não envia o `#`
  ao servidor, então o código não aparece no registro de acessos do uvicorn, do proxy ou do
  Tailscale, nem no Referer, nem na prévia que um app de mensagens busca. A página lê o
  `#`, tira-o da barra de endereço e manda o código num POST. Válido, ele fica na sessão
  (como no fluxo do próprio Django) e a página mostra o formulário.
- **Formulário:** um campo de senha com o olho, como o cadastro (ADR 0080), e as mesmas
  regras de senha. Ao salvar, a pessoa já entra; as outras sessões da conta caem (o Django
  invalida as sessões quando a senha muda) e a pausa de login da conta (ADR 0098) é tirada.
- **Textos:** a tela de entrar e a mensagem de bloqueio dizem "peça a quem administra este
  Cotidia um link para criar uma nova". A página do admin diz que o link é secreto, que deve
  ir em mensagem direta, nunca num grupo, que vale uma vez e quando vence.
- No modo desktop, sem login, o botão não aparece e a página responde 404.

## Consequências

- Nenhum serviço externo nem credencial a mais. O professor gera e manda o link em segundos.
- Gerar um link novo não cancela o anterior: os dois valem até a senha mudar ou vencerem.
  Quem precisar cancelar um link vazado troca a senha da conta no admin.
- A página precisa de JavaScript para ler o `#`; sem ele, avisa.
- O link usa o endereço pelo qual o administrador acessou o admin. Gere-o pelo endereço que
  os alunos usam (o do Funnel), não por `localhost`.
- Quem tem acesso à sessão do administrador ou ao banco já tinha a conta nas mãos; o link
  não abre nada novo.

## Alternativas consideradas

- **Recuperação por e-mail (fluxo pronto do Django):** depende de um serviço de envio e de
  todos terem e-mail cadastrado; fica para quando o app sair da turma.
- **`PasswordResetConfirmView` com o token no caminho:** pronto, mas o token passaria pelo
  registro de acessos e pelo proxy antes de ser usado.
- **Administrador define uma senha provisória:** a senha trafega pelo canal e quase nunca é
  trocada.
