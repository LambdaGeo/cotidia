# 0114. Marca "Produzindo": a obra em produção na Biblioteca

- **Status:** Aceita
- **Data:** 2026-12-12
- **Relacionadas:** 0048 (filtros no celular), 0054 (rótulos neutros), 0082 (linha da lista),
  0090 (minhas publicações), 0103 (cartão do Kanban)

## Contexto

Quem estuda também produz: um artigo, a dissertação, um livro, um curso, um podcast. Muita
gente já cadastra a obra em produção como um item qualquer, para cronometrar o tempo e acompanhar o
status no Kanban. Funciona, mas a obra fica igual às leituras. Para diferenciar, o jeito hoje é
pôr "Escrita:" no título, e isso suja o título, a busca e o BibTeX.

Marcar a pessoa como autora não serve: "Eu escrevi" e "Sou eu" (ADR 0090) mandam a obra para
as publicações, que são para obras prontas.

Uma primeira versão desta ADR propunha acompanhar a produção a fundo (ponte do Caderno à
escrita, material da obra, linha para recomeçar, recurso por conta). Ficou para depois: o que
faz falta hoje é só diferenciar a obra. O Cotidia não é para ser genérico; listas de tarefas,
quadros com etapas e prazos de outras pessoas continuam fora.

## Decisão

Uma marca no registro: **"Produzindo"**. Ela só diferencia; nada mais muda. O nome é
"Produzindo", e não "Escrevendo", para servir também a quem grava um podcast, monta um curso
ou faz outro tipo de obra.

1. **O campo.** `Registro.producao`, verdadeiro ou falso, desligado por padrão. Fica no
   registro, e não no item, porque é da pessoa: o mesmo item pode estar em produção para uma
   pessoa e ser leitura para outra.
2. **Onde marcar.** Uma caixa "Estou produzindo" no "+ Novo" (no "Outro item…" e, desde
   12/12/2026, também nos atalhos Livro, E-book, Prática e Artigo) e em Detalhes, na página
   do item. Vale para qualquer tipo. Marcar "Eu escrevi" no "+ Novo" continua
   mandando a obra para as publicações, sem registro; se as duas caixas vierem marcadas,
   "Eu escrevi" ganha.
3. **Onde aparece.** Um selo na linha da lista (ADR 0082), no cartão do Kanban (ADR 0103),
   nos cards e na tabela, e na página do item. O selo diz "Produzindo" e, depois de
   concluída, "Produzido". Só a própria pessoa vê a marca: no perfil e em "Quem mais estuda"
   o item aparece como qualquer outro.
4. **Filtro.** Um filtro "Produzindo", que mostra só as obras marcadas, somado aos de tipo,
   status, coleção e visibilidade. No computador fica ao lado das faixas de filtro; no
   celular, dentro do "Filtrar ▾" (ADR 0048). Só aparece para quem tem ao menos uma obra
   marcada, ativa ou concluída.
5. **Ao terminar.** A pessoa move a obra para "Concluído", como qualquer item. A marca
   continua e o selo vira "Produzido", então o filtro ainda acha a obra pronta. Ela conta nos
   concluídos do ano como qualquer item. Só vira publicação se a pessoa disser "Sou eu" na
   página do autor (ADR 0090).
6. **O que não muda.** O status (mesmos quatro códigos e rótulos da ADR 0054), as colunas do
   Kanban, o tempo, a constância, as metas, as publicações, a API, o MCP e as exportações.
   Nenhum recurso novo em `RECURSOS`: a marca vale para todas as contas.

## Consequências

- O título volta a ser só o título; quem usava "Escrita:" tira o prefixo e marca a caixa.
- Uma migração com um campo booleano com padrão; nenhum dado muda.
- As horas de produção entram na constância e nas metas como horas de estudo. Se isso
  incomodar no uso, a separação é uma decisão própria, mais tarde.

## Para depois, sem decisão

O que a primeira versão desta ADR propunha fica registrado aqui, para decidir com o uso:

- "Na próxima vez, começar por…" ao fechar uma sessão de produção.
- Uma coleção de referências ligada à obra e o **material da obra**: o Caderno filtrado pelas
  referências, um "→ obra" ao lado do "→ cartão", e "Baixar material" em `.md` com `.bib`.
- Escrever junto (ADR 0078), o orientador ver a constância com consentimento, partes da obra.
- Separar o tempo produzindo do tempo estudando no Progresso.

## Alternativas consideradas

- **"Escrita:" no título.** É o que se faz hoje; suja o título, a busca e o BibTeX.
- **Usar "Eu escrevi".** Manda para as publicações uma obra que ainda não existe.
- **Um tipo novo de item, "Produção".** O tipo diz o que a obra é (artigo, livro, curso);
  um tipo a mais esconderia isso e pediria exceções em metas e filtros.
- **Um status novo, "Produzindo".** Misturaria duas coisas: a obra em produção também fica em
  espera e também é concluída.
- **O nome "Escrevendo".** Foi o primeiro; não serve para um podcast ou um curso gravado.
- **A versão completa da primeira proposta.** Mais do que a falta de hoje pede; fica para
  depois do uso.

## Adendo: "Produzindo" vira um botão de ligar e desligar (2026-12-24)

O filtro só sabia mostrar as obras marcadas. Com o uso, faltou o contrário: ver as leituras e os
estudos sem as obras que a pessoa está produzindo. O item 4 da decisão muda assim:

- **Um botão só.** No grupo "Produção" do "Filtrar ▾" (e na faixa, no computador) fica um botão
  de ligar e desligar chamado **"Produzindo"**, com a contagem. **Ligado**, o padrão, mostra
  tudo, como sempre. **Desligado**, esconde as obras marcadas, ativas e concluídas. O botão do
  filtro mostra "Produzindo oculto" enquanto ele está desligado, para a lista não parecer menor
  sem motivo.
- **O que sai.** O filtro que mostrava só as obras marcadas deixa de existir. O selo
  "Produzindo"/"Produzido" continua em todas as visões, e quem quiser ver só as obras pode juntá-las
  numa coleção.
- **Na URL.** O mesmo parâmetro: `produzindo=0` desliga. Sem parâmetro, ou com outro valor, nada é
  escondido; um `produzindo=1` lembrado de antes deste adendo passa a mostrar tudo. O botão soma
  com tipo, status, visibilidade, coleção e busca, e fica lembrado como os outros filtros.
- **A busca.** O formulário da lupa passa a levar a visibilidade e o botão desligado. Antes,
  buscar tirava os dois filtros.
- **Nomes considerados.** "Sem produção" (uma terceira opção ao lado de "Tudo" e "Produzindo")
  foi a primeira versão; a pessoa não gostou do nome nem das três opções. "Só estudo" não serve,
  porque uma prática ou um podcast não marcados também aparecem.
- Sem migração.
