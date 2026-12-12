# 0115. Rótulos neutros nos cartões: Frente, Resposta e Contexto

- **Status:** Aceita
- **Data:** 2026-12-12
- **Relacionadas:** 0027 (cartões), 0052 (lado misturado), 0074 (MCP fora), 0079 (Markdown)

## Contexto

Os cartões nasceram de expressões de inglês (ADR 0027), e a tela ficou com a cara disso: os
campos se chamavam "Significado" e "Exemplo", os exemplos dos campos eram *break the ice*, e a
revisão mostrava "significado" e "expressão". O recurso sempre foi geral, mas para um conceito de
uma disciplina, uma pergunta de prova ou um trecho de livro esses nomes não servem.

## Decisão

- Na tela, os três campos passam a ser **Frente**, **Resposta** e **Contexto** (opcional).
  Contexto aceita um exemplo, uma frase de uso, uma explicação ou a fonte.
- Os exemplos dos campos saem do inglês (ex.: "o que é fotossíntese?").
- Na revisão, "primeiro: a frente · a resposta · misturado", com os rótulos "frente" e
  "resposta". A escolha antiga "significado" salva no navegador vira "resposta".
- Os mesmos rótulos para todos os cartões: nenhuma escolha a mais ao criar um cartão.
- **Banco intocado.** As colunas continuam `frente`, `verso` e `exemplo`; a migração 0054 só
  muda `verbose_name` e `help_text`. Backup JSON e exportação para o Anki não mudam.
- A frase vazia da página Cartões deixa de sugerir pedir à IA (o MCP saiu na ADR 0074).

## Consequências

- Cartões já existentes ficam exatamente como estão; só o nome dos campos muda.
- Para inglês, "Resposta" e "Contexto" são um pouco menos diretos que "Significado" e "Exemplo".

## Alternativas consideradas

- **Tipo por cartão** (idioma, conceito, pergunta, trecho), com rótulos que mudam: uma coluna nova
  e mais uma escolha a cada cartão.
- **Rótulos por pessoa**, escritos no perfil: três campos novos no perfil, e os mesmos rótulos
  para todos os cartões da pessoa, de inglês ou não.
