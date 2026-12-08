# 0081. Revisão de design: cores com função, escala de texto, Início e Progresso

- Status: Aceita
- Data: 2026-12-08

## Contexto e problema

A avaliação da interface com critérios de design (hierarquia, tipografia, cor
com função, ruído visual) apontou que as telas mais usadas, Início e Progresso,
pareciam um kit genérico: tudo em cartões com borda, rótulos em CAIXA ALTA,
emojis (🔥) carregando significado e o azul da marca usado para tudo. A
identidade do Cotidia, a grade de quadrados de estudo da logo e das telas de
acesso (ADR 0080), não aparecia dentro do app.

## Decisão

1. **Cores com função**, como tokens no `base.html`, claro e escuro:
   `--estudo` (ciano, dia estudado), `--cumprida` (verde, meta cumprida),
   `--noite` (azul profundo do painel). O azul da marca fica para ações e links.
2. **Escala de texto**: título de página maior e mais apertado (1,95rem, 760),
   números com algarismos tabulares, rótulos sem caixa alta.
3. **Início**: o título é a data de hoje; abaixo, uma faixa com os 7 dias da
   semana (estudado, meta cumprida, hoje contornado, futuro apagado) e dois
   números (minutos na semana, semanas seguidas), que leva ao Progresso.
   Seções sem cartão, separadas por espaço: Hábitos de hoje (botões redondos
   tocar e feito), Com amigos, Caderno, Continuar.
4. **Progresso**: o cartão 🔥 vira um painel azul-noite com o número da
   ofensiva e a grade de estudo das últimas 16 semanas, a mesma linguagem da
   logo. O tamanho dos quadrados sai da largura do painel (`cqw`), para caber
   em qualquer tela.
5. Ícones `chama`, `tocar` e `certo` substituem emojis no app.

## Adendo: perfil e contraste

- O perfil (o seu e o de amigos) passa a usar a mesma faixa de 7 dias do Início e o mesmo
  painel da ofensiva do Progresso; números em linha, frases no lugar de "A · B", e o
  calendário de 12 meses em tons de ciano (também na aba Ano).
- Aba Amigos sem cartões: "Fazendo juntos" primeiro, depois "Esta semana" com você no topo
  da lista e cada pessoa com a semana em quadradinhos e a ofensiva em número à direita.
- Letra sobre o ciano em tinta escura (5,2:1), porque branco dá 3,0:1, abaixo do AA.
- O que foi feito, por quê e os fundamentos estão em `docs/ux/linguagem-visual.md`.

## Consequências

- Positivas: o app ganha uma cara própria e coerente com a marca; a grade
  conta a história do estudo sem precisar de texto; menos bordas e ruído.
- Negativas: o painel ocupa mais altura no Progresso; container queries
  exigem navegador recente (degradam para quadrados menores).
- Próximas etapas: Biblioteca, item, Caderno, Amigos e desktop.
