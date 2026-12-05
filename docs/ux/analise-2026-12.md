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

## Segunda rodada (ADR 0050)

Melhorou: a Biblioteca começa com uma linha de filtros; a Estante mostra ~9 capas; a aba
Semana do Progresso cabe em pouco mais de uma tela; os Cartões cabem numa tela.

Feito:

1. Coleção com o mesmo menu de visão da Biblioteca, "Fora das seções" no fim e ⋯ nas seções.
2. Cartão da ofensiva com texto direto.
3. Item sem o título "Estudo" repetido; "Editar dados do item" no ⋯.
4. Alvos de toque maiores (cabeçalhos da Tabela, resumos do item).
5. Revisar com cartão mais alto e dica sem "espaço" no celular.

## Terceira rodada (ADR 0051)

Olhou cronômetro rodando, Sessões, Conta, Kanban, modo escuro e computador. Modo escuro
consistente. Contraste do texto secundário medido: 5,6:1 (passa no AA).

Feito:

1. Barra do cronômetro numa linha no celular.
2. Biblioteca no computador com status, lupa, seleção e visão numa linha; busca recolhida.
3. Kanban no celular com uma coluna inteira por vez.
4. Sessões do dia numa lista, sem "sem hora".

## Quarta rodada (ADR 0060)

O que sobrou era acabamento. Feito: Conta em três cartões com botão próprio de arquivo;
seleção de vários nos Cartões (pôr tópico, apagar, "todos"); alvos de toque maiores sem
mudar o visual; ícones do cronômetro no mesmo traço; meta do hábito no fim em livros; barra
de progresso só com algo concluído; rótulos mais curtos.

## Quinta rodada (ADR 0062)

Seguiu o caminho de uma sessão (começar, anotar, parar) e olhou o Caderno. Feito: painel de
anotar sem o ✎ solto; ao parar, ícone de pausado em SVG, mínimo de 1 min e sem "·" solto;
"+ cartão" discreto na linha do bloco; "3h" em vez de "3h00"; sem frase repetida no item.

## Sexta rodada (ADR 0064)

Olhou o Ano, o Início no computador e as formas de criar. Feito: calendário de constância
alinhado à semana, sem coluna cortada, e legenda numa linha; títulos de "Onde foi o seu tempo"
numa linha com reticências; cartões de "Continuar" mais largos no computador; a meta principal
virou **Geral** (filtros seguem com "Tudo"); um **+ por aba**, que cria o que a aba mostra.

## Pendente

- **Computador**: o Início usa só a coluna central; daria para pôr o resumo da semana ao lado.
- **Ícones**: emoji (🎯 📏 ⏱ 🍅) ao lado dos ícones de linha da navegação.
- (Criar item com três entradas: resolvido pelo + contextual da ADR 0064.)
- (Cartões agrupados por tópico ou fonte: feito na ADR 0049.)
