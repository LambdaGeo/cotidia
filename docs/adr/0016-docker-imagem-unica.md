# 0016. Docker: imagem única, SQLite em volume e recusa de chave fraca

- **Status:** Aceita
- **Data:** 2026-11-28

## Contexto

Testar em outra máquina exigia instalar Python e dependências. Mesmo sendo só Python e SQLite, a pessoa queria rodar com Docker.

## Decisão

Uma imagem `python:3.12-slim` com a aplicação (Django + MCP via Uvicorn), usuário sem root, arquivos estáticos gerados no build e servidos pelo WhiteNoise, migrações executadas a cada subida e *healthcheck*. O banco fica num **volume** (`/data`). Configuração por `.env` (exemplo em `.env.exemplo`). Em produção (`AT_DEBUG=0`), o app **se recusa a subir** com a chave de exemplo ou com chave de menos de 32 caracteres. O CI tem um job que sobe o `docker compose` e testa as páginas.

## Consequências

- `git clone`, gerar a chave, `docker compose up -d --build` e pronto.
- Esquecer a chave deixa o container reiniciando; o README explica o sintoma e o comando que gera a chave.
- Um segredo de build opcional (`ca`) permite construir atrás de proxies que interceptam HTTPS, sem afetar quem não precisa.

## Alternativas consideradas

- **Gerar a chave automaticamente no primeiro boot:** mais confortável para teste local, mas mascara a configuração em produção. Pode ser revisto.
- **Compose com PostgreSQL:** desnecessário enquanto o SQLite atende.
