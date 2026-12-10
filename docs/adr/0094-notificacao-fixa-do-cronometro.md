# 0094. Notificação fixa do cronômetro no Android, com Pausar e Parar

- Status: Aceita
- Data: 2026-12-10
- Relacionadas: 0093 (avisos por Web Push), 0013 (cronômetro)

## Contexto e problema

Com os avisos da ADR 0093, o celular avisa o fim do bloco e as sessões esquecidas. Mas,
fora do app, não se vê que o cronômetro está ligado, nem dá para pausar ou parar sem
abrir o Cotidia. Apps nativos mostram uma notificação fixa com contagem e botões.

## Opções consideradas

1. **Painel de mídia (Media Session), como o do Spotify.** Só aparece enquanto um áudio
   toca. Seria preciso um áudio mudo em loop, que tomaria o áudio do aparelho (pausaria o
   podcast da pessoa) e gastaria bateria. Descartada.
2. **Notificação com contagem regressiva.** O cronômetro nativo das notificações do Android
   não existe para sites, e o campo `timestamp` só mostra "há N min". Descartada.
3. **Notificação silenciosa com o estado em horário fixo e dois botões (escolhida).**

## Decisão

- **Só no Android**, com os avisos ligados no aparelho. No iPhone não há botões em
  notificações de sites, e no computador ela apareceria a cada troca de aba.
- **Quando aparece:** ao sair do app (página escondida) com o cronômetro ligado; ao voltar,
  fecha. Não aparece no painel de "Parar" (encerrando), que pede confirmação no app.
- **Conteúdo** (`avisos.notificacao_fixa`), com horário fixo no lugar de contagem:
  | Estado | Título | Botões |
  |---|---|---|
  | Foco rodando | "Foco até 10:25" | Pausar · Parar e salvar |
  | Bloco concluído | "Bloco 1 concluído" | Pausa de 5 min · Parar e salvar |
  | Pausa do foco | "Pausa até 10:30" / "A pausa acabou" | Próximo bloco · Parar e salvar |
  | Rodando, fora do foco | "Estudando *Título*" (Android mostra "há N min") | Pausar · Parar e salvar |
  | Pausado | "Cronômetro pausado" | Continuar · Parar e salvar |
- **Mesma etiqueta dos avisos** (`cronometro`): o "Bloco concluído" e os outros avisos da
  ADR 0093 tomam o lugar da notificação fixa, sem duplicar.
- **Botões pelo service worker.** Ele não tem o token CSRF, então cada notificação leva um
  token assinado (`django.core.signing`, válido por 12 h) com o usuário e o cronômetro.
  `POST /avisos/acao/` (sem CSRF) confere o token, aplica a ação e devolve a próxima
  notificação, que o service worker mostra no lugar. Token de um cronômetro já encerrado
  não faz nada.
- **"Parar e salvar"** grava a sessão com o tempo medido, sem o painel de confirmação; dá
  para corrigir depois em Progresso. A notificação vira "Sessão de 40 min salva em…".
- Páginas abertas recarregam ao voltar à tela quando um botão mudou o cronômetro.

## Consequências

- Fora do app, a sessão fica visível e controlável no Android sem abrir o Cotidia.
- Sem contagem ao vivo: o horário de fim ("até 10:25") faz esse papel.
- A notificação pode ser arrastada para fora (o Android não deixa sites fixarem de vez);
  ela volta na próxima saída do app.
- Quem obtiver o token de uma notificação consegue pausar ou parar aquele cronômetro por
  até 12 h, e só ele. Não dá acesso a nenhum dado.
- Os botões não funcionam sem rede: aparece "Sem conexão: abra o Cotidia para continuar".
