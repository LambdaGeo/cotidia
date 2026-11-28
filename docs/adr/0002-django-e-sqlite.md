# 0002. Django com SQLite como base do sistema

- **Status:** Aceita (substitui a v0.1 em FastAPI)
- **Data:** 2026-11-27

## Contexto

A v0.1 foi feita em FastAPI + SQLModel, só com API REST, MCP e uma página pública de leitura, pensando na disciplina (mesma stack do TaskFlow do livro). Ao usar, ficou claro que o objetivo imediato é **um MVP para uso pessoal diário**, o que exige interface web completa: login, formulários, listas, edição. O SQLModel também não tinha migrações, e o modelo de dados ia mudar com o uso.

## Decisão

Usar **Django 5** com **SQLite**: páginas renderizadas no servidor (templates), autenticação e sessões do Django, admin, ORM com migrações. O banco é um arquivo, sem servidor de banco para instalar.

## Consequências

- Interface, login, admin e migrações prontos; proteções padrão de CSRF, escape de HTML, hash de senha e consultas parametrizadas.
- O TaskFlow do livro (FastAPI, API primeiro) e o Academic Tracker (Django, full-stack) passam a mostrar duas escolas diferentes, o que é útil para ensino.
- SQLite atende bem a uso pessoal e a grupos pequenos. Com muitas escritas simultâneas, a troca para PostgreSQL é uma mudança de configuração (`DATABASES`), porque todo o acesso passa pelo ORM.
- O MCP, que não é nativo do Django, precisa ser montado via ASGI (ver 0008).

## Alternativas consideradas

- **Continuar em FastAPI** e escrever a interface web à mão: mais código e mais pontos de segurança a cuidar sem ganho para o caso de uso.
- **FastAPI + frontend separado (React etc.):** duas bases de código e build de frontend para um MVP pessoal.
