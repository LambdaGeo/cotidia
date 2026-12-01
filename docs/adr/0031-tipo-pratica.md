# 0031: Tipo "Prática" para atividades contínuas

- Status: aceito
- Data: 2026-12-01

## Contexto

Os tipos de item eram todos de conteúdo (artigo, livro, curso, vídeo…), com começo, fim e uma unidade de progresso. Parte do estudo, porém, é prática contínua: um app de idiomas (Duolingo, Busuu), uma conversa com IA para treinar inglês, exercícios. Essas atividades não têm fim nem páginas. Por isso, uma trilha como "Inglês" aparecia como "0 de 3 concluídos", um número sem sentido.

Chegamos a cogitar guardar o prompt usado com a IA, mas a ideia foi descartada: o que importa registrar é o tempo, a constância e as expressões aprendidas, e os cartões já cobrem as expressões.

## Decisão

- Novo `TipoItem.PRATICA` ("Prática").
- Na página de um item de prática não aparecem medida, posição, total nem "parei em". Ficam o cronômetro, as sessões, as notas e os cartões.
- O progresso de uma coleção (concluídos/total) ignora as práticas. Uma trilha só com práticas não mostra barra de conclusão.
- A lista de coleções mostra, para todas, o tempo desta semana e a última sessão ("35 min esta semana · última sessão hoje").

## Consequências

- Itens antigos de prática cadastrados como "Outro" ou "Curso" são mudados à mão, em "corrigir dados". Não há migração automática, porque não dá para saber com segurança o que é prática.
- Uma trilha mista (livro de gramática + Duolingo) mostra a conclusão só do conteúdo, e a atividade inclui tudo.
