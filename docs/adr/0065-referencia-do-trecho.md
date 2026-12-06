# 0065 — Referência do trecho: só página ou capítulo, numa linha própria

- Status: Aceita
- Data: 2026-12-06
- Ajusta: [0030](0030-continuar-social-opcional-e-salvamento-automatico.md)

## Contexto

O atalho ❝ Trecho escrevia `> ` e, logo depois do cursor, a referência de onde a pessoa
estava (`(p. 42)`, `(35%)`, `(seç. 159)`). Dois problemas apareceram no uso:

- no Android, ao colar, o teclado às vezes move o cursor para o fim da linha, e a referência
  fica no começo do trecho: `(0%)In order to become…`;
- a referência é o "parei em" de quando a sessão começou, não o lugar da frase. Em página ou
  capítulo ainda ajuda a voltar ao livro e a citar; em porcentagem (que muda com a fonte e a
  edição), seções de um curso ou minutos, não diz nada. E "0%" é ruído.

## Decisão

1. O atalho só preenche **página** (`p. N`) ou **capítulo** (`cap. N`), e só com N > 0.
   Nas demais unidades, escreve apenas `> `.
2. A referência vai **numa linha própria da citação**, com o cursor na linha de cima:

   ```
   > texto do trecho
   > — p. 42
   ```

   Linhas seguidas de `>` formam um trecho só (diário, ADR 0061), e o Markdown mostra a
   referência embaixo do texto.

## Consequências

- Onde quer que o cursor pare ao colar, o texto não fica partido nem com a página na frente.
- Em % e em práticas, quem quiser escreve a referência à mão.
- Trechos antigos com `(p. 42)` no fim continuam iguais.
