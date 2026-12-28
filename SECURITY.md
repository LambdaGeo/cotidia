# Segurança

## Como avisar de uma falha

Não abra issue pública para uma falha de segurança. Mande os detalhes para
**profsergiocosta@gmail.com**, ou use *Report a vulnerability* na aba *Security* do repositório no
GitHub, que mantém o aviso privado até a correção.

Ajuda muito dizer:

- a versão (ou o commit) e o modo: servidor (Docker, SQLite ou PostgreSQL) ou app desktop;
- os passos para reproduzir e o que dá para ver ou fazer que não deveria;
- se precisou de conta, e de que tipo (comum, administrador, sem login).

O mantenedor responde assim que puder. Depois da correção, a falha entra no [CHANGELOG](CHANGELOG.md)
com o crédito a quem avisou, se a pessoa quiser.

## Versões cobertas

Só a versão mais recente recebe correções de segurança.

## Como o projeto cuida disso

- Autorização centralizada nos serviços e uma varredura nos testes que entra como outra
  pessoa em todas as rotas ([ADR 0004](docs/adr/0004-autorizacao-na-camada-de-servicos.md)).
- `ruff` (regras de segurança), `bandit`, `pip-audit` e `gitleaks` no CI.
- Configuração de produção em [docs/configuracao.md](docs/configuracao.md): chave própria,
  HTTPS, HSTS, `/admin` restrito por rede, Content-Security-Policy e limite de tentativas de
  login.
- Testes de invasão da configuração de turma em
  [scripts/teste-de-invasao](scripts/teste-de-invasao/README.md), com as correções na
  [ADR 0123](docs/adr/0123-achados-do-teste-de-invasao.md).
