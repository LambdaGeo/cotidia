# 0131. Revisão de cartões como hábito, com tempo contado

- **Status:** Proposta
- **Data:** 2026-12-25
- **Relacionadas:** 0027 (cartões), 0037 e 0041 (hábitos e lista de hoje), 0047 (metas), 0053 (prática)

## Contexto

Revisar cartões é um estudo diário, mas não deixava rastro: o tempo não entrava na semana nem
no Progresso, e não dava para ter a revisão como hábito. O app não tem um modelo de hábito: um
hábito é um item com meta do hábito (`Registro.meta_semanal`), e o dia conta como feito quando o
item tem uma sessão. Toda sessão pertence a um item, e muitos cartões não têm item de origem.

Foram consideradas três saídas: (A) uma prática "Revisão de cartões" que recebe as sessões;
(B) sessão sem item, com um campo de atividade e meta própria no perfil; (C) um contador à parte,
fora da semana e da ofensiva. A B mexe em cerca de 18 lugares que contam com o item da sessão
(Progresso, gráfico, exportações, backup, Caderno, desafios); a C não faz da revisão um hábito.

## Decisão

1. **A revisão é uma prática da pessoa.** Na primeira rodada com tempo, o app cria um item
   privado do tipo Prática chamado "Revisão de cartões", em andamento, e guarda a ligação em
   `Perfil.registro_revisao` (migração 0061). Apagar o item só desfaz a ligação; a próxima
   rodada cria outro. Ele aparece na Biblioteca como qualquer prática.
2. **O tempo conta sozinho.** A tela Revisar mede o tempo ativo: do primeiro cartão ao fim da
   rodada, com no máximo 90 s entre dois toques (virar ou responder), parado com a aba escondida
   e na tela de fim. Repetir os errados conta. O navegador manda só o tempo ainda não mandado, no
   fim da rodada e ao sair da página, a partir de 30 s; o servidor arredonda para o minuto (1 no
   mínimo) e limita cada envio a 2 h.
3. **Uma sessão por dia.** As rodadas do dia somam na sessão de hoje da prática. A nota se
   escreve sozinha ("Cartões revisados hoje: 34 (inglês 20, haskell 14).") pelos cartões
   respondidos hoje, com ou sem item de origem; se a pessoa escreveu outra nota, fica a dela.
   Essa nota automática não entra no Diário do Caderno nem em "Hoje você anotou" no Início.
4. **Hábito como os outros.** Com a meta do hábito definida no item, a revisão entra em Hábitos de
   hoje, na faixa da semana, na ofensiva, nas metas e no Progresso sem caso especial. Em Hábitos
   de hoje, o botão de começar leva ao Revisar em vez de ligar o cronômetro. Sem meta, o fim da
   rodada oferece "Fazer disso um hábito", que abre a página do item com a meta aberta.
5. **Sem contar duas vezes.** Com um cronômetro rodando (sem pausa), a revisão não grava tempo à
   parte e a tela avisa.
6. **Fora de onde não faz sentido.** A prática não aparece em Continuar no Início nem como
   "de onde veio" de um cartão.

## Adendo (2026-12-25): o relógio da revisão

Na primeira rodada no servidor, a falta de um cronômetro pareceu falha. A tela Revisar passa a
mostrar um relógio pequeno ao lado de "1 de 20", que corre com o tempo que vai ser gravado: para
depois de 90 s sem toque, com a aba escondida e no fim da rodada. Não tem botão. Com um
cronômetro rodando em outro item, o relógio não aparece, porque o tempo já conta nele.

No mesmo dia, a linha "Revisão de cartões: N min hoje. Fazer disso um hábito" sumia do fim da
rodada quando o tempo já tinha ido antes (ao trocar de app no meio da rodada) e o resto era menor
que 30 s. Agora o fim da rodada sempre pergunta como está o dia (manda 0 s, sem gravar). E,
enquanto a prática não tem meta, o aviso do topo do Revisar mostra o tempo de hoje e o link
"Fazer disso um hábito".

Começar a "Revisão de cartões" pela página do item (ou por qualquer botão de começar) leva à tela
Revisar, sem abrir o cronômetro comum, para não haver dois tempos para a mesma revisão. Um
cronômetro que já estava aberto nesse item não soma com a rodada: enquanto ele corre, a revisão
não grava, e só o tempo dele entra ao parar.

A "Revisão de cartões" é uma prática para dentro do app, e isso vale em todo lugar: a página do
item vira uma página própria ("Prática do Cotidia"), com a explicação de onde vem o tempo,
"Revisar agora", os números, a semana, a meta do hábito, o calendário e o link para corrigir as
sessões. Saem dela o cronômetro, "Lançar uma sessão feita", etapas e progresso, Detalhes
(status, avaliação, Produzindo, visibilidade, datas), as abas Anotações e Cartões, tópicos e o
menu ⋯. Em Hábitos de hoje, a revisão tem só o ▶ (sem "Já fiz hoje"), e ela não aparece na
lista de "Lançar uma sessão". O serviço recusa sessão lançada à mão nesse item; a sessão do dia
ainda pode ser editada em Progresso > Sessões, para corrigir.

Rodada de usabilidade (10 ajustes): num dia sem cartões vencidos, o ▶ do hábito e a página da
prática abrem a revisão adiantada (`?todos=1`, "Revisar adiantado"), que também conta no hábito,
e a linha diz "em dia, dá para adiantar". Enquanto o hábito está por fazer hoje, o número de
cartões vai para a linha dele ("N para hoje") e a linha do Caderno sai; feito o hábito, a linha
do Caderno volta com o que sobrou. O relógio mostra o total do dia (não só a rodada), tem ícone e
fica "pausado" quando a aba some ou depois de 90 s sem tocar. A explicação do tempo aparece uma
vez, com "Entendi" (guardado no navegador), e o aviso de meta no topo saiu: a meta se escolhe no
fim da rodada, em fichas 3×, 5× e todo dia, salvas sem sair da tela. Com o cronômetro de outro
item correndo, o aviso traz "Pausar e contar aqui". Na Biblioteca, o tipo da revisão aparece como
"Prática do Cotidia". Meta 7 diz "Meta: todo dia.".

"Parar aqui" no Revisar: para desistir no meio da rodada. Sem nada respondido, volta aos cartões
(o tempo até ali vai junto, se passar de 30 s). Com respostas, mostra "Você parou aqui" com o
que foi feito; as respostas já ficaram guardadas a cada cartão e os que faltam continuam para
hoje. Dá para "Continuar de onde parei" ou revisar os erros. Sair da tela sem tocar em nada
também grava o tempo contado até ali (a partir de 30 s), como antes.

## Consequências

- A revisão conta para amigos e desafios como qualquer estudo (minutos só para quem compartilha).
- Sem log de respostas, a nota conta só a primeira resposta do dia de cada cartão.
- A prática viaja no backup como um item comum; a ligação com o perfil não vai junto.
