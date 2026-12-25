# 0022. Modo desktop: o mesmo código, avisado pelo lançador

- **Status:** Aceita
- **Data:** 2026-11-28
- **Relacionadas:** 0003, 0004, 0013, 0023

## Contexto

Para testar e usar o Academic Tracker no dia a dia, instalar Docker ou Python é uma barreira. Um aplicativo que abre com dois cliques resolve, mas não pode virar um segundo sistema para manter: as regras de negócio, as páginas e o MCP têm de ser os mesmos da versão web. Algumas coisas, porém, não fazem sentido para uma pessoa só no próprio computador (feed, seguir pessoas, cadastro, tela de login), e outras só fazem sentido nele (pasta sincronizada, espelho no Obsidian).

## Decisão

- **O modo é informado, não adivinhado.** O executável desktop tem um ponto de entrada próprio (`desktop/`) que define `AT_MODO=desktop` antes de iniciar o Django. Docker e servidor continuam em modo web (padrão). Detectar pelo endereço ou pelo sistema operacional erraria, por exemplo, com o Docker rodando no notebook.
- **O modo vira uma lista de recursos, num lugar só.** `settings.RECURSOS` diz o que está ligado (`social`, `cadastro`, `login`, `desktop`). O código pergunta "tem social?", nunca "é desktop?". Views de um recurso desligado respondem 404 (decorador `requer_recurso`); o menu esconde os links.
- **Regras de negócio não mudam.** Serviços, coleções, estudo, catálogo, exportação e MCP são os mesmos nos dois modos.
- **Acesso local sem senha, mas não aberto.** O app escuta só em `127.0.0.1`, numa porta fixa (8765, para o MCP não mudar de endereço) ou, se ocupada, numa livre. Qualquer programa da máquina alcança esse endereço, inclusive páginas abertas no navegador; por isso a janela abre com um **segredo gerado a cada execução** (`/desktop/entrar/?s=...`), que inicia a sessão. Pedido sem sessão recebe 403. O MCP continua exigindo token.
- **Uma pessoa só.** O usuário local é o primeiro superusuário do banco ou, num banco novo, um criado com o nome de login do sistema, sem senha utilizável. É superusuário para usar o admin (mesclar autores e veículos).
- **Chave secreta** gerada na primeira execução e guardada na pasta local do app.
- **Janela própria** com pywebview (WebView2 no Windows, WebKit no macOS). Sem pywebview (como no executável Linux), abre o navegador padrão; o menu tem "Encerrar" para fechar o servidor.
- **Empacotamento** com PyInstaller, gerado pelo GitHub Actions para Windows, macOS e Linux. O CI abre cada executável em modo de verificação (`--verificar`), que sobe o servidor, entra com o segredo, confere a resposta e sai.

## Consequências

- Um só código, testado nos dois modos; o custo extra fica no lançador e no empacotamento.
- Executáveis sem assinatura: macOS e Windows pedem autorização na primeira abertura.
- O executável é grande (Python e dependências dentro, dezenas de MB).
- Sem conta e senha, quem usa o computador usa o app, como num editor de texto.

## Alternativas consideradas

- **Detectar o modo automaticamente:** frágil e difícil de testar.
- **Electron/Tauri:** exigiria reescrever a interface ou manter dois empacotamentos; o PyInstaller reaproveita o Django.
- **Login normal também no desktop:** atrito sem ganho para uma pessoa só; o segredo por execução fecha o acesso de outros programas.

## Adendo: build desktop só quando pedido (2026-12-03)

O workflow Desktop rodava a cada push no `main` e guardava os três executáveis (~125 MB) por 14 dias. Num dia com dezenas de pushes, isso acumulou 233 artefatos (~10 GB) e levou a conta a 90% do armazenamento do Actions incluído no plano (0,5 GB/mês, cobrado pela média). Agora ele roda só em **tag `v*`**, que publica a release, ou **à mão** ("Run workflow" na aba Actions). Os artefatos ficam 3 dias, e os de versão continuam nas Releases. Os artefatos antigos foram apagados. O CI de testes não guarda artefatos e segue rodando a cada push.

## Adendo: sem executável de macOS no CI (2026-12-25)

Cada minuto de macOS no GitHub Actions conta como 10 na cota da organização, e o build de macOS era o que mais pesava no workflow Desktop. A matriz passa a ser só Windows e Linux, e a release anexa dois executáveis. O código e o `desktop/academic-tracker.spec` continuam com o caso do macOS: quem usa Mac roda `python -m desktop` a partir do código ou gera o app com o PyInstaller na própria máquina. Volta para o CI se aparecer quem use e a cota permitir.
