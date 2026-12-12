# 0114. Produção sem tarefas: do estudo à escrita

- **Status:** Proposta
- **Data:** 2026-12-12
- **Relacionadas:** 0010 (coleções), 0013 (sessões e cronômetro), 0019 (Markdown portável),
  0025 (medida do progresso), 0047 (metas por tipo e coleção), 0048 (filtros no celular),
  0054 (rótulos neutros), 0061 (Caderno), 0069 (marcas das anotações), 0078 (desafio em
  dupla), 0090 (minhas publicações), 0103 (cartão do Kanban), 0107 (meta "terminar até")

## Contexto

O público do beta está sendo definido: estudantes de graduação e pós e professores. Essas
pessoas, além de ler, produzem: artigos, a dissertação ou a tese, livros, cursos e aulas. Hoje
isso fica fora do app (ADR 0090: "o critério é consumir conteúdo, não produzir").

O Cotidia não é para ser genérico. Não é Trello nem Notion. Listas de tarefas, quadros,
subtarefas, responsáveis e prazos de outras pessoas trariam muita informação para controlar e
tirariam o foco do hábito.

Duas coisas, porém, ligam a produção ao estudo:

- **O tempo.** Escrever é o mesmo problema que estudar: sentar e dar tempo concentrado, com
  constância, a uma obra grande que avança devagar. O app já tem cronômetro, sessões com
  "parei em", progresso medido, meta semanal, ofensiva e prazo "terminar até".
- **O material.** O que a pessoa escreve nasce do que ela leu. O Caderno (ADR 0061) já guarda
  os trechos, resumos, ideias e dúvidas de cada sessão de estudo, e as coleções já guardam as
  referências com BibTeX. Falta levar esse material até a obra. Um app de foco qualquer só faz
  a primeira parte; a segunda só o Cotidia consegue, porque as anotações já estão nele.

A ADR 0054 deixou os rótulos de status neutros pensando nisso e adiou a decisão para depois do
teste de uso.

## Decisão

O Cotidia acompanha o **tempo dedicado** a uma produção e leva até ela o **material do
estudo**. Não acompanha as etapas da obra.

### A obra e o tempo

1. **A produção é um item.** No "+ Novo", ao lado de "Eu escrevi" (ADR 0090), uma caixa
   **"Estou escrevendo"** nos tipos Artigo, Livro, Capítulo, Tese ou dissertação, Curso e
   Outro. O item entra com registro, como qualquer outro, marcado como produção
   (`Registro.producao`, verdadeiro ou falso). Na página do item, a aba "Estudo" se chama
   "Escrita" e o tempo aparece como "2h escrevendo".
   - **Status:** o mesmo campo `Registro.status`, com os mesmos quatro códigos
     (`quero_estudar`, `estudando`, `pausado`, `concluido`), que desde a ADR 0054 aparecem
     como Quero fazer, Em andamento, Em espera e Concluído. Nenhum código novo, nada migra; a
     API, o MCP e as exportações não mudam. O que separa a obra é só `Registro.producao`.
   - **Kanban:** as mesmas quatro colunas de status, sem colunas de etapa (rascunho, revisão,
     submetido). A obra fica ao lado das leituras, e o cartão dela (ADR 0103) mostra o selo
     "Escrevendo", as horas escrevendo em vez das de estudo, a barra de progresso e a linha
     "Na próxima vez" (item 3). O Kanban da coleção de referências (item 4) mostra, sem nada
     novo, o que falta ler para a obra.
   - **Filtros:** tipo, busca, coleção, tópico e visibilidade continuam como estão. Entra
     uma linha **"Estudando · Escrevendo"**, que filtra por `Registro.producao` e só aparece
     para quem tem ao menos uma obra. No celular, ela fica dentro do "Filtrar ▾", junto com
     tipo, status e visibilidade (ADR 0048). Sem escolha, a Biblioteca mostra tudo.
2. **Progresso com o que já existe.** A medida do item (ADR 0025) serve sem mudança: seções
   para um artigo, capítulos para um livro ou tese, aulas para um curso, páginas quando for o
   caso. O prazo é o "terminar até" (ADR 0107), com o ritmo necessário por semana.
3. **Uma linha para recomeçar, não uma lista.** Ao fechar uma sessão (lançar ou parar o
   cronômetro), um campo opcional **"Na próxima vez, começar por…"** guarda uma linha só
   (`Registro.na_proxima_vez`). Ela aparece no "Continuar" do Início e no topo da página do
   item, e é substituída na sessão seguinte. Não há histórico, caixa de marcar nem segunda
   linha. O nome evita confusão com os "próximos passos" do começo de uso.

### Do estudo à escrita

4. **Referências numa coleção.** A produção aponta para uma coleção (ADR 0010), criada com o
   nome da obra quando a pessoa marca "Estou escrevendo", ou escolhida entre as que já
   existem. A página da produção mostra "Referências (12)", e o BibTeX continua saindo da
   coleção. Ler para a própria obra conta como estudo, como sempre.
5. **Material da obra.** A página da produção ganha a seção **Material**, com a contagem
   ("18 trechos, 7 ideias, 3 dúvidas") e o link para o Caderno já filtrado por essa obra: as
   anotações das sessões dos itens que estão nas referências, mais as das próprias sessões de
   escrita. São as mesmas anotações do Caderno, com os mesmos filtros (Trechos, Ideias,
   Dúvidas); nada é copiado.
