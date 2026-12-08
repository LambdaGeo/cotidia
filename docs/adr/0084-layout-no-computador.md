# 0084. Layout no computador: Início em duas colunas e painel da ofensiva na horizontal

- Status: Aceita
- Data: 2026-12-08

## Contexto e problema

As telas foram desenhadas primeiro para o celular. No computador (1280 px), a coluna de
52rem ficava com o Início numa tira estreita à esquerda. No Progresso e no perfil, a grade de
16 semanas crescia até quadrados de quase 3rem, pesados e sem informação a mais. O calendário
de 6 meses do item ficava encostado à direita.

## Decisão

1. **Início em duas colunas** a partir de 56rem: o seu dia à esquerda (semana, hábitos de hoje,
   continuar) e o que envolve outros à direita (com amigos, caderno). As colunas são
   `display: contents` no celular, e a ordem de leitura de sempre é mantida com `order`.
2. **Painel da ofensiva na horizontal** a partir de 52rem: o número e a legenda à esquerda, a
   grade à direita com quadrados de tamanho fixo (1,45rem). Vale para o Progresso e o perfil.
3. **Calendários alinhados à esquerda** no computador. A rolagem da direita para a esquerda
   continua só no celular, onde o calendário não cabe.
4. A largura da página continua 52rem, alinhada ao cabeçalho. Tabela e Kanban seguem com 76rem.

## Consequências

- Positivas: o computador mostra mais de uma vez sem rolar; a grade volta a ter o peso certo.
- Negativas: a regra de ordem do celular depende de `:has()`, já suportado nos navegadores atuais.
- Ficam para depois: duas colunas no Progresso (metas ao lado do gráfico) e na página do item.
