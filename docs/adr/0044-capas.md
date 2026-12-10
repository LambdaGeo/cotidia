# 0044: Capas: gerada por padrão, oficial pelo ISBN, pessoal por foto

- Status: aceito; a capa pessoal saiu na ADR 0100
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

- **Backup com imagens**: a exportação ainda é só o JSON. Restaurar volta às capas oficial ou gerada, e as pessoais se perdem até o backup virar um `.zip`.

## Consequências

- Uma dependência nova: `pillow`.
- Cadastrar um livro por ISBN faz mais uma consulta de rede, à Open Library (até 8 s). Se falhar, o item é criado igual, com a capa gerada.

## Adendo: capa por link da internet (2026-12-04)

Em Trocar capa, "🔗 Link de uma imagem ou página". O servidor baixa a imagem e a trata como as outras (corte 2:3, WebP), e o resultado vira a capa pessoal. Se o link for de uma **página** (Amazon, Goodreads, editora), o app usa a `og:image` dela, a imagem da pré-visualização do link.

Como é o servidor quem faz a requisição, há proteção contra SSRF, para ninguém usar o recurso para alcançar a rede interna:

- **Só http(s).**
- **O host precisa resolver só para IPs públicos** (`ipaddress.is_global`). Ficam de fora localhost, redes privadas, link-local e metadados de nuvem (169.254.169.254), além da faixa 100.64/10, que é a do Tailscale.
- **Redirecionamentos são seguidos à mão** (no máximo 3), e cada destino passa pela mesma checagem.
- **Leitura limitada a 10 MB**, e o conteúdo precisa ser `image/*`, ou HTML com `og:image`.

Risco que sobra: *DNS rebinding*, quando o nome resolve para um IP público na checagem e para um interno na conexão. Para um serviço pessoal atrás do Tailscale, aceitamos esse risco. Num lançamento público, a conexão deve ser feita ao IP já validado.

## Adendo (2026-12-04): logo e imagem deitada vão inteiros

Cortar tudo no centro para 2:3 funcionava para foto de capa, mas cortava logos quadrados
(Duolingo, Busuu) e prints deitados. Agora:

- Imagem já em pé, com proporção entre 0,55 e 0,8 (perto de 2:3): corta no centro, como
  antes.
- Quadrada, deitada ou muito comprida: vai **inteira**, centralizada (86% da capa), sobre a
  **cor da sua própria borda** (a cor mais comum nas bordas, média dos tons do grupo
  vencedor), então o fundo continua o da imagem, sem faixa.
- Transparência (PNG) vira essa cor de fundo, não preto.

Capas já salvas não mudam: o original não é guardado. Basta escolher a imagem de novo.
