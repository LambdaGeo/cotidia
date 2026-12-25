# 0132. Importar em lote de outros apps

- **Status:** Proposta
- **Data:** 2026-12-25
- **Relacionadas:** 0018 (exportação e importação em JSON), 0027 (cartões), 0040 (abandonado
  vira Em espera e arquivado), 0126 (referências entre itens)

## Contexto

Cada obra já entra completa pelo DOI, pelo ISBN ou por um link, mas não havia como trazer uma
biblioteca inteira de outro app. Como arquivo, o Cotidia só lia o próprio backup em JSON. Quem
chega do Zotero, do Mendeley, do Goodreads, do StoryGraph ou do Anki teria de cadastrar obra
por obra.

## Decisão

1. **Um campo de arquivo só**, em Conta > Backup. O formato é reconhecido pelo conteúdo:
   JSON do Cotidia, BibTeX (`@tipo{`), RIS (`TY  - `), CSV do Goodreads (coluna
   "Exclusive Shelf"), CSV do StoryGraph (coluna "Read Status") e texto do Anki (linhas
   `#separator:` ou campos separados por tabulação).
2. **Cada formato vira o pacote do backup** (`tracker/importar_outros.py`) e a gravação é a
   de sempre (`portabilidade.importar`): prévia antes de gravar, tudo ou nada, só acrescenta.
3. **Sem rede na importação.** Nada é buscado no Crossref nem no Open Library; referências e
   capas chegam depois, pelos caminhos de sempre.
4. **Tudo entra como privado.** "Manter a visibilidade" só vale para o backup do Cotidia.
5. **Repetições.** Dentro do arquivo, a mesma obra entra uma vez (DOI; sem DOI, ISBN; sem os
   dois, título e sobrenome do primeiro autor). No catálogo, além de DOI, ISBN e URL, uma obra
   sem DOI nem ISBN casa com o item de mesmo título e mesmo sobrenome do primeiro autor. Isso
   só vale para arquivos de outros apps; o backup do Cotidia segue a ADR 0018. O que a pessoa
   já tem na lista fica como está.
6. **BibTeX e RIS.** O tipo vira artigo, livro, capítulo (inclusive trabalho em anais), tese
   (com o grau quando o arquivo diz) ou repositório; o resto vira Outro. Periódico, evento,
   instituição e editora vão para "onde" e "editora". Palavras-chave (e as tags do Mendeley)
   viram tópicos; a nota vira anotação. O arquivo não diz o que já foi lido, então a pessoa
   escolhe na prévia com que status as obras entram (Quero fazer, Em andamento ou Concluído).
   Concluído entra sem data: uma data inventada contaria nas metas do ano.
7. **Goodreads e StoryGraph.** read vira Concluído com a data da leitura; currently-reading,
   Em andamento; to-read, Quero fazer; paused, Em espera; did-not-finish (e estantes como
   "dnf" ou "abandoned"), Em espera e arquivado, como na ADR 0040. Estrelas viram avaliação
   (meia estrela sobe). Resenha e notas privadas viram anotação; páginas viram o total; as
   outras estantes e as tags viram tópicos. A data em que a obra foi adicionada fica como a
   data do registro, para os itens não subirem no feed como novos.
8. **Anki.** Frente e resposta viram cartão; outros campos viram o contexto; etiquetas e o
   último nível do baralho viram tópicos; HTML vira texto; lacunas (`{{c1::…}}`) mostram
   "[…]" na frente e a frase inteira na resposta. Os cartões entram sem item ligado e começam
   a revisão do zero. O arquivo que o próprio Cotidia exporta para o Anki volta inteiro.

## Consequências

- A prévia mostra quantos itens ou cartões são novos, quantos a pessoa já tem, alguns títulos
  e avisos do que ficou de fora (entrada sem título, repetições).
- O limite segue o do backup: 5 MB e 20 mil obras ou cartões.
- Fica de fora por agora: o .apkg do Anki (o formato novo é comprimido com zstd e pediria uma
  biblioteca a mais), PDFs e anexos, resumos, releituras, os "moods" do StoryGraph, sincronizar
  com o Zotero (é um arquivo, uma vez) e destaques do Kindle.

## Alternativas consideradas

- **Uma biblioteca para BibTeX (bibtexparser):** traria uma dependência para um leitor que
  cabe em poucas dezenas de linhas, para os arquivos que o Zotero, o Mendeley e o JabRef geram.
- **Buscar cada DOI no Crossref ao importar:** deixaria a prévia lenta (uma chamada por obra) e
  sujeita a falhas da rede; os dados do arquivo bastam para começar.
- **Uma tela de importação por app:** mais caminhos para a mesma coisa; reconhecer o formato
  pelo conteúdo deixa um campo só.
