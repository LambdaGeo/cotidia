# 0127. Seção com data: o marco de uma coleção

- **Status:** Aceita
- **Data:** 2026-12-23
- **Relacionadas:** 0010 (seções), 0047 (metas por coleção), 0059 (coleção sem tipo),
  0107 (meta "terminar até" no item), 0114 (produção sem tarefas)

## Contexto

Um plano de estudo longo ("Modelagem em 2027") cabe numa coleção: a descrição diz o que é, as
seções dividem o plano, a meta da semana por coleção (ADR 0047) cuida do ritmo e o Progresso
filtra pela coleção. O que faltava era **quando**: o plano tinha marcos por trimestre num painel
de outro app, longe das sessões que contam para eles. O prazo existe só no item (ADR 0107).

Uma comparação com o painel de planejamento mostrou que o resto do painel (tarefas com data,
bancas, orientações, frentes de pesquisa) é gestão de trabalho e fica fora do Cotidia, como
diz a ADR 0114.

## Decisão

1. **O campo.** `Secao.ate` (data, opcional). A seção com data é um marco: "T1, até 31/03".
2. **Onde pôr.** No "Nova seção" da coleção, um campo "Concluir até (opcional)"; no ⋯ da seção,
   "Concluir a seção até" com **Pôr data** / **Trocar data** e **Tirar data**. Data no passado é
   recusada, como no prazo do item. Criar uma seção com o nome de outra já existente só dá a data
   a ela se ela ainda não tinha.
3. **O que aparece**, numa linha embaixo do cabeçalho da seção:
   - ainda dá tempo: "Até **31/03/2027**, daqui a 14 semanas. Faltam 3" (dias quando faltam
     menos de duas semanas; "hoje", "amanhã");
   - todos os itens concluídos: "Até 31/03/2027: cumprida ✓", em verde, mesmo que a data já
     tenha passado;
   - a data passou e falta item: "Era até 20/12/2026. Que tal marcar uma nova data no ⋯ da
     seção?", só para o dono. Visitante de coleção pública não vê essa linha.
4. **Contagem.** "Faltam" usa a mesma conta do "1/4" do cabeçalho (itens da seção sem os
   arquivados).
5. **Exportações.** O JSON leva `ate` em cada seção; arquivos antigos, sem o campo, continuam
   válidos. O Markdown da coleção põe "*Até dd/mm/aaaa*" embaixo do título da seção.

## Consequências

- Migração `0059_marco_da_secao` (campo novo, nulo); nenhum dado muda.
- Um plano por trimestre vira uma coleção com quatro seções datadas; um guia semanal vira seções
  por semana ou por bloco de semanas.
- Fica de fora, até o uso pedir: aviso no Início quando um marco está perto, o marco no
  Progresso, prazo da coleção inteira (a última seção já faz esse papel), a semana da coleção
  (o que andou e o que parou) e o Caderno filtrado por coleção.

## Alternativas consideradas

- **Prazo na coleção.** Um só prazo não mostra os marcos do caminho.
- **Tarefas ou etapas com data.** Transformariam a coleção num quadro de tarefas, o que a
  ADR 0114 deixa de fora.
- **Marcos como um conceito novo.** A seção já agrupa e já conta concluídos; faltava só a data.

## Adendo: prazos no Início (2026-12-24)

O aviso no Início, deixado de fora acima, entrou como um bloco **recolhido**: quem planeja por
seções com data quer ver os prazos sem abrir cada coleção, mas o Início continua sendo o dia
(ADR 0041). Das três formas comparadas (linha recolhida, o próximo prazo sempre à vista, aparecer
só quando está perto), ficou a linha recolhida.

1. **Quando aparece.** Só para quem tem ao menos uma seção com data que ainda conta: aberta,
   vencida com item faltando, ou cumprida com a data ainda por vir. Sem nenhuma, nada aparece,
   nem estado vazio. Só as coleções do próprio usuário (`colecoes.prazos_do_inicio`).
2. **Fechado** (sempre começa assim): "Prazos · 3 prazos · próximo em 14 semanas · 1 para
   remarcar". Quando o próximo prazo ainda não cumprido está a menos de duas semanas, a linha diz
   qual é: "Unidade 3, até amanhã · faltam 2 · mais 1".
3. **Aberto:** as seções pela data, no máximo 5 ("Mais N nas coleções"), cada uma com a coleção,
   a data, quanto falta e o link para a seção. Cumprida aparece em verde com o ícone até a data
   chegar; depois sai. A data que passou não sobe nem fica vermelha: vai para uma linha discreta
   no fim, "Era até 21/12: Preparação de dezembro. Marcar nova data".
4. **Lugar.** No celular, o último bloco da tela, depois do Continuar (a coluna da direita vem
   antes do Continuar no celular, por isso o `order: 5`); no computador, o fim da coluna da
   direita.
5. **Lembrar.** O aparelho guarda se o bloco ficou aberto (`at-prazos` no localStorage), como o
   tema. Sem JavaScript, abre e fecha normalmente e volta fechado.

Contagem igual à da coleção (itens da seção sem os arquivados). Uma consulta, sem migração. O
prazo de item (ADR 0107) entrou depois, pela ADR 0129.
