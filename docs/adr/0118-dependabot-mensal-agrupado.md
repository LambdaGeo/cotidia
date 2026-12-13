# 0118. Dependabot agrupado, uma vez por mês, e imagem no Python 3.13

- **Status:** Aceita
- **Data:** 2026-12-13
- **Relacionadas:** 0116 (versões fixadas e Dependabot semanal)

## Contexto

Na primeira semana com o Dependabot (0116), ele abriu 11 PRs de uma vez: um por ferramenta
de dev, um por action do CI e um para a imagem base. Nenhum corrigia falha de segurança
conhecida. Um PR por pacote enche a lista, cada um gasta minutos de CI, e conferir um a um
custa mais do que a atualização vale num app de uma pessoa só.

## Decisão

1. **Um PR por mês, com tudo junto.** O `.github/dependabot.yml` usa um grupo que junta pip,
   actions e Docker (`multi-ecosystem-groups`), com agenda mensal. Falha de segurança
   conhecida continua abrindo PR na hora, fora do grupo, se os alertas e as atualizações de
   segurança do Dependabot estiverem ligados nas configurações do repositório.
2. **Os 11 PRs abertos viram um.** As atualizações entram juntas: mínimos novos de pytest,
   pytest-django, ruff, bandit e setuptools no `pyproject.toml`; actions/checkout v7,
   setup-python v7, upload-artifact v7, download-artifact v8 e action-gh-release v3.
3. **Imagem no Python 3.13.** O `Dockerfile` passa para `python:3.13-slim`, e os jobs do CI
   que testam com as versões da produção (`qualidade` e `postgres`) também. O
   `requirements.txt` é gerado de novo com Python 3.13 sem mudar nenhuma versão. O
   `requires-python` segue `>=3.12`, e o executável de desktop continua em 3.12.

## Consequências

- No máximo um PR de rotina por mês para revisar.
- Uma atualização que quebre algo chega misturada com as outras; o PR mensal precisa rodar a
  suíte inteira antes do merge, e uma versão problemática pode ficar de fora com `ignore`.
- Se a configuração de grupo entre ecossistemas não for aceita pelo GitHub, o Dependabot
  mostra o erro na aba de dependências do repositório; a saída é um grupo mensal por
  ecossistema (até três PRs por mês).

## Alternativas consideradas

- **Um grupo por ecossistema:** funciona há mais tempo, mas são até três PRs por mês.
- **Manter semanal, só agrupando:** quatro vezes mais PRs sem ganho para um app pequeno.
- **Ficar no Python 3.12:** sem motivo; a suíte e a imagem passaram no 3.13.
