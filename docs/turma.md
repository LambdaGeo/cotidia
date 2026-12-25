# Usar o Cotidia numa turma

Passo a passo para um servidor de disciplina: ligar o termo, criar as contas dos alunos,
entregar os links e apagar tudo no fim. As decisões por trás estão nas ADRs 0099 (link de
senha), 0120 (termo), 0122 (vitrine), 0123 (teste de invasão) e 0124 (contas em lote).

## 1. Configurar o servidor

No `.env` do servidor da turma, além do que o README pede para o servidor em si:

```
# Como no README; o endereço que os alunos usam vem primeiro em AT_HOSTS.
AT_HOSTS=vm-ufma.tail1234.ts.net,localhost,127.0.0.1
AT_HTTPS=1
# Só entra quem tem conta criada por você; item, autor e coleção pedem login.
AT_CADASTRO=0
AT_VITRINE=0
AT_TERMO=1
AT_TERMO_DISCIPLINA=Projeto e desenvolvimento de software
AT_TERMO_INICIO=2027-02-02
AT_TERMO_FIM=2027-03-20
AT_TERMO_CONTATO=lambdageo@ufma.br
# Login de 12 horas (laboratórios), /admin só pelos seus aparelhos no Tailscale.
AT_SESSAO_HORAS=12
# Sem cópia de páginas no aparelho (laboratórios; ADR 0133). A fila da revisão continua.
AT_OFFLINE=0
AT_ADMIN_REDES=100.64.0.0/10
# Depois de uma semana sem problema, 31536000.
AT_HSTS_SEGUNDOS=3600
```

Depois, `docker compose up -d`. A migração do termo roda sozinha.

## 2. Criar as contas

Cada aluno precisa de um usuário e de um nome. O e-mail não fica no app: você manda o link
por fora, pelo canal da turma ou em mensagem direta.

### A turma inteira, com uma lista

Faça um arquivo `alunos.csv` com uma pessoa por linha (vírgula, ponto e vírgula ou
tabulação; o cabeçalho e linhas com `#` são pulados):

```
usuario,nome
ana.silva,Ana Silva
bruno.costa,Bruno Costa
```

O usuário aceita letras, números e `@ . + - _`, sem espaço. Antes, veja o que seria feito:

```
docker compose exec -T web python manage.py criar_turma --simular < alunos.csv
```

Depois, crie as contas e guarde os links num arquivo:

```
docker compose exec -T web python manage.py criar_turma < alunos.csv > links.csv
```

`links.csv` traz `usuario;nome;link` e abre numa planilha. O resumo aparece no terminal.

- A lista inteira é conferida antes: com um usuário repetido ou inválido, nada é criado, e o
  comando diz a linha.
- Rodar de novo com a lista atualizada só cria quem falta. Quem já tem conta não muda.
- `--links-de-novo` gera link novo para quem tem conta e ainda não criou a senha.

### Uma pessoa, pelo shell

```
docker compose exec web python manage.py shell
>>> from tracker.turma import aluno, turma
>>> aluno("ana.silva", "Ana Silva")
'https://vm-ufma.tail1234.ts.net/senha/nova/#MQ.…'
>>> turma("bruno.costa,Bruno Costa\ncarla.dias,Carla Dias")
```

`aluno` cria a conta se faltar e devolve o link. Para quem já tem conta e ainda não criou a
senha, devolve um link novo. `turma` faz o mesmo para várias pessoas e imprime os links.
Nenhum dos dois gera link para quem já criou a senha ou para a equipe.

### De onde vem o endereço do link

É o primeiro nome de `AT_HOSTS` que não seja localhost, com `https` quando `AT_HTTPS=1`. Se
`AT_HOSTS` tiver só localhost, diga o endereço: `--endereco https://...` no comando ou
`aluno(..., endereco="https://...")` no shell. Ele precisa estar em `AT_HOSTS`.

## 3. Entregar os links

- Cada link vale **uma vez** e vence em **72 horas** (`AT_LINK_SENHA_HORAS`). Gere perto do
  dia de entregar.
- Mande cada link só para o aluno dele. Quem abre o link entra na conta.
- Apague `links.csv` depois de enviar.
- Ao abrir o link, o aluno cria a senha, lê e aceita o termo e entra. O navegador dele fica
  conhecido, e um colega na mesma rede não consegue pausar o login dele ali.

Link vencido ou perdido: gere outro com `aluno("usuario")` no shell ou com
`criar_turma --links-de-novo`. Senha esquecida depois do primeiro acesso: no `/admin`, abra a
conta e use **Gerar link para criar senha nova**.

## 4. No fim da disciplina

Uma semana antes de `AT_TERMO_FIM`, o app avisa os alunos e leva à página Leve seus dados.
Depois do fim:

```
docker compose exec web python manage.py encerrar_turma            # só lista
docker compose exec web python manage.py encerrar_turma --apagar   # pede para digitar APAGAR
```

As contas da equipe ficam. As cópias de backup antigas saem sozinhas em até 30 dias.
