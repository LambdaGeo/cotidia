# 0004. Autorização centralizada na camada de serviços

- **Status:** Aceita
- **Data:** 2026-11-27
- **Relacionadas:** 0005

## Contexto

O sistema tem mais de uma interface (páginas web, MCP, admin) sobre os mesmos dados, e a regra central do produto é de privacidade: o que é privado nunca aparece para outra pessoa. Se cada interface checar permissões por conta própria, basta uma esquecer a checagem para vazar dados.

## Decisão

Toda regra de negócio **e toda checagem de autorização** fica em módulos de serviço (`servicos.py`, `colecoes.py`, `estudo.py`). Views e ferramentas MCP só traduzem a requisição para uma chamada de serviço e o resultado para a resposta. Funções como `meu_registro(usuario, id)` só devolvem objetos do próprio usuário.

## Consequências

- Uma interface nova (uma API, um comando) herda as regras sem reescrevê-las.
- Os testes de privacidade testam o serviço e, de ponta a ponta, as páginas e o MCP.
- Exceção consciente: o **admin do Django** acessa o banco direto e o superusuário vê tudo da instância.

## Alternativas consideradas

- **Permissões por view (decorators, mixins):** duplicaria as regras entre web e MCP.
- **Permissões por objeto no admin/guardian:** complexidade desnecessária para regras simples de dono e visibilidade.
