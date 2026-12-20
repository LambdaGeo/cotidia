# ADR 0125: DOI editável em "Editar dados do item"

- Status: aceita
- Data: 2026-12-20

## Contexto

Uma obra em produção (ADR 0114) nasce sem DOI: o atalho Artigo aceita só o título desde
12/12/2026. Quando a obra fica pronta e é publicada, ela ganha um DOI. Até aqui o DOI só
entrava no cadastro, e "Editar dados do item" o mostrava como "não editável". Quem
terminava um artigo não tinha onde pôr o DOI, que faz falta no BibTeX, no RIS e na página
do item.

## Decisão

- "Editar dados do item" ganha o campo DOI, ao lado da URL, para artigo, livro, capítulo,
  tese e outro. Aceita `10.1234/abcd`, `doi:…` ou `https://doi.org/…` e guarda o DOI
  normalizado, como no cadastro.
- O DOI continua único no catálogo, como o ISBN (ADR 0025): se outro item já tem o mesmo
  DOI, a edição recusa com aviso.
- Se o item não tem URL, o DOI vira o link (`https://doi.org/…`), para o "Abrir" da página
  do item levar ao artigo.
- Apagar o campo tira o DOI. Só quem cuida do item pode editá-lo (ADR 0086).
- Ao pôr um DOI novo (ou quando o item com DOI ainda está sem periódico ou ano), salvar
  busca o DOI no Crossref e preenche **só os campos vazios**: ano, periódico ou evento,
  livro ou anais, volume, número, páginas, edição, editora (fora de artigo) e autores, se
  não houver nenhum. O título e tudo o que a pessoa digitou ficam como estão. A mensagem
  depois de salvar diz o que foi completado, ou que o DOI não foi achado no Crossref.
  (Adendo de 20/12/2026: a primeira versão não buscava nada e o artigo ficava sem dados.)

## Consequências

- Sem migração: o campo `Item.doi` já existia.
- O selo Produzindo/Produzido e o status não mudam ao pôr o DOI.
