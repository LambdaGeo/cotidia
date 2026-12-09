# 0092. Escala da comparação de minutos: altura mínima e teto com quebra

- Status: Aceita
- Data: 2026-12-09

## Contexto e problema

O gráfico "você × amigo" (ADRs 0077 e 0091) usava escala linear até o maior valor da semana.
Um dia muito acima dos outros (140 min contra 3, 6 e 10) achatava todas as outras barras, e os
dias pequenos viravam um risco quase invisível.

## Opções consideradas

1. **Escala de raiz ou log.** Mostra as barras pequenas, mas em barra o leitor compara
   comprimentos a partir do zero: 10 contra 140 pareceria 1 para 4. Descartada.
2. **Só números ou quadradinhos com tons por faixa** (como o calendário de constância).
   Resolve a escala, mas perde a comparação de altura lado a lado. Descartada.
3. **Altura mínima e teto com quebra (escolhida).**

## Decisão

- Barras continuam lineares a partir do zero.
- Todo dia com estudo tem pelo menos 3px; dia sem estudo não tem barra.
- Se o maior valor da semana (dos dois) passa de 3× o segundo maior, a escala passa a ser
  1,5× o segundo maior. A barra maior vai até o topo, com uma quebra diagonal na cor do fundo,
  e o número real continua escrito em cima. Só uma barra pode ser cortada.
- O cálculo fica em `Comparacao.escala` e `Comparacao.barras` (`tracker/estudo.py`).
- Legenda: os nomes voltam à cor de texto (a bolinha identifica a série), continuam links
  e ficam alinhados com os totais.

## Consequências

- Semanas normais ficam iguais; só a semana com um dia fora da curva muda.
- O corte é visível e o valor está escrito, então a figura não engana.
