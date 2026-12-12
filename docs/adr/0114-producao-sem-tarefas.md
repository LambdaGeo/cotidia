# 0114. Produção sem tarefas: o Cotidia conta o tempo de escrever, não as etapas

- **Status:** Proposta
- **Data:** 2026-12-12
- **Relacionadas:** 0010 (coleções), 0013 (sessões e cronômetro), 0025 (medida do progresso),
  0047 (metas por tipo e coleção), 0054 (rótulos neutros), 0090 (minhas publicações),
  0107 (meta "terminar até")

## Contexto

O público do beta está sendo definido: estudantes de graduação e pós e professores. Essas
pessoas, além de ler, produzem: artigos, a dissertação ou a tese, livros, cursos e aulas. Hoje
isso fica fora do app (ADR 0090: "o critério é consumir conteúdo, não produzir").

O Cotidia não é para ser genérico. Não é Trello nem Notion. Listas de tarefas, quadros,
subtarefas, responsáveis e prazos de outras pessoas trariam muita informação para controlar e
tirariam o foco do hábito.

Mas escrever, para essas pessoas, é o mesmo problema que estudar: sentar e dar tempo
concentrado, com constância, a uma obra grande que avança devagar. O app já tem tudo o que
serve para isso: cronômetro, sessões com "parei em", progresso medido (seções, capítulos,
aulas, páginas), meta semanal, ofensiva, prazo "terminar até" e coleções de referências. A ADR
0054 já deixou os rótulos de status neutros pensando nisso e adiou a decisão para depois do
teste de uso.

## Decisão

O Cotidia acompanha o **tempo dedicado** a uma produção, não as etapas dela.

1. **A produção é um item.** No "+ Novo", ao lado de "Eu escrevi" (ADR 0090), uma caixa
   **"Estou escrevendo"** nos tipos Artigo, Livro, Capítulo, Tese ou dissertação, Curso e
   Outro. O item entra com registro, como qualquer outro, marcado como produção
   (`Registro.producao`, verdadeiro ou falso). Na Biblioteca, aparece com o selo
   "Escrevendo" e um filtro próprio; na página do item, a aba "Estudo" se chama "Escrita" e o
   tempo aparece como "2h escrevendo".
2. **Progresso com o que já existe.** A medida do item (ADR 0025) serve sem mudança: seções
   para um artigo, capítulos para um livro ou tese, aulas para um curso, páginas quando for o
   caso. O prazo é o "terminar até" (ADR 0107), com o ritmo necessário por semana.
3. **Um próximo passo, não uma lista.** Ao fechar uma sessão (lançar ou parar o cronômetro),
   um campo opcional **"Na próxima vez, começar por…"** guarda uma linha só
   (`Registro.na_proxima_vez`). Ela aparece no cartão "Continuar" do Início e no topo da página
   do item, e é substituída na sessão seguinte. Não há histórico de passos, caixa de marcar
   nem segunda linha. O nome evita confusão com os "próximos passos" do começo de uso.
4. **Referências numa coleção.** A produção pode apontar para uma coleção (ADR 0010) com as
   leituras que a sustentam. A página da produção mostra o link "Referências (12)", e o BibTeX
   continua saindo da coleção. Ler para a própria obra conta como estudo, como sempre.
5. **Ao concluir, vira publicação.** Marcar a produção como concluída liga a pessoa como autora
   do item (o mecanismo da ADR 0090) e ele passa a aparecer em "Publicações" no perfil. Até
   lá a produção segue a visibilidade do registro, privada por padrão.
6. **O que conta e o que não conta.** O tempo escrevendo entra na constância, na ofensiva, na
   meta semanal geral e no calendário, porque é tempo concentrado. Produções não entram nas
   metas por tipo ("ler 12 livros"), nos números de itens concluídos do ano nem nas
   indicações a amigos. Na aba Progresso, quando houver produção, uma linha a mais diz
   "das quais 6h escrevendo".
7. **Fora, de propósito:** listas de tarefas, subtarefas, quadros, etiquetas de etapa,
   coautores com tarefas, prazos de outras pessoas e lembretes por etapa. Quem precisa disso
   usa outra ferramenta ao lado.
8. **Liberação.** Tudo atrás de um novo recurso `producao` em `RECURSOS`, desligado por
   padrão. Liga-se primeiro para duas ou três pessoas do beta (professores e pós-graduandos);
   o vocabulário e o item 6 se revisam depois desse teste.

**Critério para o que vier depois.** Um pedido ligado a produção entra se ajuda a pessoa a
sentar e dar tempo concentrado a uma obra. Se só serve para controlar o estado de muitas
coisas, fica fora.

## Consequências

- Positivas: professores e pós-graduandos têm um motivo diário para abrir o app, e a escrita
  ganha o mesmo apoio que a leitura (ritmo, prazo, constância) sem nenhuma tela nova de
  gestão. A obra concluída alimenta o perfil sozinha. Para quem não liga o recurso, nada muda.
- Negativas: o registro deixa de ser só estudo; estatísticas, metas por tipo e exportações
  precisam ignorar produções em cada lugar listado no item 6, e é fácil esquecer um. Isso pede
  testes em cada contagem. O vocabulário ("Estudo", "dias com estudo") fica misto enquanto o
  teste não termina.
- Mudam no modelo: `Registro.producao` (booleano) e `Registro.na_proxima_vez` (texto curto),
  mais o vínculo opcional da produção com uma coleção. Nenhum dado existente migra.
- O ponto de ADR 0090 que deixava a escrita fora do Cotidia passa a ser substituído por esta
  ADR, se ela for aceita. O critério acima entra em `docs/ux/criterios-e-principios.md`.

## Alternativas consideradas

- **Lista de tarefas por produção:** é o caminho para Trello e Notion. Cada tarefa é mais uma
  coisa a manter em dia, e a tela da obra viraria um painel de controle.
- **Quadro com etapas (rascunho, revisão, submetido):** útil para equipes, mas a pessoa já
  sabe em que etapa está; o que falta é tempo, não visão das etapas. Uma linha de "Na próxima
  vez" resolve o recomeço sem criar estados.
- **Produção como um tipo novo de item:** misturaria "o que é" com "o que faço com isso". Um
  artigo pode ser lido por uns e escrito por outros; a marca no registro respeita isso.
- **Manter a produção fora (ADR 0090 como está):** é o mais simples, mas deixa de fora metade
  do dia do público que se quer atender, e o app já tem quase tudo o que essa metade precisa.
- **Integrar com uma ferramenta de tarefas:** traria a complexidade para dentro por outra porta
  e dependeria de contas de terceiros.
