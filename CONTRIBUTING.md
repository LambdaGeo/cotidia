# Como contribuir

Obrigado pelo interesse no Cotidia. O projeto é escrito em português (código, telas,
documentação e mensagens de commit), e contribuições são bem-vindas: correções, testes,
documentação e recursos novos.

## Antes de começar

- Para um recurso novo ou uma mudança de comportamento, abra uma issue antes e descreva o
  problema. Muitas escolhas já têm um porquê registrado nos [ADRs](docs/adr/README.md): vale
  procurar lá primeiro.
- Para um problema de segurança, não abra issue pública: veja [SECURITY.md](SECURITY.md).
- Ao participar, você concorda com o [Código de Conduta](CODE_OF_CONDUCT.md).

## Ambiente

Python 3.12 ou mais novo.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python manage.py migrate
python manage.py createsuperuser
AT_DEBUG=1 uvicorn config.asgi:application --reload
```

O app abre em http://localhost:8000, com SQLite. As variáveis de configuração estão em
[docs/configuracao.md](docs/configuracao.md). Para ver a arquitetura antes de mexer:
[docs/arquitetura.md](docs/arquitetura.md).

## Antes do pull request

```bash
ruff check .                                   # lint e regras de segurança
python manage.py makemigrations --check        # migrações em dia
pytest -q                                      # testes
```

O CI roda o mesmo, mais `bandit`, `pip-audit` e `gitleaks`.

- **Testes:** todo recurso ou correção vem com teste. A regra principal é a privacidade: o que
  é privado de uma pessoa não aparece para outra. `tests/test_privacidade.py` e
  `tests/test_varredura_autorizacao.py` guardam essa regra; uma rota nova entra na varredura.
- **Camadas:** as páginas (`views.py`) só traduzem HTTP; regras e autorização ficam nos
  serviços (`servicos.py`, `estudo.py`, `colecoes.py` etc.).
- **Decisões:** uma escolha que outra pessoa precisaria entender depois vira um ADR. Copie
  [`docs/adr/modelo.md`](docs/adr/modelo.md) com o próximo número e acrescente a linha no
  [índice](docs/adr/README.md).
- **Mudanças visíveis:** registre no [CHANGELOG](CHANGELOG.md), na seção da próxima versão.
- **Dependências:** mexa em `pyproject.toml` e gere de novo o `requirements.txt` com o
  comando no topo dele (`pip-compile ... --generate-hashes`).
- **Telas:** siga [docs/ux/criterios-e-principios.md](docs/ux/criterios-e-principios.md) e
  [docs/ux/linguagem-visual.md](docs/ux/linguagem-visual.md). Um print de antes e depois no
  pull request ajuda a revisão.

## Licença das contribuições

O Cotidia é distribuído sob a [GNU AGPL-3.0 ou posterior](LICENSE). Ao enviar uma
contribuição, você concorda que ela seja distribuída sob a mesma licença.
