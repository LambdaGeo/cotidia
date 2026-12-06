# 0069 — Marcas das anotações em palavras

- Status: Aceita
- Data: 2026-12-06
- Ajusta: [0030](0030-continuar-social-opcional-e-salvamento-automatico.md), [0067](0067-destaques-icones-e-cartao-de-qualquer-nota.md), [0068](0068-resumo-da-sessao.md)

## Contexto

Os atalhos das anotações escreviam emojis no texto (📌 resumo, 💡 ideia, ❓ dúvida). Na
tela já aparecem ícones de traço fino (ADR 0067), mas no campo de texto os emojis ficavam
coloridos, destoando dos botões logo acima, e no `.md` exportado dependiam da fonte.

Avaliadas: palavras; Markdown puro (`##` para resumo, mas nada para ideia e dúvida);
callouts do Obsidian (`> [!tip]`, longos para o celular); símbolos (`=`, `!`, `?`, crípticos,
e `!` confunde com imagem).

## Decisão

Palavras no começo da linha, com o destaque mantido como citação do Markdown:

```
Resumo: to suit / to fit / to match no trabalho
> It suits you.
Ideia: fit = tamanho; suit = estilo
Dúvida: match com cores?
```

- O leitor aceita maiúsculas ou minúsculas, "Duvida" sem acento e as formas em inglês
  (`Summary:`, `Idea:`, `Question:`), pensando numa versão em inglês do app.
- Os emojis antigos continuam valendo.
- A migração `0036_marcas_em_palavras` converte as notas existentes (sessões e cronômetro em
  andamento), só no começo da linha.

## Consequências

- O texto cru se lê como nota comum, no app e em qualquer exportação.
- Uma linha de texto livre que comece com "Ideia:" passa a ser ideia — o que é o esperado.
