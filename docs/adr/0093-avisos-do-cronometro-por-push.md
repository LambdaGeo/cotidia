# 0093. Avisos do cronômetro por Web Push, calculados pelo servidor

- Status: Aceita
- Data: 2026-12-10
- Relacionadas: 0013 (sessões e cronômetro), 0026 (PWA), 0023 (backup diário)

## Contexto e problema

O cronômetro avisa o fim do bloco de foco e da pausa com bipe e vibração, mas pelo
JavaScript da página. Com a tela apagada ou o app em segundo plano, o celular congela a
página e o aviso só aparece quando a pessoa volta. O aviso de cronômetro esquecido (2 h
ligado) também só aparece dentro do app. Resultado: blocos que passam do tempo e sessões
esquecidas ligadas ou paradas sem salvar.

## Opções consideradas

1. **Notificação local agendada pelo service worker** (Notification Triggers). Não existe
   em nenhum navegador estável. Descartada.
2. **Fila de tarefas (Celery, RQ) com um push agendado por sessão.** Exige Redis e um
   worker a mais no Docker Compose, e cada pausa, retomada ou parada teria que cancelar e
   reagendar a tarefa. Descartada.
3. **Web Push com um laço no servidor que calcula os avisos pelo estado (escolhida).**

## Decisão

- **Web Push padrão** (VAPID, `pywebpush`). Chaves em `AT_VAPID_PUBLICA`,
  `AT_VAPID_PRIVADA` e `AT_VAPID_CONTATO`; `python manage.py gerar_vapid` cria as duas
  primeiras. Sem as três, o recurso `avisos` fica desligado e nada aparece. No app desktop,
  sempre desligado.
- **Um aparelho = uma `Assinatura`** (endpoint e chaves). O aviso vai para todos os
  aparelhos da pessoa, com a mesma etiqueta (`cronometro`), para um substituir o outro na
  bandeja. Respostas 404 e 410 apagam a assinatura.
- **Sem fila e sem agendamento.** Um laço roda ao lado do backup diário, no ciclo de vida
  do ASGI (`config/asgi.py`), a cada 15 s. Ele olha os cronômetros de quem tem aparelho
  e decide, só por `inicio`, `pausado_em` e `foco_minutos`, se um aviso é devido
  (`tracker/avisos.py`, `aviso_devido`). A chave do aviso enviado (`bloco:50`,
  `pausa:50`, `esquecido`, `parado:<hora da pausa>`) fica em `Cronometro.avisos_enviados`,
  gravada com uma atualização condicional para não sair duas vezes, mesmo com mais de um
  processo.
- **Pausar, continuar, parar e descartar não fazem nada de especial:** mudam o estado, e
  o aviso deixa de ser devido ou passa a ser outro. "Parar" no modo foco marca a pausa como
  avisada, porque não é uma pausa de verdade.
- **Os quatro avisos:**
  | Quando | Título |
  |---|---|
  | Fim do bloco de foco | "Bloco 2 concluído" |
  | Fim da pausa de 5 min | "A pausa acabou" |
  | 2 h ligado fora do foco | "Ainda estudando?" |
  | 30 min pausado (ou em "Parar") sem salvar | "Sessão ainda não salva" |
  Fim de bloco ou de pausa com mais de 10 min de atraso (servidor fora do ar) não é
  enviado. O push vive 10 min no serviço de push (TTL) se o aparelho estiver sem rede.
- **Toda mensagem mostra uma notificação.** O Safari do iPhone cancela a assinatura de
  quem recebe push sem mostrar nada. Com o app aberto, a página fecha o aviso da bandeja.
  Tocar no aviso abre o Cotidia (ou traz para a frente o que já está aberto e o recarrega).
- **Como ativar:** um convite discreto na barra do cronômetro ("Quer um aviso quando o
  bloco acabar, mesmo com a tela apagada? Ativar avisos · Agora não"), só onde o
  navegador aceita push e a pessoa ainda não decidiu; e a seção **Avisos do cronômetro**
  em Conta, com ativar, desativar e enviar um aviso de teste. O pedido de permissão só
  sai de um toque (exigência do iPhone).

## Consequências

- Funciona no Android (Chrome, Firefox, Edge) e no computador. No iPhone e iPad, só com
  o Cotidia adicionado à tela de início, no iOS 16.4 ou mais novo; fora disso, Conta
  explica como instalar.
- Precisa de HTTPS (o Tailscale dá) e de saída da VM para os serviços de push (Google,
  Apple, Mozilla). O celular recebe o aviso mesmo sem o Tailscale ligado; para abrir o app
  ao tocar, precisa dele.
- O conteúdo vai cifrado de ponta a ponta, mas o título do item aparece na tela de
  bloqueio.
- O aviso pode chegar até ~15 s depois do momento exato, mais o tempo de entrega.
- Trocar a chave privada desliga os avisos em todos os aparelhos até cada um ativar de novo.
- Nova dependência: `pywebpush` (traz `cryptography`, `py-vapid`, `http-ece`, `requests`).
- Botões dentro da notificação ("Pausa de 5 min", "Parar") ficam para depois: exigiriam
  ações autenticadas a partir do service worker.
