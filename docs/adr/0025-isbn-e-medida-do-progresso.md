# 0025. Livros pelo ISBN e unidade de medida escolhida (e-books)

- **Status:** Aceita
- **Data:** 2026-11-29
- **Relacionadas:** 0021 (catálogo), 0024 (progresso)

## Contexto

O TCC que deu origem ao projeto (2022) previa extrair do acervo das bibliotecas dados como título, autor, ISBN, editora e edição (RF005). Hoje o preenchimento automático só funciona por DOI, e a maioria dos livros não tem DOI. Além disso, o progresso em páginas (0024) não serve para e-books: no Kindle e em leitores semelhantes, a página muda com o tamanho da letra, e o que se vê é porcentagem ou "posição".

## Decisão

- **ISBN no campo de adicionar**, ao lado de DOI e link. Aceita ISBN-10 e ISBN-13, com ou sem hífens e prefixo; o dígito verificador é conferido (um número qualquer não vira ISBN) e o ISBN-10 é convertido para 13. `Item.isbn` é único, como o DOI: o mesmo livro não se duplica no catálogo.
- **Fontes abertas e sem chave:** Open Library primeiro; Google Books completa o que faltar (costuma ter mais livros brasileiros e o número de páginas). Nenhuma falha de rede impede o cadastro: sem resposta, pede-se o título.
- **Número de páginas no item (`Item.paginas_total`) como sugestão:** quem registra o livro já começa com esse total no progresso; cada registro continua com o seu total (0024). Editável por quem cadastrou o item.
- **A editora vira o "onde" do livro**, como já acontece com livros do Crossref (0021). O BibTeX de livros ganha `isbn`.
- **Livro na web conta capítulos:** um livro com link e sem ISBN nem número de páginas (livros abertos em HTML, como os feitos com MkDocs ou Quarto) usa capítulos como padrão; documentação já usa seções.
- **Unidade de medida por registro (`Registro.medida`)**: vazio usa a do tipo; as opções são porcentagem (e-book, total fixo em 100), posições do Kindle, páginas, capítulos, aulas, minutos e seções. A tela mostra "40%" ou "2100 de 5400 posições"; a previsão de término funciona igual.
- **Integração com o catálogo da biblioteca da UFMA** fica de fora: depende do sistema da biblioteca e de acesso; o ISBN é o elo para isso no futuro.
- JSON (0018) e MCP levam ISBN, número de páginas e medida.

## Consequências

- Cadastrar um livro passa a ser colar o ISBN, como já era com o DOI de um artigo.
- Livros pouco catalogados (edições locais antigas) podem não ser achados; o título à mão continua valendo.
- Um e-book em porcentagem não tem "páginas" para a retrospectiva; nada lá depende disso.

## Alternativas consideradas

- **Só Google Books:** exige chave para uso intenso e tem termos mais restritivos; fica como complemento.
- **Tipo "e-book" separado de livro:** misturaria formato com obra; a mesma obra pode ser lida em papel por uma pessoa e no Kindle por outra.

## Leitura pela câmera (2026-12-01)

No celular, o botão "📷 Ler código de barras (ISBN)" abre a câmera traseira e lê o EAN-13 do livro (prefixo 978/979, que é o próprio ISBN-13). Em seguida, envia o formulário, e a busca por ISBN acima faz o resto.

A leitura usa o leitor nativo do navegador (`BarcodeDetector`, presente no Chrome para Android), sem biblioteca extra. Onde ele não existe (Safari, navegadores de computador), o botão simplesmente não aparece. A câmera exige HTTPS, que é o caso pelo Tailscale.

Se o ISBN não for encontrado, o formulário volta já preenchido com ele, e só falta digitar o título.
