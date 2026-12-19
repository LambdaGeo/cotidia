# 0124. Comando criar_turma: contas da turma em lote, com o link de criar senha

- **Status:** Proposta
- **Data:** 2026-12-19
- **Relacionadas:** 0099 (link de senha), 0120 (termo), 0123 (aparelho conhecido)

## Contexto

Na turma, o cadastro fica fechado (`AT_CADASTRO=0`) e cada aluno entra pela primeira vez por
um link de criar senha. No /admin, isso é uma conta e um link por vez: para uma turma
inteira, são muitos cliques, e os links vencem em 72 horas. O e-mail institucional não fica
guardado no app (decisão do termo), então o app não manda os links.

## Decisão

A lógica fica em `tracker/turma.py` e tem duas portas:

- `python manage.py criar_turma [lista]`, que lê a lista da entrada padrão ou de um arquivo;
- no `manage.py shell`, `aluno("ana.silva", "Ana Silva")`, que devolve o link de uma pessoa,
  e `turma(texto_ou_lista)`, que imprime e devolve os links de várias.

A lista tem usuário e nome por linha (vírgula, ponto e vírgula ou tabulação; cabeçalho,
linhas em branco e linhas com # são pulados). Em qualquer porta:

1. a lista inteira é conferida antes de criar qualquer conta: usuário vazio, com caractere
   que o Django não aceita ou repetido (sem diferença entre maiúsculas e minúsculas) cancela
   tudo;
2. as contas que faltam são criadas sem senha e sem e-mail, com o nome em `first_name`;
3. contas que já existem não mudam: quem ainda não criou a senha ganha link novo (no shell,
   sempre; no comando, com `--links-de-novo`); quem já criou não ganha link; a equipe
   (`is_staff`) e contas desativadas nunca ganham;
4. o endereço do link é o primeiro nome de `AT_HOSTS` que não seja localhost, com https
   quando `AT_HTTPS=1`. Só se `AT_HOSTS` tiver apenas localhost é preciso dizer o endereço
   (`--endereco`, ou `endereco=` no shell), e ele precisa estar em `AT_HOSTS`.

O comando imprime na saída padrão a tabela `usuario;nome;link` e, na saída de erro, o
resumo e o prazo dos links; `--simular` mostra o que seria feito sem criar nada. O link é o
mesmo do /admin (ADR 0099): o código vai depois do `#`, vale uma vez e vence em
`AT_LINK_SENHA_HORAS`. Criar a senha pelo link já marca o navegador como conhecido (ADR 0123)
e leva ao termo (ADR 0120).

## Consequências

- Uma turma inteira sai num comando, e rodar de novo com a lista atualizada só cria quem
  entrou depois.
- A tabela de links dá entrada nas contas enquanto vale. Ela não fica no servidor nem nos
  registros do app; quem administra manda cada link só ao aluno dele e apaga a lista depois.
- No Docker, a lista entra pela entrada padrão (`exec -T ... < alunos.csv`), sem copiar
  arquivo para dentro do contêiner; para um aluno só, o shell basta.

## Alternativas consideradas

- **Ação em lote no /admin:** precisaria de uma tela para colar a lista e outra para mostrar
  os links; o comando faz o mesmo com menos código e sem deixar os links numa página web.
- **Mandar os links por e-mail:** exigiria guardar o e-mail institucional, o que o termo diz
  que não acontece.
