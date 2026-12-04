# 0035: Itens como biblioteca: tipo, filtro lembrado e estante

- Status: aceito
- Data: 2026-12-01

## Contexto

Não dava para filtrar Itens por tipo. "Os livros que estou lendo" misturavam o livro com o Duolingo, os artigos e os capítulos. Os filtros de status (seis botões grandes em duas linhas), a busca e os tópicos ocupavam meia tela antes do primeiro item.

## Decisão

- **Faixa de tipos** no topo: Tudo · Livros · Práticas · …, só com os tipos que a pessoa tem, do mais usado para o menos. Logo abaixo, uma **faixa de status** só com os estados que têm itens. As duas rolam para o lado e ocupam uma linha cada. As contagens de status respeitam o tipo escolhido.
- **Busca e tópicos** ficam atrás do 🔍, que abre sozinho quando há busca ativa.
- **Filtro lembrado:** o último tipo, status, tópico e busca ficam guardados na sessão. Voltar a Itens sem parâmetros reabre nesse filtro. Os links dos filtros levam `f=1`, para que "Tudo"/"Todos" também sejam lembrados (e assim seja possível limpar).
- **Estante:** uma quarta visão, ao lado de Cards, Tabela e Kanban, com capas **geradas** a partir do título. A cor vem de um hash do título, nos tons da paleta LambdaGeo; o título aparece em serifa, com o autor embaixo, o ícone do tipo e uma lombada. Embaixo de cada capa vão o progresso e o status. Não há imagens externas, então funciona offline e no app desktop, e todas as capas têm o mesmo estilo.

## Consequências

- "Livros que estou lendo" fica a dois toques (Livros + Estudando) e, depois disso, a zero, porque o filtro é lembrado.
- As capas reais (Open Library por ISBN) ficam como possível evolução, por cima da gerada.

## Filtro por coleção (2026-12-01)

O seletor "todas as coleções" fica dentro do 🔍, para não somar uma terceira faixa. Quando há uma coleção escolhida, aparece a etiqueta "📁 Nome ✕" ao lado do 🔍, e o ✕ tira o filtro. O filtro combina com tipo e status, conta nos status e é lembrado como os outros. Só filtra coleções da própria pessoa: o id de uma coleção alheia é ignorado.

## Adendo: "+ Novo" no computador (2026-12-02)

O botão flutuante "+" fica no canto da janela, e numa tela larga isso é longe da coluna de conteúdo. No computador (mais de 40rem de largura) ele some e dá lugar a um botão "+ Novo item" (ou "+ Nova coleção") ao lado do título da página, que abre o mesmo painel. No celular continua o botão flutuante, porque o polegar alcança o canto de baixo.

## Adendo: tabela com "Adicionado" e ordenação visível (2026-12-04)

A visão Tabela ganhou a coluna **Adicionado** (`Registro.criado_em`, quando o item entrou na lista), ordenável como as outras. A ordenação por coluna já existia, mas não era percebida. Agora todo cabeçalho ordenável mostra ↕ esmaecido, e a coluna ativa fica em destaque com ▲ ou ▼ (e `aria-sort`, para leitores de tela). Nas colunas de data (Adicionado, Atualizado), o primeiro toque ordena da mais recente para a mais antiga.
