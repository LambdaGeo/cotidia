# 0008. Servidor MCP via HTTP, autenticado por token pessoal

- **Status:** Substituída por [0074](0074-ia-desligada-por-padrao.md) (MCP fora do código; último estado no ramo `mcp-arquivado`)
- **Data:** 2026-11-27
- **Relacionadas:** 0004

## Contexto

Uma das propostas do produto é registrar e consultar estudos conversando com um assistente de IA ("terminei o artigo do Tomlin, dá 5 estrelas"). O padrão aberto para isso é o Model Context Protocol (MCP).

## Decisão

Montar o servidor MCP (SDK oficial em Python) no **mesmo processo ASGI** do Django, em `/mcp/`, com transporte HTTP *stateless*. Cada chamada se autentica com um **token pessoal** no cabeçalho `Authorization: Bearer at_...`. O token é gerado na página Conectar IA, mostrado **uma única vez**, guardado só como **hash SHA-256** e pode ser revogado. As ferramentas chamam os serviços (0004) e agem como o dono do token. Os hosts aceitos pelo MCP são os mesmos do Django (proteção contra DNS rebinding).

## Consequências

- Funciona com qualquer cliente MCP que aceite cabeçalhos (Claude Code, por exemplo). Conectores que exigem OAuth ficam para uma versão futura.
- As ferramentas rodam em threads do SDK, onde o ORM síncrono do Django funciona normalmente.
- `manage.py runserver` serve só as páginas; o MCP exige `uvicorn config.asgi:application`.

## Alternativas consideradas

- **OAuth desde já:** padrão dos conectores remotos, mas complexo para um MVP pessoal.
- **Servidor MCP local via stdio:** exigiria instalar o projeto na máquina de cada usuário.
