# 0045 — Seleção de vários itens na Biblioteca

- Status: aceito
- Data: 2026-12-04

## Contexto

Arrumar a Biblioteca (arquivar o que ficou para trás, mudar o status de uma leva,
juntar itens numa coleção, apagar testes) exigia abrir item por item, cada um com o
menu ⋯. Com dezenas de itens, isso cansa.

## Decisão

- Na **Estante** e nos **Cards**, segurar uma capa ou um cartão (~0,5 s) entra no
  modo de seleção. O botão "☑ Selecionar vários" faz o mesmo, para quem não sabe do
  gesto ou está no computador.
- No modo, cada toque marca ou desmarca (não abre o item). O botão voltar do celular
  e o ✕ saem do modo (via `history.pushState`/`popstate`).
- Uma barra fixa embaixo mostra "N selecionados" e as ações: **Arquivar**,
  **Status…**, **Coleção…** e **Remover…**.
- Tudo vai por um único POST (`meus/lote/`, `acao_em_lote`), com no máximo 200 ids.
  Só os registros da própria pessoa são afetados; ids alheios são ignorados.
- **Remover** não apaga direto: leva a uma página de confirmação (`meus/lote/remover/`)
  com o total de sessões e de horas que serão perdidas e sugere **Arquivar** antes,
  porque arquivar não perde nada.
- Tabela e Kanban ficam de fora por ora: a tabela já é densa e o Kanban usa o toque
  para mover.
- Sem JavaScript, nada aparece; cada item continua tendo seu menu ⋯.

## Consequências

- Arrumar em lote fica rápido sem poluir a tela: a barra só aparece no modo.
- O gesto de segurar sobrepõe o menu do navegador nas capas (`-webkit-touch-callout:none`);
  abrir o link em nova aba pela pressão longa deixa de funcionar ali.

## Adendo (2026-12-06): visibilidade em lote

Com o social ligado, a barra de seleção ganha **Visibilidade… (Público / Privado)**. Motivo:
uma coleção pública só mostra aos outros os itens também públicos, e mudar item por item (em
"Mais detalhes" na página do item) era trabalhoso. Só aparece com `recursos.social`.
