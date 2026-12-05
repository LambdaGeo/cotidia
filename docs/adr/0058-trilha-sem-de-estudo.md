# 0058 — "Trilha", sem "de estudo"

- Status: aceito
- Data: 2026-12-05

## Contexto

Como nos status (ADR 0054), "Trilha de estudo" amarrava a coleção ao estudo. Pensamos em
três caminhos para os tipos de coleção: um terceiro tipo "Área" para agrupamentos sem
ordem (como "Inglês"); tópicos mais fortes no lugar de coleções simples; ou coleção sem
tipo, com chaves ("tem ordem?", "é para um trabalho?").

## Decisão

- O tipo passa a se chamar só **Trilha** (em inglês, *Path*). **Projeto** fica.
- Nada além disso por ora: na coleção "Inglês", criada como trilha, a numeração e o
  progresso não atrapalharam no uso. Se um dia atrapalharem, o caminho preferido é o das
  chaves, com "Trilha", "Projeto" e "Lista simples" como atalhos na criação.
- Códigos no banco não mudam (`trilha`, `projeto`).

> **Substituída em parte pela [ADR 0059](0059-colecao-sem-tipo.md):** a coleção não tem mais tipo nem situação.
