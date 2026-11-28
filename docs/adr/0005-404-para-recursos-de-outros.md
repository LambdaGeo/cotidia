# 0005. Responder 404, e não 403, a recursos privados de outra pessoa

- **Status:** Aceita
- **Data:** 2026-11-27
- **Relacionadas:** 0004

## Contexto

Quando alguém pede um registro, coleção, entrada ou sessão que existe mas é de outra pessoa, há duas respostas possíveis. **403 Proibido** confirma que o recurso existe, o que permite descobrir, por exemplo, quantos registros alguém tem tentando ids em sequência.

## Decisão

Recursos privados de outra pessoa respondem **404 Não encontrado**, exatamente como um id inexistente. A exceção são ações sobre recursos públicos que a pessoa não pode alterar (corrigir um item do catálogo cadastrado por outra pessoa), que respondem **403**, porque o recurso é visível de qualquer forma.

## Consequências

- Não há como distinguir "não existe" de "não é seu".
- Mensagens de erro ficam menos explicativas para o próprio dono em casos de engano (ex.: link de outra conta), o que é aceitável.

## Alternativas consideradas

- **403 em tudo:** mais explícito, mas vaza existência.
