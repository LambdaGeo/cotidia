# 0126. Referências entre itens: o que um item cita e quem o cita

- **Status:** Proposta (branch `feat/referencias-entre-itens`, ainda fora da main)
- **Data:** 2026-12-22
- **Relacionadas:** 0021 (autores e veículos compartilhados), 0086 (posse do item), 0105 (notas
  privadas), 0114 (Produzindo), 0119 (visitante sem nomes), 0123 (achados do teste de invasão),
  0125 (DOI editável)

## Contexto

Um artigo cita outros. Ao ler um item, ou ao escrever, quem estuda quer ir dele às obras que ele
cita e às que o citam. Hoje o Cotidia não liga um item a outro: a única forma de juntar obras é a
coleção, que é pessoal e serve à escrita (ADR 0010).

## Decisão

1. **No catálogo, não por pessoa.** Citar é dado bibliográfico, como a lista de autores (ADR
   0021): "este artigo cita aquele" vale para todos. Uma tabela `Referencia` liga um item
   (`item`) a uma obra citada, com `alvo` (o item citado, quando está no catálogo), `doi`,
   `texto` (a referência como veio), `ordem` e `origem` (Crossref ou manual).
2. **Vem do Crossref.** O app já busca o DOI ao cadastrar e ao pôr o DOI na edição (ADR 0125);
   a mesma resposta traz a lista `reference` quando a editora a depositou. Ela é guardada sem
   chamada a mais. `Item.referencias_buscadas_em` marca que a busca foi feita, para não repetir
   a cada edição. O comando `trazer_referencias` busca a lista dos itens antigos com DOI, um por
   segundo.
3. **Sem itens em massa.** Uma referência que não está no catálogo fica como texto. Quando
   alguém cadastra aquele DOI, ela se liga sozinha (sinal `post_save` do item). Na lista, cada
   uma com DOI tem "Adicionar", que abre o cadastro já com o DOI.
4. **Privacidade na leitura.** Uma ligação só aparece como ligação se o leitor pode ver os dois
   itens, pela regra de `servicos.item_visivel` (registro público, publicação, o próprio leitor,
   quem cadastrou, indicação recebida, curadoria). O item que o leitor não pode ver cai para o
   texto do Crossref, sem link, e não entra em "no Cotidia" nem em "Citado por". As contagens
   saem da lista já filtrada (lição do achado médio do teste de invasão, ADR 0123). Ninguém
   aparece como autor da ligação, e o visitante vê só obras e números (ADR 0119).
5. **Na tela, pouco.** O uso diário não muda. Na página do item da Biblioteca, um link
   "N referências" ao lado de "Quem mais estuda" e, na aba Anotações, abaixo de Coleções, a
   linha "Referências: N, M no Cotidia · citado por K" com "Ver as referências". A lista fica
   numa página própria (`/item/<id>/referencias/`): obras do catálogo primeiro (com "Na
   biblioteca" quando são do leitor), depois "Só como texto", recolhido, e "Citado por". A
   página pública do item ganha a mesma linha de números. Nada aparece quando não há
   referências.
6. **Fora desta etapa:** levar as referências no JSON
   do backup e em "Leve seus dados", e usar a lista na obra em produção. Para escrever, a
   coleção continua sendo a lista de referências.

## Consequências

- O "Citado por" cresce sozinho conforme o catálogo cresce, mas só mostra o que o catálogo do
  Cotidia tem: o Crossref não dá a lista de quem cita a quem não é membro.
- Muitas revistas menores não depositam referências; nesses itens nada aparece.
- BibTeX e RIS não mudam: não têm campo padrão para "cita".
- Testes em `tests/test_referencias_entre_itens.py` (leitura do JSON, ligação automática,
  privacidade nos dois sentidos, página para visitante, comando). A varredura de autorização
  (`test_varredura_autorizacao.py`) já cobre a rota nova.

## Alternativas consideradas

- **Ligação pessoal**, como a coleção: privacidade trivial, mas cada pessoa refaz o trabalho, o
  Crossref não ajuda a todos e o "Citado por" só mostra o que a própria pessoa ligou.
- **Links dentro das notas:** sem "Citado por" nem contagem, e puxaria o app para editor.
- **Criar um item para cada referência:** encheria o catálogo de obras que ninguém estuda, todas
  com quem cadastrou o artigo como dono.
- **Lista aberta dentro da página do item:** 30 a 100 linhas pesariam a página que se usa todo
  dia; a página própria carrega só quando se pede.

## Adendo: ligar à mão (2026-12-22)

Quando a obra não tem DOI (uma obra em produção) ou a editora não depositou a lista, nada vinha
do Crossref. Decisão do Sergio: **quem tem o item na biblioteca liga**.

- Na página de referências, "+ referência" abre uma busca por título ou DOI nos itens do
  catálogo que a pessoa vê (a regra de `item_visivel`), menos o próprio item e os que já estão
  na lista. Cada resultado tem "Ligar como referência". Para a obra que não aparece, "Cadastrar
  e ligar", no fim da busca, abre um cadastro curto (DOI, ISBN ou link; título; autores; tipo)
  já com o que foi buscado no campo certo. Ao salvar, a obra entra no catálogo e na biblioteca de
  quem cadastrou ("Quero fazer" ou "Concluído", com a visibilidade padrão dos itens novos) e já
  fica ligada. Só quem pode ligar ao item vê e usa o cadastro.
- `Referencia.criado_por` guarda quem ligou (migração 0058), só para desfazer: **só quem ligou
  desfaz** (ou a curadoria). As que vieram do Crossref não se desfazem à mão. Nunca aparece na
  tela quem ligou.
- Uma ligação feita à mão não tem texto do Crossref. Se o leitor não pode ver o item citado, ela
  **some por inteiro**, inclusive das contagens, para o título de um item privado não vazar.
- Em artigos, livros, capítulos, teses, documentação, repositórios e "outro", a linha
  "Referências" da aba Anotações aparece mesmo vazia ("nenhuma · Ligar uma referência"); em
  cursos, vídeos, podcasts, palestras e práticas, só quando há referências.
