# 0104. Frente da capa pela forma do tipo

- **Status:** Aceita
- **Data:** 2026-12-11
- **Relacionadas:** 0048 (Estante), 0085 (Coleções), 0100 (capa oficial), 0102 (forma da lombada)

## Contexto

Com a ADR 0102, a lombada mostra o tipo do item pela forma: encadernado, folha, estojo ou
espiral. A frente da capa gerada, na Estante e nas prateleiras das Coleções, continuava igual
para todos: um livro com dobradiça à esquerda. Um podcast e uma prática pareciam livros, e o
tipo só se lia no texto pequeno do alto da capa.

## Decisão

A frente da capa gerada usa as mesmas quatro formas da lombada, com a mesma classe do filtro
`forma_lombada`. Tudo em CSS, sobre a cor da capa:

| Forma | Tipos | Frente |
|---|---|---|
| Encadernado | livro, tese | como antes: dobradiça à esquerda e filete acima do autor |
| Folha | artigo, capítulo, documentação | cantos retos, sem dobradiça, grampo no alto e canto dobrado (recorte) |
| Estojo | vídeo, palestra, podcast, curso | cantos bem redondos e um aro em volta |
| Espiral | prática, repositório | furos na borda esquerda, na cor do fundo |
| Simples | outro | só a cor, cantos redondos, sem dobradiça |

Nas capas pequenas das Coleções vale a versão reduzida das mesmas formas. A capa oficial
(foto) não muda.

Alternativa descartada: no estojo, o título numa etiqueta clara, como a faixa da lombada.
Sergio achou que pesava demais na grade: a etiqueta branca chamava mais atenção que os livros
ao lado. O estojo ficou só com os cantos e o aro.

## Consequências

- Positivas: o tipo se reconhece de relance também na Estante, coerente com a lombada. Sem
  imagem nem custo de rede. O canto dobrado e os furos usam recorte ou a cor do fundo, então
  funcionam no tema escuro.
- Negativas: o estojo sem etiqueta é a forma mais discreta das quatro. A frente usa a cor do
  título (`cor_capa`), e não `cor_lombada`; só são diferentes quando há capa oficial, e aí a
  frente é a foto.
