# 0054 — Rótulos de status neutros

- Status: aceito
- Data: 2026-12-04

## Contexto

"Quero estudar" e "Estudando" amarram o item ao estudo. Cogitamos usar o Cotidia também
para produção (escrever artigo, desenvolver software, preparar aula) e, um dia, ter o app
em inglês.

## Decisão

- Rótulos: **Quero fazer · Em andamento · Em espera · Concluído**. "Em espera" e não
  "Pausado", para não confundir com pausar o cronômetro.
- Em inglês, se um dia houver: **To do · In progress · On hold · Done**.
- Os **códigos** no banco não mudam (`quero_estudar`, `estudando`, `pausado`,
  `concluido`): nada migra, a API, o MCP e as exportações continuam com os mesmos valores.
  O MCP passa a dizer qual rótulo cada código tem.
- O resto do vocabulário ("Estudo" na aba do item, "2h de estudo", "dias com estudo")
  fica: ampliar o escopo para produção é decisão para depois do teste de uso.

## Consequências

- As migrações `rotulos_de_status` e `rotulo_em_espera` só mudam os `choices` (sem
  alterar dados).
