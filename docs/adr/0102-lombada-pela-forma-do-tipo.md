# 0102. Lombada pela forma do tipo: livro, folha, estojo e espiral

- **Status:** Aceita
- **Data:** 2026-12-10
- **Relacionadas:** 0082 (Biblioteca), 0085 (Coleções), 0100 (cor da lombada), 0101 (volume)

## Contexto

Com a ADR 0101, toda lombada virou um livro encadernado, com vincos e nervuras. A Biblioteca
guarda também artigos, vídeos, palestras, podcasts, cursos, práticas e repositórios, e o tipo
só aparecia escrito ao lado. Uma forma diferente para cada um dos 13 tipos seria demais para
decorar.

## Decisão

As lombadas se dividem em quatro formas, todas feitas com CSS sobre a cor da capa (filtro
`forma_lombada`, que devolve uma classe):

| Forma | Tipos | Como é |
|---|---|---|
| Encadernado | livro, tese | luz cilíndrica, vincos e nervuras (ADR 0101), sem classe |
| Folha (`forma-folha`) | artigo, capítulo, documentação | plana, mais estreita, grampo no alto e canto dobrado (`clip-path`) |
| Estojo (`forma-estojo`) | vídeo, palestra, podcast, curso | cantos arredondados e faixa clara de etiqueta |
| Espiral (`forma-espiral`) | prática, repositório | furos na borda esquerda, como um caderno de exercícios |
| Simples (`forma-simples`) | outro | só a luz cilíndrica |

Nas lombadas finas das Coleções, a diferença é a mesma em versão reduzida: a folha fica mais
estreita, o estojo mostra a etiqueta e o caderno, os furos. A Estante não muda.

O canto dobrado da folha é um recorte, e não um triângulo pintado na cor do fundo. Por isso ele
funciona também na linha selecionada (fundo azul-claro) e no tema escuro.

## Consequências

- Positivas: o tipo se reconhece de relance, sem texto, inclusive nas Coleções. Não há custo
  de rede nem imagem.
- Negativas: mais uma convenção visual para aprender, e um tipo novo precisa entrar em
  `_FORMAS`, senão vira encadernado.
