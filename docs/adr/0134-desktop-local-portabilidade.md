# 0134. Desktop local e portabilidade explícita

Data: 2026-12-30. Substitui a sincronização de banco da ADR 0023; mantém o espelho
Obsidian opcional, que não é sincronização bidirecional.

## Decisão

O Django continua com os modos web (servidor, contas, SQLite ou PostgreSQL) e desktop
(uso pessoal offline, SQLite, loopback e segredo de janela). O desktop não lê nem
grava a cópia do banco sincronizado ao abrir, durante o uso ou ao encerrar.
O banco local é a fonte principal. A trava local do sistema operacional impede duas
instâncias do lançador no mesmo diretório. O modo desktop ignora AT_BANCO_URL e
AT_MIDIA do ambiente do servidor, usando banco e mídia locais.

A portabilidade pessoal usa a exportação e importação explícitas de Conta, compartilhadas
pelos dois modos. O JSON importa por acréscimo; não é uma substituição integral nem
mesclagem de conflitos. O destino da exportação é escolhido pelo usuário. Backups
diários de segurança JSON e SQLite ficam em backups/ na pasta de dados local; 30 de
cada. Mídia permanece em midia/ (deve ser preservada separadamente nesta fase).
Os backups operacionais do servidor não mudam.

## Transição

A configuração antiga é mantida como referência de recuperação, não como destino.
O app usa o banco local existente e avisa. Se não houver banco local, não inicia um
banco vazio automaticamente quando houver pasta legada configurada. Fechar todas
as instalações antigas antes de recuperar. Com --recuperar-pasta-antiga, o lançador
verifica a trava legada, guarda o banco local em recuperacao/, valida uma cópia SQLite
da versão antiga e a coloca no diretório local. A pasta antiga nunca é apagada.
Com --manter-local, confirma-se a opção local. Não há resolução automática de conflitos;
a mídia local não é substituída (a sincronização antiga copiava apenas o banco).

## Limites

Esta etapa não cria o ZIP portátil com capas, nem implementa os demais recursos Android.
Esses itens permanecem no plano de evolução. O espelho Markdown continua opcional por
compatibilidade, separado da persistência.
