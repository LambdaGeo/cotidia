# 0034: "+ Novo" por atalhos de tipo

- Status: aceito
- Data: 2026-12-01

## Contexto

O formulário de novo item era um só para tudo: DOI, ISBN ou link, título, autores, tipo, status, visibilidade e tópicos. Para uma prática, metade dos campos não servia. Num livro, o ISBN pela câmera ficava no meio de outros campos. E um e-book exigia criar o livro e depois mudar a medida em "Mais detalhes".

## Decisão

Ao abrir "+ Novo" (na lista e na coleção), a pessoa vê primeiro botões grandes com quatro atalhos, mais "Outro item…". Cada atalho abre um formulário curto:

- **Livro:** ISBN (com a câmera) ou título e autor.
- **E-book:** título, autor, medir em porcentagem ou em posições do Kindle, link opcional.
- **Prática:** nome, link e tópicos, com status Estudando.
- **Artigo:** DOI ou link, e o título se não houver DOI.
- **Outro item…:** o formulário completo de antes, com "detectar". Autores e tópicos ficam recolhidos.

Os atalhos seguem a ordem de uso da pessoa. No caso do e-book, contam os livros medidos em porcentagem ou posições. Todos enviam para a mesma view `adicionar`, só com padrões diferentes em campos ocultos. Não há modelo nem migração novos: o e-book é um livro com `medida` definida já na criação.

Sem JavaScript, só o formulário completo aparece. Se o ISBN não for encontrado, a página volta com o formulário completo aberto e já preenchido.

## Consequências

- Cadastrar algo comum leva 2 ou 3 campos.
- No caso genérico, há um toque a mais ("Outro item…").