6. **"→ obra" no Caderno.** Ao lado do "→ cartão" que já existe, cada trecho, ideia ou dúvida
   de um item que ainda não está nas referências ganha **"→ obra"**. Ele põe o item na
   coleção da obra (com uma escolha, se houver mais de uma produção em andamento), e as
   anotações dele passam a contar no Material. O vínculo é sempre pelo item, não por
   anotação: não há modelo novo para ligar linhas de nota a obras.
7. **Levar para onde se escreve.** "Baixar material" gera um `.md` (ADR 0019) com as
   anotações agrupadas por referência, cada grupo com a citação, e o `.bib` da coleção no
   mesmo pacote. Abre no Overleaf, no Word, no Obsidian ou no editor que a pessoa usar. O
   Cotidia não tem editor de texto da obra.

### O resto

8. **Ao concluir, vira publicação.** Marcar a produção como concluída liga a pessoa como autora
   do item (o mecanismo da ADR 0090) e ele passa a aparecer em "Publicações" no perfil. Até
   lá a produção segue a visibilidade do registro, privada por padrão. As anotações continuam
   sempre privadas (ADR 0105).
9. **O que conta e o que não conta.** O tempo escrevendo entra na constância, na ofensiva, na
   meta semanal geral e no calendário, porque é tempo concentrado. Produções não entram nas
   metas por tipo ("ler 12 livros"), nos números de itens concluídos do ano nem nas
   indicações a amigos. Na aba Progresso, quando houver produção, uma linha a mais diz
   "das quais 6h escrevendo".
10. **Fora, de propósito:** listas de tarefas, subtarefas, quadros, etiquetas de etapa,
    coautores com tarefas, prazos de outras pessoas, lembretes por etapa, editor de texto e
    revisão de rascunhos. Quem precisa disso usa outra ferramenta ao lado.
11. **Liberação.** Tudo atrás de um novo recurso `producao` em `RECURSOS`, desligado por
    padrão. Liga-se primeiro para duas ou três pessoas do beta (professores e
    pós-graduandos); o vocabulário e o item 9 se revisam depois desse teste.

**Critério para o que vier depois.** Um pedido ligado a produção entra se ajuda a pessoa a
sentar e dar tempo concentrado a uma obra, ou se leva até a obra o que ela já estudou. Se só
serve para controlar o estado de muitas coisas, fica fora.

## Consequências

- Positivas: professores e pós-graduandos têm um motivo diário para abrir o app, e a escrita
  ganha o mesmo apoio que a leitura (ritmo, prazo, constância). O Caderno passa a ter um
  destino: o que se anota estudando volta na hora de escrever, o que reforça o hábito de
  anotar. Nenhuma tela nova de gestão; a obra concluída alimenta o perfil sozinha. Para quem
  não liga o recurso, nada muda.
- Negativas: o registro deixa de ser só estudo; estatísticas, metas por tipo e exportações
  precisam ignorar produções em cada lugar listado no item 9, e é fácil esquecer um. Isso pede
  testes em cada contagem. O vínculo pelo item traz todas as anotações de uma referência,
  inclusive as que não servem à obra; os filtros do Caderno amenizam, e escolher anotação por
  anotação fica para depois, se o teste pedir. O vocabulário ("Estudo", "dias com estudo")
  fica misto enquanto o teste não termina.
- Mudam no modelo: `Registro.producao` (booleano), `Registro.na_proxima_vez` (texto curto) e
  o vínculo opcional da produção com uma coleção. O Caderno ganha um filtro por obra, ao lado
  do filtro por item que já existe. Nenhum dado existente migra.
- O ponto da ADR 0090 que deixava a escrita fora do Cotidia passa a ser substituído por esta
  ADR, se ela for aceita. O critério acima entra em `docs/ux/criterios-e-principios.md`.

## Próximos passos possíveis, sem decisão

- **Escrever junto.** O desafio em dupla (ADR 0078) valendo também para dias de escrita, por
  exemplo entre orientador e orientando. Avaliar depois do teste com o beta.
- **Orientador acompanhar a constância do orientando.** Ajudaria muito, mas só com
  consentimento explícito do orientando e mexe em privacidade; precisa de ADR própria.
- **Partes da obra.** Capítulos ou aulas com nome, cada um com tempo e marca de feito, sem
  outros estados. Só se o teste mostrar que a medida em números não basta, porque é o
  caminho que mais se aproxima de uma lista de tarefas.

## Alternativas consideradas

- **Lista de tarefas por produção:** é o caminho para Trello e Notion. Cada tarefa é mais uma
  coisa a manter em dia, e a tela da obra viraria um painel de controle.
- **Quadro com etapas (rascunho, revisão, submetido):** útil para equipes, mas a pessoa já
  sabe em que etapa está; o que falta é tempo, não visão das etapas. Uma linha de "Na próxima
  vez" resolve o recomeço sem criar estados.
- **Só o tempo (versão anterior desta proposta):** custa menos, mas qualquer app de foco faz
  igual, e deixa de usar o que só o Cotidia tem: as anotações do estudo.
- **Ligar cada anotação à obra:** mais preciso que o vínculo pelo item, mas pede um modelo
  novo e uma decisão a cada linha anotada. Fica para depois, se o vínculo pelo item não
  bastar.
- **Editor da obra dentro do app:** concorreria com Overleaf, Word e Google Docs, que as
  pessoas já usam, e tornaria o app pesado. Exportar o material resolve a passagem.
- **Produção como um tipo novo de item:** misturaria "o que é" com "o que faço com isso". Um
  artigo pode ser lido por uns e escrito por outros; a marca no registro respeita isso.
- **Manter a produção fora (ADR 0090 como está):** é o mais simples, mas deixa de fora metade
  do dia do público que se quer atender.
