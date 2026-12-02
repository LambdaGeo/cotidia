# 0027. Cartões: o que se aprendeu, curto e revisável

- **Status:** Aceita
- **Data:** 2026-11-29
- **Relacionadas:** 0018 (JSON), 0024

## Contexto

O Academic Tracker registra *com o que* se estuda (itens, sessões, progresso), mas não *o que* se aprendeu. Estudando inglês (Duolingo, Busuu, conversas com IA), o que importa guardar são expressões, cada uma com significado e exemplo; lendo artigos e livros, são trechos marcados e definições. As notas do registro (Markdown livre) não servem para isso: são muitas entradas curtas, que se quer buscar, filtrar e revisar.

## Decisão

- **Um recurso geral, não um módulo de idiomas.** `Cartao`: frente (a expressão, o termo, o trecho), verso (significado ou comentário), exemplo, referência (página, minuto, lição) e tópicos. Pode estar ligado a um registro (de onde veio) ou solto.
- **Privado sempre**, da pessoa. Compartilhar cartões fica para depois, se fizer sentido.
- **Sem duplicar:** a mesma frente (ignorando maiúsculas e espaços) para a mesma pessoa não cria outro cartão; o app avisa e mostra o existente.
- **Onde aparecem:** uma página *Cartões* no menu principal (busca, filtro por item e tópico, cadastro rápido) e uma seção na página de cada item.
- **IA pelo MCP:** `guardar_cartao` (no meio de uma conversa: "guarda essa expressão") e `buscar_cartoes`.
- **Modo de revisão simples, no app:** um cartão por vez, em ordem aleatória; toca para virar (frente e verso), responde "sabia" ou "não sabia" e, no fim, revê só os que errou. Pode mostrar o significado primeiro (para treinar a produção: português → inglês). Funciona com os filtros (por tópico ou item) e não grava nada: é para estudar no ônibus, não um sistema de agendamento.
- **Repetição espaçada fica com o Anki**, que já faz repetição espaçada muito bem: exportação em texto separado por tabulação, com cabeçalho que o Anki entende (frente, verso com exemplo e origem, etiquetas). Revisão própria só se fizer falta.
- Exportação/importação JSON (0018) leva os cartões.

## Consequências

- O mesmo recurso serve para inglês, para trechos de livros (com a página) e para conceitos de uma disciplina.
- Sem revisão dentro do app, quem quer repetição espaçada precisa do Anki.

## Alternativas consideradas

- **Módulo específico de idiomas** (vocabulário, nível, idioma): mais rico para inglês, mas não serviria para leitura acadêmica.
- **Usar as notas do registro:** sem busca nem revisão por entrada.
- **Revisão espaçada própria:** reimplementaria o Anki; pode vir depois.

## Adendo: listas mostram só a frente (2026-12-02)

Na aba Cartões do item e na página Cartões, a resposta aparecia junto com a frente, e quem rolava a lista lia a resposta antes de tentar lembrar. Agora as listas começam só com a frente, com "· tocar para ver"; o toque (ou Enter) revela aquele cartão, como no Anki. O botão "mostrar respostas / esconder respostas" muda a lista inteira, e a escolha fica salva no `localStorage` deste navegador, aplicada já no `<head>` para a resposta não aparecer por um instante. Sem JavaScript, tudo aparece como antes. A revisão (flashcards) continua igual.
