# 0052 — Revisão com o lado de cima escolhido ou misturado

- Status: aceito
- Data: 2026-12-04

## Contexto

A revisão tinha só a caixinha "mostrar o significado primeiro", que invertia a rodada
inteira e não era lembrada. Para idioma, lembrar a expressão a partir do significado é o
mais difícil e o mais útil; alternar os dois lados treina os dois caminhos.

## Decisão

- A caixinha vira "primeiro: **a frente** · **o significado** · **misturado**".
- Em "misturado", cada cartão sorteia o lado na primeira vez que aparece na rodada; ao
  repetir os errados, sorteia de novo.
- Cartão sem significado sai sempre pela frente.
- A escolha fica salva no aparelho (`localStorage`, chave `at-lado`).
- **Agenda única**: o cartão tem uma caixa de Leitner só; acertar por qualquer lado adia.
  (O Anki trata cada direção como um cartão, com agenda própria; isso dobraria as revisões.)

## Consequências

- Mudança só na tela de revisão; nada muda no banco.
