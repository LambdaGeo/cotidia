# 0079 — Cartões com várias linhas, Markdown leve e prévia

- Status: Aceita
- Data: 2026-12-08

## Contexto

O dono do app quis montar cartões no estilo "instrução + frase" (por exemplo, "Translate into
natural English using the *The…, the…* pattern:" e a frase em itálico), com variações em
lista no verso. Três limites atrapalhavam: a frente era um campo de uma linha (500
caracteres); verso e exemplo só respeitavam quebras de linha, mostrando `**` e `-` crus; e
não havia prévia: o cartão só aparecia de verdade na revisão.

## Decisão

- **Frente de várias linhas** (caixa de texto, até 1000 caracteres).
- **Markdown leve** na frente, no significado e no exemplo: negrito, itálico, listas,
  parágrafos. O mesmo renderizador e sanitizador das notas (ADR 0020), no servidor.
- **Prévia** abaixo do formulário (criar, editar e na página do item): o cartão como na
  revisão; tocar vira e mostra significado e exemplo. Atualiza enquanto se escreve
  (`POST /cartoes/previa/`, JSON com o HTML dos três campos).
- **Revisão**: o cartão passa de `<button>` a `div role="button"` (parágrafos e listas não
  cabem em botão); Espaço e Enter viram. Frente longa ganha letra menor e alinhada à esquerda.
- **Lista**: fechado, o cartão mostra só o primeiro parágrafo da frente (até duas linhas).
- **Anki**: o HTML sanitizado vai no arquivo (o Anki aceita HTML); um parágrafo único vira
  texto simples.

## Consequências

- Cartões de tradução, perguntas e padrões gramaticais cabem sem gambiarra.
- Títulos e imagens continuam de fora na prática (o cartão é para lembrar, não para ler).
- A chave de duplicata continua sendo a frente normalizada (primeiros 500 caracteres).
