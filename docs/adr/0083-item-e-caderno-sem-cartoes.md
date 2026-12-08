# 0083. Página do item e Caderno na nova linguagem visual

- Status: Aceita
- Data: 2026-12-08

## Contexto e problema

Depois do Início, Progresso, perfil, Amigos e Biblioteca (ADR 0081 e 0082), a página do item
e o Caderno ainda usavam o visual antigo:

- a aba Estudo inteira dentro de um cartão;
- a semana do hábito em bolinhas tão pequenas que as letras se sobrepunham;
- o cabeçalho com "Livro · autor · privado · quem mais estuda";
- no Caderno, cada sessão num cartão com borda.

Restavam ainda dezenas de textos "A · B" espalhados pelo app.

## Decisão

1. **Aba Estudo sem cartão.** O progresso vira o destaque: percentual grande ("32%"), com a
   quantidade ao lado e a barra abaixo. A previsão vem escrita como frase ("Faltam 176
   páginas, cerca de 3h de estudo.").
2. **Uma linha de números**, no mesmo padrão do perfil:
   - tempo de estudo;
   - dias com estudo em 6 meses;
   - força do hábito, quando houver.
3. **A semana do hábito em quadradinhos**, iguais aos da aba Amigos, com "0 de 7 nesta semana".
4. **Cabeçalho** com uma frase ("Livro de Max Kanat-Alexander, 2020") e, abaixo, dois links
   com ícone: Privado/Público e Quem mais estuda.
5. **Detalhes, Anotações, Coleções e Cartões viram seções** com título e uma linha fina acima,
   sem cartão.
6. **No Caderno**, as sessões ficam na linha do tempo sem cartões:
   - o ponto ciano e uma linha fina separam cada sessão;
   - o tempo da sessão aparece abaixo do título;
   - o lápis vira o ícone `editar`;
   - "Revisar" vira uma linha simples, com o número em destaque.
7. **Os "·" das telas principais viram frases ou vírgulas**: Progresso, página pública do item,
   Cartões, cronômetro, desafio e diário. A aba Ano usa a linha de números, e as barras de
   "Onde foi o seu tempo" usam `--estudo`.

## Consequências

- Positivas: o app inteiro fala a mesma língua visual. O destaque de cada tela é um número,
  e a leitura vira frase, não código.
- Negativas: a página do item ficou um pouco mais longa, porque o espaço substitui as bordas.
- Restam "·" em telas pouco usadas (importar, configurações do desktop, remoções), a tratar
  quando forem mexidas.
