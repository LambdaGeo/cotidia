# 0010. Coleções com dois tipos, seções e dados por entrada

- **Status:** Aceita (situações revistas em 0011)
- **Data:** 2026-11-27
- **Relacionadas:** 0011

## Contexto

Além da lista de itens, a pessoa precisa organizar estudos em conjuntos: um plano para aprender um assunto e as referências de um trabalho. Um mesmo artigo pode servir a vários conjuntos, com papéis diferentes em cada um.

## Decisão

Criar **Coleções** de dois tipos: **Trilha** (itens em ordem, com progresso pelos concluídos) e **Projeto** (recursos de um trabalho, com situação e exportação BibTeX). A ligação coleção–registro (**Entrada**) guarda o que só vale naquele contexto: ordem, nota de uso, situação e **seção**. Seções agrupam itens dentro da coleção (módulos de uma trilha, partes de um artigo). Um registro aparece **uma vez** por coleção e pode estar em várias coleções. Só registros do próprio dono entram nas coleções dele. Coleções não se aninham.

## Consequências

- Trocar o tipo de uma coleção não perde dados; só muda o que é exibido.
- O BibTeX sai agrupado por seção, com comentários `% --- Seção ---`.
- Excluir uma seção move os itens para "sem seção"; excluir uma coleção não tira os itens da lista.

## Alternativas consideradas

- **Coleções aninhadas:** criariam ciclos e ambiguidade no progresso e na visibilidade; seções resolvem o caso de uso real.
- **Um terceiro tipo para software:** ver 0011.

> **Substituída em parte pela [ADR 0059](0059-colecao-sem-tipo.md):** a coleção não tem mais tipo nem situação.
