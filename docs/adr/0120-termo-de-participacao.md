# 0120. Termo de participação para o Cotidia como experimento de disciplina

- **Status:** Aceita
- **Data:** 2026-12-19
- **Relacionadas:** 0099 (link para criar senha), 0105 (notas privadas), 0113 (apagar a
  conta), 0117 (perfil só com login), 0119 (visitante sem nomes)

## Contexto

O Cotidia vai rodar numa VM da UFMA para a turma de Projeto e desenvolvimento de software,
de 02/02/2027 a 20/03/2027. O uso é voluntário e não entra na nota. No lugar de termos de
uso e política de privacidade completos, combinamos um termo curto de participação: o que é,
que é voluntário, o que o app guarda, quem vê, que os dados não vão para pesquisa, que as
contas são apagadas depois do fim, e o contato (lambdageo@ufma.br). A pessoa precisa ter 18
anos ou mais. O e-mail usado para mandar o link de acesso fica fora do app.

O professor cria as contas e manda a cada aluno o link para criar a senha (ADR 0099). Falta
o app mostrar o termo, registrar o aceite e apagar as contas no fim.

## Decisão

1. **Liga por variável:** `AT_TERMO=1`. Desligado (o padrão), nada muda. Os campos do texto
   vêm do ambiente: `AT_TERMO_DISCIPLINA`, `AT_TERMO_INICIO` e `AT_TERMO_FIM` (AAAA-MM-DD) e
   `AT_TERMO_CONTATO`. Campo vazio aparece no texto como "[a definir]", em destaque.
2. **Aceite antes de tudo:** quem entrou e ainda não aceitou a versão atual vai para
   `/termo/aceitar/`, com o texto e duas caixas, "Li e aceito o termo de participação." e
   "Tenho 18 anos ou mais.". Sem as duas, não entra. No primeiro acesso, isso acontece logo
   depois de criar a senha pelo link. Sair, exportar os dados e apagar a conta continuam
   abertos sem o aceite. A equipe (`is_staff`) não precisa aceitar.
3. **Registro:** `AceiteTermo` guarda a conta, a versão e a data, um registro por versão. A
   versão é `termo.VERSAO_TEXTO` mais um resumo dos campos: mudar a data de fim no ambiente
   já pede o aceite de novo. Mudou o texto do template? Suba `VERSAO_TEXTO`. No admin, a lista
   de aceites é só de leitura.
4. **Consulta:** `/termo` abre sem login. O rodapé de todas as telas leva a ele e ao contato,
   e Conta e backup mostra a data do aceite.
5. **Fim da turma:** a partir de uma semana antes de `AT_TERMO_FIM`, o Início avisa que as
   contas serão apagadas e leva a exportar. Depois do fim, `python manage.py encerrar_turma`
   lista as contas; com `--apagar`, pede para digitar APAGAR e apaga todas, menos a equipe e
   as de `--manter`. Antes do fim, recusa, a não ser com `--antes-do-fim`.

## Consequências

- O texto mora em `tracker/templates/tracker/_termo_texto.html`, com o mesmo conteúdo do
  termo revisado no Doc. Mudar o texto pede o aceite de novo, se a versão subir.
- Os backups guardam as contas apagadas até saírem da rotação (`AT_BACKUPS_GUARDADOS`,
  30 por padrão), como diz o termo.
- `tests/test_termo.py` cobre o desligado, o aceite, a volta ao aceite quando um campo muda,
  as telas livres, a equipe, o primeiro acesso pelo link, o aviso e o comando.

## Adendo (26/12/2026): texto próprio num arquivo do servidor

Com o código aberto (AGPL-3.0), o texto que vem no app não pode trazer o nome de quem mantém
um servidor em particular. O parágrafo "O que é" passou a ser genérico, e a versão do texto
subiu para 3. Quem quer um texto seu aponta `AT_TERMO_ARQUIVO` para um arquivo HTML no
servidor, montado como template do Django com os mesmos campos (`t`). A versão aceita passa a
ser um resumo do conteúdo do arquivo mais o dos campos, então editar o arquivo pede o aceite
de novo sem mexer no código. O arquivo é lido de novo quando muda, e uma conferência do Django
(`tracker.E001` e `E002`) faz o `migrate` falhar se ele não abrir ou não montar.

Alternativas: editar no /admin (precisaria de modelo, histórico e cuidado com HTML vindo do
banco; o arquivo cabe no backup do servidor e é editado por quem já cuida do `.env`) e
Markdown (mais simples de escrever, mas o texto atual usa HTML e links do app).

## Adendo: contato do mantenedor (2026-12-28)

O contato atual do projeto é `profsergiocosta@gmail.com`. Para o termo de uma turma mantida pelo autor, configure `AT_TERMO_CONTATO` com o novo e-mail no ambiente do servidor, se ele for o contato responsável. A configuração existente não é alterada automaticamente.

## Alternativas consideradas

- **Caixas no formulário de criar senha:** um passo a menos, mas não serve para quem já tem
  conta nem para uma versão nova do texto. A tela própria cobre os três casos.
- **Termos de uso e política completos:** escritos e guardados no Doc, mas pesados demais para
  um experimento de um semestre.
- **Apagar as contas sozinho na data:** um erro na data apagaria tudo sem volta. O comando
  mostra a lista antes e pede confirmação.
