# 0067 — Destaques, ícones de traço e cartão de qualquer anotação

- Status: Aceita
- Data: 2026-12-06
- Ajusta: [0061](0061-caderno.md), [0062](0062-quinta-rodada-de-usabilidade.md), [0065](0065-referencia-do-trecho.md)

## Contexto

Três pontos nas anotações estruturadas:

- **Ícones**: ❝, 💡 e ❓ são emojis; no Android saem coloridos e pesados, destoando dos ícones
  de traço fino da navegação e do cronômetro.
- **Nome**: "trecho" é neutro. A prática é a da canetinha: marcar ao ler e voltar depois,
  como os "Destaques" do Kindle e do Kobo (*highlights*).
- **"+ cartão" inconsistente**: na linha do tempo do Caderno, só em trechos, ideias e
  dúvidas (não em texto livre, justamente onde ficam notas como "substantivos abstratos são
  incontáveis"); no Caderno filtrado, como "→ cartão" noutro lugar; nas anotações do item,
  em lugar nenhum.

## Decisão

1. **Destaque** substitui "trecho" na interface (atalho, filtros, textos). A marca no texto
   continua `>`, e os códigos internos (`trecho`, `?ver=trechos`) ficam.
2. Ícones SVG de traço fino (`_icone_nota.html`): destaque (barra e linhas), ideia (lâmpada),
   dúvida ("?" no círculo), na cor do texto secundário, nos atalhos, nos filtros e nos
   blocos. O destaque em si não leva ícone: barra lateral e serifa. No texto salvo seguem
   `💡` e `❓`, então nada do que foi escrito muda.
3. **Todo bloco pode virar cartão, em todo lugar**: um só modelo (`_bloco_nota.html`), com
   "+ cartão" no mesmo canto, no Caderno (linha do tempo e filtrado) e no Diário do item,
   inclusive texto livre.
4. **Cartão da seleção**: selecionar parte de um bloco mostra uma pílula fixa embaixo,
   "+ cartão com a seleção" (fora do alcance do menu do sistema). A seleção vai para a frente
   e o bloco inteiro para o exemplo (`novo_cartao?text=…&exemplo=…&item=…`). O texto é
   guardado durante a seleção e a pílula some com atraso, porque no celular tocar nela
   desfaz a seleção. Seleções que atravessam blocos ou passam de 500 caracteres não contam.

## Consequências

- Anotações com a mesma linguagem visual do resto do app.
- Qualquer nota vira cartão em um toque; uma palavra ou expressão dela, em dois.
- O comportamento da seleção depende do navegador do celular; foi testado com Playwright,
  e a prova real é no aparelho.

## Adendo (2026-12-06): usar tudo na frente

Texto com mais de 200 caracteres vai para o exemplo (pensado para o "Compartilhar", em que
se guarda uma expressão de dentro do parágrafo). Num destaque que se quer lembrar inteiro,
isso obrigava a copiar e colar. O aviso "O texto é longo…" ganha o link **usar tudo na
frente**, que sobe o texto do exemplo para a frente na própria página. Só aparece se o texto
couber na frente (até 500 caracteres).
