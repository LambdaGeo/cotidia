# 0021. Autores e veículos como tabelas compartilhadas

- **Status:** Aceita
- **Data:** 2026-11-28
- **Relacionadas:** 0006, 0007, 0009, 0020

## Contexto

Autores eram um texto livre separado por vírgulas, e o "onde foi publicado" (periódico, editora, plataforma) não existia: o Crossref devolvia periódico, editora, volume, número e páginas, mas o sistema descartava. Com isso, o BibTeX saía incompleto (`@article` sem `journal`, tese sem `school`), nomes com vírgula quebravam a lista, e o mesmo autor ou plataforma aparecia escrito de várias formas ("YouTube", "Youtube", "youtube.com"; "Gilberto Câmara", "Camara, Gilberto"). Para trabalhos de escrita, autoria e veículo corretos são essenciais; para cursos e vídeos, interessa a plataforma e quem ensina.

## Decisão

- **Autor** vira uma tabela (nome, sobrenome, ORCID opcional). Um item tem uma **lista ordenada** de autores (**Autoria**). Em cursos, vídeos, palestras e podcasts, a mesma lista aparece como instrutores ou palestrantes.
- **Veículo** vira uma tabela com categoria: **periódico, evento, editora, plataforma, instituição, organização**. O item aponta para **onde saiu** e, opcionalmente, para a **editora**, e ganha **volume, número, páginas e edição**. O rótulo de "onde" muda com o tipo do item (Periódico, Editora, Plataforma, Instituição…).
- As tabelas são **compartilhadas por todos**, como o catálogo de itens (0006). Qualquer pessoa logada **cria** ao cadastrar; **editar e mesclar** duplicatas fica com o **admin**.
- **Sem variações:** cada autor e veículo tem uma **chave normalizada** (sem acento, sem maiúsculas, sem pontuação; para autores, sobrenome + nome). Ao salvar, um nome cuja chave já existe reaproveita o registro existente. A interface sugere os já cadastrados enquanto se digita.
- **Preenchimento automático** pelas mesmas tabelas: autores (com nome e sobrenome separados), periódico ou evento, editora, volume, número e páginas vindos do Crossref; plataforma detectada pelo endereço (YouTube, Coursera, Udemy, edX, GitHub, arXiv…); título e canal de vídeos do YouTube pelo oEmbed público (sem chave de API).
- **Páginas de autor e de veículo** listam só itens que **alguém registrou como público**, mais os registros do próprio leitor. Um item que só existe em registros privados de outra pessoa não aparece, para não revelar o que ela estuda (0007).
- Os autores em texto já existentes são convertidos por migração: com vírgula, "Sobrenome, Nome"; sem vírgula, a última palavra é o sobrenome.

## Consequências

- BibTeX completo: `author = {Câmara, Gilberto and Costa, Sérgio Souza}`, mais `journal`/`booktitle` (artigos de periódico ou de evento, que viram `@inproceedings`), `publisher`, `school`, `volume`, `number`, `pages`, `edition`, conforme o tipo.
- Filtrar e contar por autor ou plataforma passa a ser possível (páginas de autor e veículo).
- Nomes compostos sem vírgula podem ter o sobrenome mal separado ("Souza Costa" vira nome "Sérgio Souza", sobrenome "Costa"); o admin corrige, e a forma "Sobrenome, Nome" evita o problema na entrada.
- Duplicatas que a normalização não pega (siglas, nomes abreviados) dependem de mesclagem pelo admin.

## Alternativas consideradas

- **Texto livre com sugestões:** reduz variações, mas não permite filtrar nem padronizar de verdade.
- **Campos por tipo (periódico, editora, plataforma, instituição separados):** mais colunas, mesma informação; um campo "onde" com rótulo por tipo é mais simples.
- **Edição colaborativa das tabelas:** exigiria histórico e moderação.
- **Autores com página pública sem filtro:** vazaria registros privados.

## Adendo: podcasts do Spotify pelo link (2026-12-03)

O oEmbed público passou a valer também para o Spotify (`open.spotify.com/oembed`, sem chave). Ao colar o link de um programa (`/show/`) ou episódio (`/episode/`), o título vem sozinho, o tipo vira **Podcast** e a plataforma vira Spotify. O oEmbed do Spotify não traz o autor. Músicas e playlists não contam como podcast.

O tipo também passa a ser reconhecido **só pelo endereço** (`oembed.tipo_por_url`), mesmo sem rede ou quando a pessoa digita o título: YouTube é Vídeo; Spotify (programa ou episódio), Apple Podcasts e Google Podcasts são Podcast. Antes, com o título digitado, esses links viravam "Outro".

Correção (mesmo dia): para link de **programa** (`/show/`), o oEmbed do Spotify devolve o título do último episódio. Nesse caso, o título passa a vir do `og:title` da própria página do programa (o nome usado na pré-visualização de links). O oEmbed fica como reserva. Episódios continuam usando o oEmbed.
