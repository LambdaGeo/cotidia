# 0082. Biblioteca: capas na paleta da marca e lista no lugar de cartões

- Status: Aceita
- Data: 2026-12-08

## Contexto e problema

Na revisão de design (ADR 0081), a Biblioteca era a tela mais destoante. As capas geradas
(ADR 0048) usavam 12 matizes saturados com degradê (magenta, roxo, carmim), um emoji por tipo
e autor em caixa alta. Abaixo de cada capa vinham barra e pílula de status juntas. A visão
"Cards" repetia o kit de cartões com "·" nos metadados e pílulas.

## Decisão

1. **Capas em dez tons fechados e sóbrios** derivados da paleta LambdaGeo (azul-noite,
   petróleo, ciano, verdes), mais alguns quentes (ocre, tijolo, ameixa) para variar a
   estante. Cor sólida, sem degradê, e todos os tons com pelo menos 5,9:1 de contraste para
   texto branco. A cor continua fixa por título (`cor_capa`).
2. **Na capa**, o tipo vem escrito ("Livro", "Prática") em vez de emoji, e o autor em caixa
   normal.
3. **Abaixo da capa, uma informação só**: a barra com o percentual quando há progresso, ou o
   status em texto (concluído em verde).
4. **A visão "Cards" vira "Lista"**: linhas com uma lombada na cor da capa (ou a foto),
   título, uma frase de metadados ("Livro de Max Kanat-Alexander, 2020"), o status em texto
   colorido e o tempo de estudo, além de "Público" com o ícone do globo. Fica sem cartões e sem "·".
5. A barra de progresso deixa o degradê da marca e passa a usar `--estudo`.
6. Os nomes das visões perdem os símbolos (▤ ☷ ▥).

## Consequências

- Positivas: a estante fica coerente com o resto do app e menos ruidosa. A lombada liga a
  lista à estante, porque o mesmo livro tem a mesma cor nas duas.
- Negativas: com dez cores, títulos diferentes repetem cor com mais frequência que antes.
- A mudança vale também para quem já tem itens: a cor sai do título, sem migração.
