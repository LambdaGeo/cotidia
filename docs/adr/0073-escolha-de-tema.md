# 0073 — Escolha de tema: automático, claro ou escuro

- Status: Aceita
- Data: 2026-12-06

## Contexto

O app seguia só o tema do sistema (`prefers-color-scheme`). Para usar o modo escuro no
celular e o claro no computador, ou o contrário, era preciso mudar o tema do aparelho.

## Decisão

- No menu da conta, **Tema: Auto · Claro · Escuro**. Auto segue o sistema, como antes.
- A escolha fica no aparelho (`localStorage["at-tema"]`), não na conta: cada aparelho pode
  ter a sua. Um script no `<html>` aplica `data-tema` antes da página aparecer, sem piscar.
- O CSS escuro vale com o sistema escuro e sem `data-tema="claro"`, ou com
  `data-tema="escuro"`. Os seletores levam o prefixo dentro de `:where()`, para não mudar a
  especificidade das regras (botões secundários continuam com a cor própria).
- A cor da barra do navegador (`theme-color`) acompanha a escolha.

## Consequências

- Sem JavaScript, continua seguindo o sistema.
- Duas cópias das regras escuras no CSS (sistema e escolha), geradas a partir da mesma lista.
