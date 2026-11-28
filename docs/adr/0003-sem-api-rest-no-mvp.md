# 0003. Sem API REST no MVP; o MCP é a interface programática

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto

A v0.1 tinha 18 rotas REST. Com a migração para Django (0002) e o foco em uso pessoal, ninguém consumiria a API: a pessoa usa as páginas web ou o assistente de IA.

## Decisão

Não manter API REST no MVP. O acesso programático é feito pelo **servidor MCP**, que chama diretamente as mesmas funções de serviço das páginas.

## Consequências

- Menos superfície de ataque e menos código para manter.
- Um frontend separado ou um app móvel no futuro exigirá uma API (django-ninja é o caminho previsto). As regras já estão nos serviços (0004), então a API seria uma camada fina.

## Alternativas consideradas

- **Manter a API com django-ninja desde já:** custo sem uso real no momento.
