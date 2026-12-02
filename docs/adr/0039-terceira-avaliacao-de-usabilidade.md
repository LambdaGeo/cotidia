# 0039: Ajustes da terceira avaliação de usabilidade

- Status: aceito
- Data: 2026-12-02

## Contexto

Depois de hábitos, foco, anotações e exportação, cada recurso tinha ganhado espaço próprio. A página de uma prática passou de 2.000 px, Itens mostrava um único item na primeira tela, e havia cinco formas de "constância" com nomes parecidos.

## Decisão

1. **Página do item em abas: Estudo · Notas · Cartões.** Abre em Estudo; erros no formulário abrem Notas; `#notas` e `#cartoes` funcionam como link. Coleções, arquivar e remover ficam em Notas. Sem JavaScript, as três seções aparecem em sequência.
2. **Um modo de salvar só.** Com JavaScript, o botão Salvar some, porque o item salva sozinho e mostra "Salvo ✓". Sem JavaScript, o botão volta. O controle é feito pelas classes `.js`/`.sem-js` no `<html>`, com `.so-com-js` e `.so-sem-js`.
3. **Nomes da constância:**
   - **Meta da semana** é a geral, em Progresso.
   - **Hábito** é a de cada item: meta do hábito, bolinhas com as letras dos dias e força.
   - O cartão "dias seguidos (recorde)" saiu de "em números".
4. **Itens:**
   - "+ Novo" virou um **botão flutuante** (também em Coleções), e o bloco só aparece quando aberto.
   - **Continuar** virou uma faixa horizontal de cartõezinhos.
   - A faixa de **tipos** ganhou cara de abas (sublinhado), e a de **status** continua em botões.
5. **Coleção:**
   - A barra de concluídos só aparece com pelo menos 3 itens de conteúdo.
   - As opções de cada item viraram um **⋯ no canto do card**.
6. **Barra do cronômetro fixa no topo**, que fica compacta ao rolar: só o tempo e o Parar.
7. **Menores:**
   - "⏱ Começar" em vez de "Começar agora";
   - rótulo acessível no botão de foco.

## Consequências

- A primeira tela do item mostra só o que serve para estudar agora.
- Os testes que procuravam títulos na lista passaram a ignorar o bloco Continuar.
