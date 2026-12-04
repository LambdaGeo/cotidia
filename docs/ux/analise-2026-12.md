# Análise de design e usabilidade — dezembro de 2026

Percorrendo as telas principais num celular (390 px). O app é coerente: quatro abas
claras, o Início responde "o que faço hoje?" e os detalhes ficam recolhidos. Os
problemas estavam mais na densidade e na consistência do que na estrutura.

## Feito (ADR 0048)

1. **Hábitos do Início quebravam a linha**: os botões ▶ e "✓ feito" caíam para baixo do
   nome. Agora a contagem fica sob o título e os botões são quadrados (▶ e ✓).
2. **Biblioteca gastava meia tela antes do primeiro item** (abas, tipos, status, lupa e
   visão). No celular, tipo e status viraram um botão só, "Tudo ▾", ao lado da lupa e da
   visão; "Selecionar vários" foi para o menu da visão.
3. **Estante mostrava 4 itens por tela** e as capas geradas eram todas azul/verde. Agora
   são 3 colunas no celular, com mais matizes, e a pílula de status some quando a lista já
   está filtrada por status.
4. **O botão + cobria a última capa**: há espaço reservado no fim da lista.
5. **Progresso tinha quase 3 telas**: virou abas **Semana · Ano · Sessões**.
6. Vocabulário: o termo é **ofensiva**, no Início e no Progresso ("18 semanas de ofensiva").

## Pendente

- **Cartões**: lista de 35 linhas iguais; agrupar por fonte (Duolingo, Tomlin…), recolhida.
- **Vocabulário**: "Tudo" e "Todos" convivendo; "Estudo" duas vezes no item (aba e título
  do cartão).
- **Alvos de toque**: links de texto pequenos ("progresso", "mostrar respostas",
  "exportar para o Anki", "ver como tabela") ficam abaixo dos 44 px.
- **Ícones**: emoji (🎯 📏 ⏱ 🍅) ao lado dos ícones de linha da navegação.
- **Contraste**: o cinza do texto secundário sobre o fundo cinza-claro está no limite.
- **Criar item**: três entradas (+ flutuante, "+ Novo item" e a página de adicionar).
