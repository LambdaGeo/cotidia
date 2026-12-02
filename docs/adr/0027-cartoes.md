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

## Adendo: muitos cartões (2026-12-02)

Com centenas de cartões, a lista virava uma rolagem sem fim, e "Revisar (300)" virava uma maratona. Três ajustes:

- **Lista compacta.** Fechado, o cartão ocupa uma linha, com a frente e, ao lado, de onde veio (cerca de 12 por tela no celular). Tocar abre o cartão inteiro, com o editar. Cartões sem resposta não fecham.
- **50 por vez.** A página Cartões mostra os 50 mais recentes, com "Mostrar mais" (`?n=100`, `?n=150`…). Funciona sem JavaScript e volta para o ponto onde a lista parou.
- **Rodadas de 20.** A revisão pega 20 cartões, primeiro os nunca revisados e depois os vistos há mais tempo, e no fim oferece "Mais 20". Para isso o cartão ganhou `revisado_em`, gravado a cada resposta (POST `cartoes/revisados/`, só nos cartões da própria pessoa). Ainda não é repetição espaçada: "sabia" e "não sabia" não mudam a ordem, e a repetição espaçada continua sendo do Anki.

## Adendo: repetição espaçada simples (2026-12-02)

A revisão passou a usar **caixas de Leitner**. Cada cartão guarda uma `caixa` (acertos seguidos) e uma `proxima_revisao`:

- "Sabia" sobe uma caixa, e o cartão volta em 1, 3, 7, 16, 35 e depois 60 dias.
- "Não sabia" volta à caixa 0, e o cartão vence hoje.
- Só a primeira resposta de cada cartão na rodada conta. Repetir os errados é treino.

Uma rodada pega até 20 dos que vencem hoje: primeiro os atrasados, do mais atrasado ao menos, e depois os nunca revisados. No fim, "Próxima rodada" aparece se ainda houver cartões. Sem nada vencendo, a página diz "Em dia ✓" com a data do próximo e oferece "Revisar mesmo assim" (`?todos=1`). O botão da lista mostra "Revisar (N para hoje)".

Preferimos Leitner ao SM-2 (Anki) porque é previsível, cabe em duas colunas e não pede notas de 0 a 5. O backup leva a caixa e a data, e quem quiser o algoritmo do Anki continua exportando para lá. Isto substitui a ordem por `revisado_em` do adendo anterior; `revisado_em` continua sendo gravado.

## Adendo: cartões a partir de outros apps e sites (2026-12-02)

No Anki, dá para selecionar um texto no Gemini e mandar para um cartão. Aqui isso funciona de dois jeitos, e os dois abrem `/cartoes/novo/` já preenchido:

- **Android:** o manifesto do PWA declara um `share_target` (GET, com `title`, `text` e `url`). Com o app instalado, *Compartilhar* → Academic Tracker. O iOS não oferece isso para apps web.
- **Computador:** o favorito (bookmarklet) "＋ Cartão", oferecido na página Cartões, abre uma janelinha com a seleção da página. Depois de guardar, a janela mostra "Cartão guardado ✓" e fecha sozinha.

Como o texto é preenchido:

- até 200 caracteres, o texto vira a frente;
- mais que isso, vai para o exemplo e a pessoa escreve a frente;
- o endereço vira a referência, só com o domínio (`gemini.google.com`); um link que vem no fim do texto, como alguns apps mandam, também conta;
- "De onde veio" lembra o último item usado.

Nada é salvo sem a pessoa tocar em Guardar.
