# 0033: Ajustes da segunda avaliação de usabilidade

- Status: aceito
- Data: 2026-12-01

## Contexto

Uma segunda avaliação, no celular, com o modo social desligado, apontou problemas de acabamento: uma ação com aparências diferentes, ações destrutivas sempre à vista, controles demais antes do conteúdo, textos de apresentação repetidos e áreas de toque pequenas.

## Decisão

- **Começar uma sessão:** na página do item, virou um botão de largura total. Com o cronômetro ligado, a página explica onde pausar ou parar. A barra diz "agora há pouco" em vez de "0 min", e o bloco Continuar mostra a pílula "rodando".
- **Menu "⋯"** (`details.menu-acoes`): concentra as ações raras ou destrutivas. No topo da coleção ficam editar, exportar Markdown e exportar BibTeX. Na meta anual, a remoção. Em cada item da coleção, "Opções" reúne subir/descer, seção, nota, situação e "Tirar da coleção".
- **Menos controles antes do conteúdo:**
  - em Itens, Filtros e Cards/Tabela/Kanban ficam numa linha só;
  - o bloco Continuar fica só no início (Coleções);
  - em Cartões, "Revisar (N)" vem com a contagem, e o checkbox "mostrar só a frente" saiu (a tela de revisão já tem "mostrar o significado primeiro").
- **Textos de apresentação** de Coleções e Cartões só aparecem com a página vazia.
- **Toque:** "editar" dos cartões, "ocultar", o menu "⋯" e as abas de visão têm pelo menos 44 px de altura.

O contraste do botão principal no modo escuro foi medido (texto #0d1117 sobre #64a8f0) e já estava adequado. Não mudou.

## Consequências

- A lista de cartões volta a mostrar sempre frente e verso. Quem quiser praticar sem ver o significado usa "Revisar".
