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
