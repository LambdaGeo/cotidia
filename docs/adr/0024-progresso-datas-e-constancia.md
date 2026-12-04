# 0024. Progresso dentro do item, datas de início e fim, meta anual e calendário de constância

- **Status:** Aceita
- **Data:** 2026-11-29
- **Relacionadas:** 0012 (ofensiva), 0013 (sessões), 0018

## Contexto

Comparando com apps de leitura (Goodreads, StoryGraph, Bookly) e de hábitos (Loop, Duolingo), três recursos baratos faltavam e conversam com o que já existe (sessões, meta semanal, ofensiva): saber quanto falta num item, saber quando ele começou e terminou (e quanto se concluiu no ano), e ver a constância ao longo dos meses. Lembretes, pontos/níveis, releitura com histórico e "humor do livro" ficaram de fora: caros, ou sem sentido para estudo.

## Decisão

- **Progresso no registro, não no item.** `Registro.posicao` (onde parei) e `Registro.total`. Fica no registro porque é pessoal (edições diferentes de um livro, a parte de um curso que interessa). A **unidade depende do tipo**: páginas (livro, capítulo, artigo, tese, dissertação), aulas (curso), minutos (vídeo, palestra, podcast), seções (documentação), partes (demais).
- **A sessão pode registrar onde parei** (`Sessao.posicao`, opcional), no formulário, no cronômetro e no MCP; isso atualiza o registro e guarda o histórico.
- **Previsão de término** só quando há base: posição > 0 e pelo menos 2 dias desde o início. Duas estimativas: tempo (minutos registrados ÷ unidades avançadas × restante) e dias (ritmo de unidades por dia desde o início). São aproximações; a tela diz "no seu ritmo".
- **Datas automáticas.** `iniciado_em` é preenchida ao passar para *Estudando* ou na primeira sessão; `concluido_em`, ao passar para *Concluído* (e a posição vai ao total). Reabrir um concluído limpa `concluido_em`. Ambas podem ser corrigidas à mão. Registrar sessão num item em *Quero estudar* o passa para *Estudando*.
- **Meta anual** (`MetaAnual`: ano, quantidade, tipo opcional), como "12 livros em 2027" ou "20 itens de qualquer tipo"; conta registros com `concluido_em` no ano.
- **Ano em números** no Progresso: horas, dias com estudo, maior sequência de dias, concluídos por tipo e tópicos com mais tempo, para o ano escolhido.
- **Calendário de constância**: um quadrado por dia nos últimos 12 meses, com cinco tons de uma só cor conforme os minutos (0, até 30, até 1 h, até 2 h, mais), dica com data e tempo ao passar o mouse, resumo em texto para leitores de tela e modo escuro. Não substitui a ofensiva semanal: mostra o padrão (só fins de semana, pausa em outubro).
- **Dados antigos:** a migração preenche `iniciado_em` com a primeira sessão (ou a criação do registro) para quem já passou de *Quero estudar*, e `concluido_em` com a última atualização dos concluídos.
- Exportação/importação JSON (0018) e MCP levam os campos novos; arquivos antigos continuam válidos.

## Consequências

- O cartão mostra uma barra "120 de 300 páginas" e a previsão; o Progresso ganha calendário, meta do ano e retrospectiva, sem tabelas pesadas novas.
- A previsão é ingênua (ritmo médio desde o início); pausas longas a deixam pessimista.
- Um item concluído antes desta versão tem a data aproximada.

## Alternativas consideradas

- **Total no item (compartilhado):** evitaria redigitar, mas edições e recortes diferem; pode virar sugestão no futuro.
- **Ofensiva diária no lugar da semanal:** rejeitada em 0012; o calendário mostra o diário sem punir.
- **Notificações e lembretes:** dependem de servidor ou de integração com o sistema operacional.

## Adendo (2026-12-04): previsão só com ritmo medido

A previsão dividia o tempo total pela posição e a posição pelos dias desde o início. Isso
erra quando o progresso é digitado de uma vez: no Duolingo, "seção 159 de 180" com 12 min
registrados dava "~3 min de estudo, termina amanhã", quando cada seção leva dias.

Agora o ritmo vem só do avanço **medido entre sessões com "parei em"**: da primeira delas
(ponto de partida) até a posição atual, com os minutos das sessões depois dela. A
estimativa só aparece com pelo menos **3 sessões assim ao longo de 7 dias ou mais**; antes
disso, só "Faltam N". **Prática** nunca ganha estimativa de tempo (ADR 0053).
