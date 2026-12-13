# 0116. Ajustes rápidos de segurança do roteiro de produção

- **Status:** Aceita; o Dependabot do item 3 foi mudado pela ADR 0118 (um PR agrupado por mês)
- **Data:** 2026-12-12
- **Relacionadas:** 0004 (autorização nos serviços), 0005 (404 para objeto alheio),
  0095 (PostgreSQL e backup), 0098 (limite de login)

## Contexto

A avaliação do Cotidia pelo roteiro "pronto para produção: segurança e LGPD" achou o código
em boa forma (autorização nos serviços, senhas com Argon2, cookies seguros, nenhum segredo no
histórico), mas apontou cinco ajustes pequenos que não dependem de decisão de fora do código:

- o `check --deploy` reclamava de HSTS e do redirecionamento para HTTPS;
- fora do Docker, quem subisse pelo uvicorn sem `AT_DEBUG` ficava com a depuração ligada;
- as dependências só tinham versão mínima, então cada imagem podia sair com versões novas;
- a varredura de autorização feita na avaliação e a busca de segredos rodaram uma vez só;
- as sessões vencidas ficavam no banco para sempre, com quem entrou e quando.

## Decisão

1. **HSTS e redirecionamento por variável.** `AT_HSTS_SEGUNDOS` (padrão `0`) e
   `AT_REDIRECIONAR_HTTPS` (padrão `0`). Ficam desligados porque o acesso hoje é pelo
   Tailscale; ligam quando houver endereço público. O redirecionamento exige `AT_HTTPS=1`,
   senão viraria laço atrás do proxy. A checagem de saúde do Docker manda
   `X-Forwarded-Proto: https`, para passar também com o redirecionamento ligado.
2. **Depuração desligada por padrão no servidor.** O `config/asgi.py` põe `AT_DEBUG=0` quando
   a variável não existe, e a imagem Docker também. O `runserver` e os testes seguem com a
   depuração ligada.
3. **Versões fixadas.** `requirements.txt` com versão exata e hash, gerado do `pyproject.toml`
   pelo pip-compile; a imagem instala dele com `--require-hashes` e o projeto entra com
   `--no-deps`. O Dependabot abre PR semanal para pip, actions e a imagem base. O CI roda o
   `pip-audit` também sobre o arquivo fixado.
4. **Varredura permanente.** `tests/test_varredura_autorizacao.py` entra como outra pessoa em
   toda rota com parâmetro, faz GET e POST com os ids de objetos privados e confere que nada
   aparece nem muda. Rota nova com parâmetro desconhecido faz o teste falhar até ganhar id.
   O CI ganha a etapa `segredos`, com o gitleaks sobre o histórico inteiro; as senhas falsas
   dos testes ficam em `.gitleaksignore`.
5. **Sessões vencidas.** O laço do backup diário roda `clearsessions` uma vez por dia, mesmo
   quando o backup falha.

## Consequências

O `check --deploy` fica limpo quando as duas variáveis são ligadas. Quem roda pelo uvicorn em
desenvolvimento precisa de `AT_DEBUG=1` (o README mostra o comando). Mudar dependência no
`pyproject.toml` pede gerar o `requirements.txt` de novo. Os PRs do Dependabot precisam de
revisão, como qualquer outro.

## Alternativas consideradas

- **HSTS ligado por padrão:** atrás do Tailscale não ajuda e, num endereço errado, prende o
  navegador por meses.
- **Mudar o padrão de `AT_DEBUG` no settings:** quebraria o `runserver`, os testes e o
  `makemigrations` do CI, que leem o settings sem variável.
- **gitleaks-action:** pede licença para repositórios de organização; o binário conferido
  pelo hash faz o mesmo.
