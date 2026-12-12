# 0112. Avisos de indicação e retorno a quem indicou

- **Status:** Aceita
- **Data:** 2026-12-12
- **Relacionadas:** 0093 (avisos do cronômetro por push), 0094 (notificação fixa), 0111 (indicar um item a um amigo; esta ADR muda o item 5)

## Contexto

Na ADR 0111 a indicação só aparecia quando o amigo abria o app, e quem indicava nunca sabia da
resposta. Sergio pediu duas coisas: um aviso no celular para quem recebe, e um retorno para quem
indicou, só quando o amigo aceita.

Os avisos por push (ADR 0093) ainda tinham dois riscos abertos: o servidor aceitava qualquer
endereço https como destino do push (SSRF), e qualquer conta que soubesse o endereço de um
aparelho podia tomá-lo para si. Com mais tipos de aviso, os dois pesam mais.

## Decisão

1. **Aviso para quem recebe.** "Sérgio indicou um item", com o título; tocar abre Amigos, nas
   indicações. Várias indicações da mesma pessoa viram um aviso só ("Bruno indicou 2 itens").
   Quem deixou de seguir quem indicou não recebe aviso.
2. **Retorno a quem indicou, só quando o amigo quer estudar.** Push "Ana quis estudar sua
   indicação" e, no app, uma linha em "Com amigos" no Início (e em Amigos, nas indicações):
   "Ana quis estudar *título*, que você indicou", com "Ok". A linha conta no selo de Amigos e
   some com o "Ok" ou em 7 dias. Dispensar nunca avisa ninguém.
3. **O cartão avisa antes:** "Se você quiser estudar, Sérgio fica sabendo. Se dispensar, não."
   A tela de indicar também diz isso a quem indica.
4. **Envio pelo laço** que já manda os avisos do cronômetro: indicar não espera a rede. Só entram
   indicações e respostas das últimas 24 horas, para que ativar os avisos depois não despeje as
   antigas. Indicações que já existiam antes desta ADR ficam marcadas como avisadas.
5. **Silêncio das 22h às 7h** (hora local) para indicações; as da noite saem às 7h. O
   cronômetro não tem silêncio: o aviso dele é sobre algo que a pessoa começou.
6. **Minha conta:** a seção vira "Avisos no aparelho", com duas opções, Cronômetro e Indicações,
   as duas ligadas por padrão. Valem para todos os aparelhos da pessoa.
7. **Riscos do push:**
   - o endereço do push precisa ser de um serviço conhecido (Google, Apple, Mozilla, Microsoft),
     em https, na porta padrão; assinaturas antigas com outro endereço deixam de receber;
   - um aparelho já cadastrado só passa para outra conta se vier com as mesmas chaves (o mesmo
     navegador, com outra pessoa logada).

## Consequências

- Migração 0052: `Indicacao.avisada_em`, `retorno_avisado_em` e `retorno_visto`;
  `Perfil.avisar_cronometro` e `avisar_indicacoes`.
- `avisos.enviar_indicacoes` roda a cada volta do laço; `avisos.enviar` aceita etiqueta e
  endereço, e cada remetente tem a sua etiqueta, para um aviso não substituir o de outra pessoa.
- Rota nova: `POST /avisos/escolhas/` e `POST /indicacoes/<id>/visto/`.
- Um navegador que use outro serviço de push precisa entrar na lista `SERVICOS_PUSH`.
- Continua sem limite de aparelhos por conta.
