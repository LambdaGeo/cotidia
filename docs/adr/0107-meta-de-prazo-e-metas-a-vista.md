# 0107. Meta "terminar até" e metas à vista no item

- **Status:** Aceita
- **Data:** 2026-12-11
- **Relacionadas:** 0024 (progresso dentro do item), 0037 (meta do hábito), 0047 (metas por tipo e coleção), 0053 (previsão de término), 0060 (meta no fim da aba), 0106 (porcentagem)

## Contexto

Um curso medido em porcentagem (Busuu, 49%) parecia não ter meta. A meta do hábito (dias por
semana, ADR 0037) já valia para qualquer tipo, mas só aparecia na página em práticas ou em
itens que já tinham meta; nos outros, ficava no menu ⋯, em "Meta do hábito…", e quase ninguém
a achava.

Além disso, para um item com progresso medido nenhum tipo tinha a meta mais natural: **um
prazo**. O app só estimava o fim pelo ritmo (ADR 0053), e só depois de três sessões com
"parei em".

## Decisão

1. **Metas à vista.** Em todo item que não está concluído, a aba Estudo mostra "definir meta do
   hábito" logo abaixo dos números, para qualquer tipo. A entrada "Meta do hábito…" sai do menu
   ⋯, e o formulário escondido no fim da aba deixa de existir.
2. **Meta "terminar até".** Novo campo `Registro.terminar_ate` (data, opcional). Aparece como
   "definir prazo" em itens com progresso medido e ainda não concluídos (ou que já têm prazo).
   Com prazo, a página mostra, abaixo da previsão:
   - "Para terminar até 31/01: uns **7% por semana**", com o que falta dividido pelas semanas
     até o prazo, arredondado para cima, na unidade do item (%, páginas, aulas…);
   - por dia, quando faltam menos de duas semanas;
   - "No ritmo de agora, você chega" ou "passa do prazo", quando há ritmo medido (ADR 0053);
     o ritmo necessário fica em vermelho quando passa;
   - "O prazo era 31/01. Que tal marcar uma nova data?", depois que o prazo passa.
3. Prazo no passado é recusado ao salvar. Concluir o item esconde o prazo (o campo continua
   guardado). A exportação e a importação levam o prazo.

Minutos por semana para um item foram cogitados e deixados de fora: a meta de minutos por tipo
(ADR 0047) já cobre "X minutos de cursos por semana".

## Consequências

- Migração `0050_meta_de_prazo` (campo novo, nulo).
- O cálculo fica em `estudo.prazo()`, ao lado de `estudo.previsao()`.
- O prazo ainda não aparece na Biblioteca, no Início nem em Progresso. Se fizer falta, o
  próximo passo é avisar no Início quando um prazo estiver perto e o ritmo não der.
- Atualização (ADR 0129): o prazo passou a ser editado em Detalhes → "Datas e prazo", para
  qualquer item, e entra nos Prazos do Início. No Estudo fica o atalho "definir prazo".
