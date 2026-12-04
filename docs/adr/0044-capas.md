# 0044: Capas: gerada por padrão, oficial pelo ISBN, pessoal por foto

- Status: aceito
- Data: 2026-12-04

## Contexto

A estante (ADR 0035) mostra capas geradas a partir do título, uma cor calculada a partir do texto. Funciona, mas livros conhecidos ficam mais fáceis de achar com a capa real, e há casos sem capa oficial (apostila, livro impresso antigo, curso) em que a pessoa quer fotografar a capa.

## Decisão

A **capa gerada continua o padrão**. Por cima dela, nesta ordem de preferência:

1. **Capa pessoal**: a que a pessoa escolheu em ⋯ → **Trocar capa** → "📷 Foto ou galeria". Fica no **registro** (`Registro.capa`) e **só o dono vê**: o item é compartilhado, então ninguém troca a capa dos outros, e uma foto com direito autoral não vai parar no lado social.
2. **Capa oficial**: para livros com ISBN, é buscada sozinha na **Open Library** (`covers.openlibrary.org/b/isbn/<isbn>-L.jpg?default=false`, sem chave) ao cadastrar. Também dá para pedir em "📚 Usar a capa oficial". Fica no **item do catálogo** (`Item.capa`), igual para todos.
3. **Capa gerada**, quando não há nenhuma das duas.

Como as imagens são tratadas:

- **Processamento** (Pillow): a imagem é girada conforme o EXIF, cortada no centro em 2:3 e reduzida a WebP 300×450, com uns 30 KB. São no máximo 10 MB na entrada, e há um limite de 40 milhões de pixels contra bombas de descompressão. O que não é imagem é recusado.
- **Onde ficam**: em `MEDIA_ROOT`, ao lado do banco (`/data/midia` no Docker), no mesmo volume. Não há rota pública de mídia. Cada imagem passa por uma view que confere o acesso: a pessoal só para o dono, a oficial para quem estiver logado. O nome do arquivo leva o hash do conteúdo, então o cache do navegador pode ser longo (`immutable`), e trocar a imagem muda a URL.
- **Limpeza**: ao trocar ou remover uma capa, o arquivo antigo é apagado, e ao remover o registro, a capa pessoal também.

## Fica para depois

- **Capa por link da internet**: exige baixar no servidor com proteção contra SSRF (recusar endereços internos), limite de tamanho e de tipo.
- **Backup com imagens**: a exportação ainda é só o JSON. Restaurar volta às capas oficial ou gerada, e as pessoais se perdem até o backup virar um `.zip`.

## Consequências

- Uma dependência nova: `pillow`.
- Cadastrar um livro por ISBN faz mais uma consulta de rede, à Open Library (até 8 s). Se falhar, o item é criado igual, com a capa gerada.
