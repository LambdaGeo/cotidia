# 0133. Uso sem rede: fila da revisão e cópia das páginas lidas

- **Status:** Proposta
- **Data:** 2026-12-25
- **Relacionadas:** 0026 (PWA), 0027 (cartões), 0117 (CSP), 0123 (prazo do login), 0131 (revisão como hábito)

## Contexto

O Cotidia monta as páginas no servidor e o service worker (ADR 0026) só guardava a página "Sem
conexão". Sem rede (ou fora do Tailscale), nada abria. Pior: na tela Revisar, cada resposta ia
num POST cujo erro era ignorado. Com a rede caindo no meio da rodada, ou com o login vencido (o
POST era redirecionado para a página de entrar, que o navegador lia como "deu certo"), a resposta
e o tempo da rodada sumiam sem aviso.

Três níveis foram considerados: (1) ler o que já abriu; (2) revisar cartões e contar o tempo sem
rede; (3) tudo sem rede (cadastrar, anotar, editar). O 3 seria quase reescrever a interface.
Ficaram o 1 e o 2.

## Decisão

1. **Fila no aparelho** (`static/tracker/fila.js`). As respostas da revisão e o tempo da rodada
   entram numa fila no `localStorage` e vão ao servidor quando dá: na hora, ao abrir qualquer
   página com rede, quando a rede volta e quando o app volta à tela. Sem Background Sync (só o
   Chrome tem), para funcionar igual no iPhone. Cada item guarda só números (id do cartão, sabia
   ou não, segundos), a marca da conta, a hora em que aconteceu (`quando_ms`) e um identificador.
   Itens com mais de 7 dias saem.
2. **Os envios aguentam atraso e repetição.**
   - `/cartoes/responder/` agenda a partir do dia da resposta. Uma resposta mais velha que o
     último registro do cartão (`revisado_em`) é ignorada: vale a última resposta dada, não a
     última que chegou (dois aparelhos), e a mesma resposta reenviada não sobe duas caixas.
   - `/cartoes/revisar/tempo/` põe o tempo no dia da rodada e guarda o identificador do envio
     (`EnvioRevisao`, migração 0062; apagado depois de 30 dias), para não contar duas vezes. Num
     envio com mais de 10 minutos de atraso, não confere o cronômetro (o de agora não diz nada
     sobre aquela hora).
   - Hora no futuro (relógio adiantado) vira agora; mais velha que 7 dias é ignorada.
   - Sem login, as duas rotas respondem 401 em JSON. A fila só tira um item com resposta JSON
     de sucesso (ou 400/404, cartão apagado); 401, 403 (token velho), erro do servidor ou HTML
     deixam o item esperando. O token CSRF vem da página aberta no momento do envio.
3. **Marca da conta.** Toda página HTML de quem entrou leva `X-Cotidia-Conta` e
   `<meta name="cotidia-conta">`: um resumo (HMAC) que não revela o usuário. A fila só envia
   itens da mesma conta; num aparelho compartilhado, as respostas de outra pessoa ficam paradas
   até ela entrar de novo (ou saem com 7 dias).
4. **Cópia das páginas de leitura.** As views marcadas com `@guardar_offline` (Início,
   Biblioteca, página do item, Coleções, Caderno, Cartões, Revisar, Progresso) levam
   `X-Cotidia-Guardar: 1`. O service worker busca sempre na rede primeiro e guarda uma cópia
   dessas; sem rede, mostra a cópia com o aviso "Sem conexão. Esta é a cópia de hoje, 14:20" e os
   formulários de salvar desligados. Formulários, Conta, Backup, exportações e páginas de outras
   pessoas nunca são guardados. Limites: 30 páginas, e a cópia vale o menor entre 7 dias e o
   prazo do login. Os estáticos (CSS, ícones, fila.js) ficam guardados também.
5. **As cópias são da conta.** O service worker apaga as cópias quando chega uma página de
   outra conta ou de quem não entrou (saiu, login vencido) e quando a página de sair pede. Não
   usa `Clear-Site-Data: "storage"`, que apagaria também a assinatura dos avisos do cronômetro.
   Ao sair com respostas na fila, o app tenta mandar e, se não der, pergunta.
6. **Revisar sem rede.** Aberta da cópia, a tela tira os cartões já acertados depois da cópia
   (registro local de 2 dias) e os que esperam na fila; a linha "N respostas guardadas neste
   aparelho" mostra o que falta mandar.
7. **Desligável.** `AT_OFFLINE=0` desliga as cópias (o service worker apaga as que existiam). No
   servidor da turma, com computadores de laboratório, fica desligado. A fila funciona dos dois
   jeitos.

## Consequências

- Respostas e tempo da revisão não se perdem mais por rede instável ou login vencido.
- Notas e anotações das páginas lidas passam a ficar no armazenamento do navegador do aparelho,
  sem criptografia própria, até 7 dias ou até sair. É o preço da leitura sem rede.
- Imagens de capa (`/midia/`) não são guardadas: na cópia aparecem sem capa.
- A revisão sem rede só tem os cartões da última rodada aberta (até 20). Baixar mais para uma
  viagem fica para depois, se fizer falta.
- Um relógio muito errado num aparelho pode decidir qual resposta vale entre dois aparelhos; o
  limite de 7 dias segura os casos grosseiros.
