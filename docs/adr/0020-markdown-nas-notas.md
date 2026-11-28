# 0020. Markdown nas notas, renderizado e sanitizado no servidor

- **Status:** Aceita (implementação em andamento)
- **Data:** 2026-11-28
- **Relacionadas:** 0004, 0007, 0019

## Contexto

As notas de um registro e as notas de contexto numa coleção são texto puro. A pessoa quer formatação (listas, negrito, links, código, checklists, tabelas) com pré-visualização. O risco principal é segurança: notas públicas aparecem para outras pessoas, e Markdown aceita HTML embutido, o que abriria espaço para XSS.

## Decisão

- Markdown nas **notas do registro** e nas **notas de contexto** das coleções. Notas de sessão continuam texto puro.
- Renderização **no servidor** com `markdown-it-py`, com **HTML desligado**, seguida de **sanitização** com `nh3` (lista fechada de tags; links só http/https, com `rel="noopener nofollow"`). **Sem imagens** por enquanto (imagens externas revelam o IP de quem lê).
- **Pré-visualização** em abas *Escrever | Visualizar*, pedindo o HTML ao mesmo renderizador do servidor.
- Quebra de linha simples vira quebra (as notas antigas continuam iguais).
- Cartões, kanban e feed mostram um **resumo em texto puro**; a nota formatada aparece completa nas páginas do registro e do item.

## Consequências

- Um único renderizador para exibir e pré-visualizar: o preview é fiel e só há um ponto a proteger.
- O MCP já recebe Markdown naturalmente; a exportação em Markdown (0019) fica trivial.
- Fórmulas LaTeX (KaTeX) ficam para uma etapa futura.

## Alternativas consideradas

- **Renderizar no navegador** (marked + DOMPurify): preview instantâneo, mas dois renderizadores que podem divergir e dois pontos de segurança.
- **Editor WYSIWYG:** pesado, e esconde o Markdown que a pessoa quer exportar.
