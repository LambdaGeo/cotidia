# Academic Tracker

Organize o que você estuda (artigos, livros, cursos, vídeos) e compartilhe com quem estuda com você. É um Goodreads para estudos acadêmicos: estrutura pronta, em vez de uma página em branco, e uma camada social.

Versão 0.1 (MVP). A especificação está no documento "Academic Tracker — Especificação do MVP".

## Três interfaces, uma camada de regras

| Interface | Endereço | Para quem |
|---|---|---|
| API REST | `/api` (documentação em `/docs`) | clientes HTTP, testes, um futuro frontend |
| Servidor MCP | `/mcp/` | assistentes de IA (Claude, ChatGPT, Copilot…) |
| Páginas públicas | `/u/{username}` | qualquer visitante, só leitura |

Todas chamam `servicos.py`, onde ficam as regras de negócio **e a autorização**. Nenhuma interface consegue contornar uma regra que outra respeita.

## Rodar

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
export AT_CHAVE_SECRETA="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
uvicorn academic_tracker.main:app_padrao --factory --reload
```

| Variável | Padrão | Uso |
|---|---|---|
| `AT_CHAVE_SECRETA` | chave de desenvolvimento (com aviso) | assina os JWT |
| `AT_DATABASE_URL` | `sqlite:///academic_tracker.db` | banco |
| `AT_MINUTOS_TOKEN` | `60` | validade do JWT |
| `AT_HOSTS_PERMITIDOS` | `127.0.0.1:*,localhost:*` | hosts aceitos pelo MCP; em produção, o domínio real |

## Primeiros passos

```bash
# cadastro e login
curl -X POST localhost:8000/api/auth/cadastro -H 'Content-Type: application/json' \
  -d '{"username":"sergio","nome":"Sérgio","senha":"uma-senha-boa"}'
TOKEN=$(curl -s -X POST localhost:8000/api/auth/login -H 'Content-Type: application/json' \
  -d '{"username":"sergio","senha":"uma-senha-boa"}' | python -c 'import sys,json; print(json.load(sys.stdin)["access_token"])')

# token pessoal para o MCP (aparece uma única vez)
curl -X POST localhost:8000/api/me/tokens -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"nome":"claude"}'
```

## Conectar um assistente de IA

O servidor MCP usa transporte HTTP e autentica pelo cabeçalho `Authorization: Bearer at_...`. No Claude Code:

```bash
claude mcp add --transport http academic-tracker http://localhost:8000/mcp/ \
  --header "Authorization: Bearer at_SEU_TOKEN"
```

Funciona com qualquer cliente MCP que permita definir cabeçalhos. Conectores que exigem OAuth ficam para uma versão futura.

Ferramentas: `adicionar_item`, `atualizar_registro`, `listar_meus_itens`, `buscar_catalogo`, `ver_perfil`, `atividade_de_quem_sigo`.

## Estrutura

```
src/academic_tracker/
  models.py        tabelas (Item = catálogo; Registro = relação pessoal com o item)
  servicos.py      regras de negócio e autorização
  api.py           rotas REST (só traduzem HTTP <-> serviços)
  servidor_mcp.py  ferramentas MCP (só traduzem MCP <-> serviços)
  web.py           páginas públicas (Jinja2, autoescape)
  seguranca.py     senha (Argon2), JWT, tokens pessoais
  crossref.py      metadados por DOI
  main.py          monta tudo
tests/             pytest; test_privacidade.py guarda a regra principal
```

## Qualidade e segurança

```bash
ruff check src tests     # lint
pytest -q                # testes
bandit -q -r src         # análise estática de segurança
pip-audit                # dependências vulneráveis
```

O mesmo roda no GitHub Actions (`.github/workflows/ci.yml`) a cada push.

## Origem

A ideia vem do TCC "AcademicTracker: Uma rede social com foco em alunos de graduação", de Carlos Eduardo Ferreira Silva e Daniel Tavares de Souza (BICT/UFMA, 2022). Esta versão mantém curadoria, acompanhamento de progresso e perfil público, e deixa de fora mensagens, vagas e feed de posts livres.
