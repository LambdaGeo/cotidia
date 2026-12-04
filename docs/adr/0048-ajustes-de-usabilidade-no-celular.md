# 0048 — Ajustes de usabilidade no celular

- Status: aceito
- Data: 2026-12-04

## Contexto

Uma análise das telas num celular (`docs/ux/analise-2026-12.md`) mostrou: hábitos do
Início quebrando a linha, a Biblioteca com quatro faixas antes do primeiro item, a Estante
com só 4 capas por tela e todas parecidas, o botão + cobrindo conteúdo e o Progresso com
quase três telas.

## Decisão

- **Início**: cada hábito numa linha; contagem sob o título ("2 de 7 na semana"); botões
  quadrados ▶ e ✓ (o ✓ abre os minutos, como antes).
- **Biblioteca, no celular**: as faixas de tipo e de status somem e viram um botão
  "Tudo ▾" (ou "Livros · Estudando ▾") com as fichas num painel. No computador, as faixas
  ficam. "Selecionar vários" vai para o menu da visão (segurar a capa continua valendo).
- **Estante, no celular**: 3 colunas, capa com letra menor; a pílula de status some quando
  o filtro de status está ativo. As capas geradas ganham matizes quentes e roxos além dos
  azuis e verdes.
- **Botão +**: espaço reservado no fim da página onde ele aparece.
- **Progresso**: abas **Semana** (gráfico e metas) · **Ano** (Constância, ano em números,
  onde foi o tempo) · **Sessões**. `?ano=` sozinho abre a aba Ano.
- O termo para as semanas seguidas cumprindo a meta é **ofensiva**, no Início e no Progresso.

## Consequências

- A Biblioteca começa a mostrar itens logo abaixo da linha de filtros; a Estante cabe ~9
  capas por tela.
- As cores das capas geradas mudaram (o mesmo título continua com a mesma cor).
- Os pendentes ficam listados na análise.
