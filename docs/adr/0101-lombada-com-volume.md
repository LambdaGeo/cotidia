# 0101. Lombada com volume: luz cilíndrica, vincos e nervuras em CSS

- **Status:** Aceita
- **Data:** 2026-12-10
- **Relacionadas:** 0082 (Biblioteca), 0085 (Coleções), 0100 (lombada pela cor da capa)

## Contexto

Depois da ADR 0100, a lombada é sempre uma cor. Um retângulo de cor lisa parece mais uma
etiqueta do que um livro. Sergio mandou uma referência em quatro passos: retângulo, gradiente
cilíndrico, vincos e nervuras, e por fim textura, dourado e título vertical.

Um protótipo no tamanho real do celular (390 px) mostrou que:

- o gradiente cabe em todas as lombadas, até nas de 0,7 rem das Coleções;
- vincos e nervuras se leem na Lista (2,4 × 3,6 rem), mas viram um risco nas Coleções;
- o título vertical fica cortado ("The Mythi…") e repete o título que já está ao lado;
  textura de couro e ornamentos dourados precisariam de imagem e fugiriam do visual sóbrio
  da ADR 0082.

## Decisão

1. **Luz cilíndrica em todas as lombadas** (`--volume`): bordas escuras e um brilho fora do
   centro, por cima da cor da capa. Vale na Lista, no catálogo do autor e nas Coleções.
2. **Vincos e nervuras só onde há espaço**, na lombada da Lista e do catálogo do autor: dois
   vincos verticais perto das bordas e duas nervuras horizontais, cada uma com uma linha de
   sombra e outra de luz.
3. **Sem título, textura nem dourado.**
4. Tudo em gradientes CSS sobre a cor: nenhuma imagem, nenhum pedido a mais, e a cor continua
   vindo de `cor_lombada` (ADR 0100).

## Consequências

- Positivas: a lombada parece um livro sem custo de desempenho nem de rede. A cor continua
  reconhecível, porque o gradiente só escurece e clareia por cima dela.
- Negativas: o gradiente escurece as bordas, então o contraste da lombada com o fundo fica um
  pouco diferente do calculado na ADR 0100 (que mede a cor lisa). No meio da lombada a cor é a
  original.
