# Análise de design e usabilidade — dezembro de 2026

> Critérios de avaliação e princípios do app: [criterios-e-principios.md](criterios-e-principios.md).

Percorrendo as telas principais num celular (390 px). O app é coerente: quatro abas
claras, o Início responde "o que faço hoje?" e os detalhes ficam recolhidos. Os
problemas estavam mais na densidade e na consistência do que na estrutura.

## Feito (ADR 0048)

1. **Hábitos do Início quebravam a linha**: os botões ▶ e "✓ feito" caíam para baixo do
   nome. Agora a contagem fica sob o título e os botões são quadrados (▶ e ✓).
2. **Biblioteca gastava meia tela antes do primeiro item** (abas, tipos, status, lupa e
   visão). No celular, tipo e status viraram um botão só, "Tudo ▾", ao lado da lupa e da
   visão; "Selecionar vários" foi para o menu da visão.
3. **Estante mostrava 4 itens por tela** e as capas geradas eram todas azul/verde. Agora
   são 3 colunas no celular, com mais matizes, e a pílula de status some quando a lista já
   está filtrada por status.
4. **O botão + cobria a última capa**: há espaço reservado no fim da lista.
5. **Progresso tinha quase 3 telas**: virou abas **Semana · Ano · Sessões**.
6. Vocabulário: o termo é **ofensiva**, no Início e no Progresso ("18 semanas de ofensiva").

## Segunda rodada (ADR 0050)

Melhorou: a Biblioteca começa com uma linha de filtros; a Estante mostra ~9 capas; a aba
Semana do Progresso cabe em pouco mais de uma tela; os Cartões cabem numa tela.

Feito:

1. Coleção com o mesmo menu de visão da Biblioteca, "Fora das seções" no fim e ⋯ nas seções.
2. Cartão da ofensiva com texto direto.
3. Item sem o título "Estudo" repetido; "Editar dados do item" no ⋯.
4. Alvos de toque maiores (cabeçalhos da Tabela, resumos do item).
5. Revisar com cartão mais alto e dica sem "espaço" no celular.

## Terceira rodada (ADR 0051)

Olhou cronômetro rodando, Sessões, Conta, Kanban, modo escuro e computador. Modo escuro
consistente. Contraste do texto secundário medido: 5,6:1 (passa no AA).

Feito:

1. Barra do cronômetro numa linha no celular.
2. Biblioteca no computador com status, lupa, seleção e visão numa linha; busca recolhida.
3. Kanban no celular com uma coluna inteira por vez.
4. Sessões do dia numa lista, sem "sem hora".

## Quarta rodada (ADR 0060)

O que sobrou era acabamento. Feito: Conta em três cartões com botão próprio de arquivo;
seleção de vários nos Cartões (pôr tópico, apagar, "todos"); alvos de toque maiores sem
mudar o visual; ícones do cronômetro no mesmo traço; meta do hábito no fim em livros; barra
de progresso só com algo concluído; rótulos mais curtos.

## Quinta rodada (ADR 0062)

Seguiu o caminho de uma sessão (começar, anotar, parar) e olhou o Caderno. Feito: painel de
anotar sem o ✎ solto; ao parar, ícone de pausado em SVG, mínimo de 1 min e sem "·" solto;
"+ cartão" discreto na linha do bloco; "3h" em vez de "3h00"; sem frase repetida no item.

## Sexta rodada (ADR 0064)

Olhou o Ano, o Início no computador e as formas de criar. Feito: calendário de constância
alinhado à semana, sem coluna cortada, e legenda numa linha; títulos de "Onde foi o seu tempo"
numa linha com reticências; cartões de "Continuar" mais largos no computador; a meta principal
virou **Geral** (filtros seguem com "Tudo"); um **+ por aba**, que cria o que a aba mostra.

## Sétima rodada (depois do social)

Revisão de 19 telas no celular e 8 no computador após Caderno, resumos e social. Feito:
**Pessoas** lista todo mundo do servidor para quem está logado (antes só quem tinha item
público), no mesmo formato de linha com avatar das outras listas; **menos azul cheio**
(`.botao.secundario` em links e resumos não ficava claro, só em botões — corrigido; Seguir é
secundário, "Seguindo" é link); **atalhos de anotação** numa linha no celular; **emojis**
trocados por ícones de traço (`_icone.html`), ficando só o 🔥 da ofensiva; **"+ cartão"** virou
ícone discreto; **Conta** separada em Perfil público e Preferências. A largura do perfil no
computador, apontada como problema, conferida: é a mesma das outras páginas.

## Oitava rodada: critérios explícitos

Avaliação pelas 10 heurísticas de Nielsen (gravidade de 1 a 4), leis de Fitts, Hick e Jakob,
WCAG 2.2 (contraste 4,5:1 em texto e 3:1 em ícones; alvo mínimo de 24 px, recomendado 44) e
contagem de toques nas tarefas do dia a dia, com medição por script dos alvos em 11 telas.
Feito: ícone de cartão sem transparência (contraste); área de toque maior em links de 21–25 px
("baixar .md", "+ meta · mudar", "ver como tabela", títulos de Continuar, rótulos das metas);
campo de anotações sem "Markdown"; meta passada aparece como "7 dias · meta 5". Em discussão:
a pilha de recolhíveis na aba Estudo do item e os três jeitos de mostrar "mais opções".

## Nona rodada: onde fica a visibilidade (ADR 0075)

O dono do app procurou "tornar público" em "Editar dados do item" (ficha compartilhada) e não
achou: a visibilidade estava recolhida no fim da aba Anotações, misturada com o texto. Uma
quarta aba "Detalhes" quebrava a 390 e a 360 px (medido). Feito: ficha à vista no fim da aba
Estudo; "Tornar público/privado" no menu ⋯; indicador de cadeado ou globo no topo do item;
aviso com link em "Dados do item". Anotações ficou só com o texto.
Depois: o "←" de "Dados do item" ia para a página pública; agora volta para onde a pessoa
estava (o mesmo destino do Salvar).

## Décima rodada: a página do amigo (ADR 0076)

O perfil mostrava o que a pessoa tem, não como ela está indo. Reorganizado pela pergunta de
quem visita: "estudou esta semana? cumpre as metas? o livro anda?". Ordem: semana com meta,
hábitos, estudando agora com progresso, constância e coleções. "Pessoas" saiu do menu da
conta (duplicava "+ Encontrar pessoas" da aba Amigos, lei de Hick).
Depois, a pedido: a constância sobe para logo depois da semana, antes de hábitos e itens.

## Décima primeira rodada: competição leve (ADR 0077)

Inspirado no "Progresso da semana" do Duolingo: minutos de hoje na aba Amigos e você × amigo
por dia no perfil. Opcional, desligado por padrão, só entre amigos mútuos que ligaram a opção.
Ranking entre amigos descartado (pressão e cara de rede social).

## Décima segunda rodada: desafio em dupla (ADR 0078)

Meta semanal combinada entre dois amigos mútuos ("os dois estudam N dias"), cooperativa e
renovada toda semana. Cartão no Início, na aba Amigos e no perfil do amigo; convite com
Aceitar e "Agora não"; linha de estado que puxa ("Bruno já estudou hoje. Falta você.").

## Décima terceira rodada: avaliação das funcionalidades novas (ADR 0075 a 0078)

Método da seção 1.2 de `criterios-e-principios.md`: conta de demonstração no Docker, capturas
a 390 px (claro e escuro) e a 1280 px, medição de alvos e de contraste por script, análise de
tarefas.

**Medições.** Contraste dos elementos novos (cartão do desafio, gráfico você × amigo, legenda,
indicador de visibilidade, convite): todos passam, de 5,4:1 a 15,8:1 no claro e no escuro;
barras do gráfico 5,7:1 e 6,6:1 (mínimo 3:1). Alvo abaixo de 24 px: o rótulo da opção
"Comparar minutos com amigos" (23 px de altura).

**Tarefas.**

| Tarefa | Toques | Meta |
|---|---|---|
| Ver como vai o desafio | 0 (Início) | ok |
| Aceitar um convite | 1 (Início) | ok |
| Tornar um item público | 2 (⋯ → Tornar público) | ok |
| Ver a comparação com um amigo | 2 (Amigos → amigo) | ok |
| Propor um desafio | 4 (Amigos → amigo → Propor → Convidar) | aceitável, raro |
| Ligar a comparação de minutos | 5 (menu → Conta → rolar → marcar → Salvar), uma vez | difícil de descobrir |

**Achados.**

| # | Achado | Critério | Gravidade |
|---|---|---|---|
| 1 | O cartão do desafio (cerca de 280 px) e o convite empurram "cartões para revisar" e "Continuar" para baixo da dobra no Início | H8, Fitts | 2 |
| 2 | Nada no perfil do amigo avisa que dá para comparar minutos; a opção só existe em Conta | H10, H6 | 2 |
| 3 | No gráfico, os minutos de cada dia só aparecem no `title`, que não funciona no toque; o leitor de tela recebe só os totais | H1, WCAG 1.1.1 | 2 |
| 4 | "Encerrar desafio" não diz que a sequência de semanas se perde | H5 | 1 |
| 5 | "Faltam 6 dias na semana" não diz quanto falta da meta; "faltam 2 dias para cada um" orienta melhor | H1, H2 | 1 |
| 6 | Emoji novo na interface ("cumprido 🎉"), contra o checklist | H4 | 1 |
| 7 | Rótulo do checkbox "Comparar minutos com amigos" com 23 px de altura | WCAG 2.5.8 | 1 |
| 8 | Na aba Amigos, a linha "Você" do desafio repete "Sua semana" logo acima | H8 | 1 |
| 9 | "3 dias cada · 2 semanas seguidas" quebra sozinho para a linha de baixo no celular | H8 | 1 |

O que funcionou: visibilidade à vista (ADR 0075) resolveu o caso que motivou a mudança; o
nome do amigo como link leva à comparação em um toque; contraste e tema escuro sem ajustes.

**Aplicado** (adendo à ADR 0078 e ADR 0077): 1 e 8, desafio em uma linha no Início e em
Amigos, cartão completo no perfil; 2, dica "Compare seus minutos" no perfil de amigo mútuo,
com link para a opção em Conta; 3, minutos sobre cada barra e descrição dos dias para leitor
de tela; 4, 5 e 6, textos; 7, rótulos de checkbox com 44 px; 9, subtítulo em linha própria.

## Décima quarta rodada: cartões ricos (ADR 0079)

O dono do app sentiu falta de prévia e notou a assimetria: verso com texto longo, frente de uma
linha. Frente de várias linhas, Markdown leve nos três campos e prévia que vira com um toque
(visibilidade do estado do sistema, H1; prevenção de erros, H5: vê o cartão antes de guardar).

## Décima quinta rodada: telas de acesso (ADR 0080)

Primeira impressão de quem chega: a tela não dizia o que o app é. Marca, frase em três verbos
e ilustração com as bolinhas da semana; botões em largura total (Fitts); topo sem links que
distraem (H8); mostrar senha com o olho (Jakob) e cadastro com um campo de senha só; ajuda
visível nos campos e caminho para senha esquecida (H9, H10).

Senha esquecida (ADR 0099): a tela de entrar diz o que fazer (pedir um link a quem
administra), e a página do link tem um campo só, com o olho, igual ao cadastro (H9, H10).

## Décima sexta rodada: revisão de design, Início e Progresso (ADR 0081)

- Estética e design minimalista (Nielsen 8): seções sem cartões, rótulos sem caixa alta, emojis trocados por ícones.
- Visibilidade do estado (Nielsen 1): a faixa da semana no Início mostra de relance os dias estudados e a meta cumprida; a grade de 16 semanas no Progresso mostra a constância.
- Consistência (Nielsen 4): ciano significa estudo, verde meta cumprida, azul ação, em todas as telas revisadas.
- Perfil e aba Amigos revisados na mesma linguagem; contraste da letra sobre o ciano corrigido (WCAG 1.4.3).
- Documentação: [linguagem-visual.md](linguagem-visual.md).
- Pendente: Biblioteca, item, Caderno, Amigos e layout de desktop.

## Décima sétima rodada: Biblioteca (ADR 0082)

- Estética e minimalismo (H8): capas sem degradê nem emoji; uma informação só abaixo da capa; lista sem cartões.
- Consistência (H4): a lombada na lista tem a cor da capa na estante; a barra usa o ciano de estudo.
- Linguagem de quem usa (H2): a visão "Cards" passa a se chamar "Lista".

## Décima oitava rodada: item e Caderno (ADR 0083)

- Visibilidade do estado (H1): na página do item, o percentual é o número em destaque, e a previsão vem como frase.
- Consistência (H4): a semana do hábito usa os quadradinhos da aba Amigos; as seções seguem o padrão "título e linha fina".
- Estética e minimalismo (H8): Caderno sem cartões; os "·" das telas principais viram frases.

## Décima nona rodada: computador (ADR 0084)

- Flexibilidade (H7) e estética (H8): Início em duas colunas no computador; a grade de 16 semanas volta a ter tamanho certo, com o painel na horizontal.
- A ordem de leitura no celular não muda.

## Vigésima rodada: Coleções (ADR 0085)

- Reconhecer em vez de lembrar (H6): capas pequenas mostram o que há em cada coleção; antes, só "4 itens".
- Visibilidade do estado (H1): toda coleção mostra atividade da semana, inclusive "sem estudo".
- Ajuda (H10): coleção vazia convida a adicionar; "Sem coleção" leva direto à seleção em lote.

## Vigésima primeira rodada: ordem da Biblioteca (ADR 0087)

- Visibilidade do estado (H1) e controle do usuário (H3): a lista abre pelo que está em andamento; em espera e concluídos vão para o fim, e editar um item não o leva mais para o topo.

## Vigésima segunda rodada: página do autor (ADR 0088)

- Controle e liberdade (H3), navegação: o nome do autor no cabeçalho do item vira link; da página do autor se chega aos coautores.
- Estética e minimalismo (H8): autor e veículo sem cartões nem "·"; uma frase de resumo no topo.
- Consistência (H4): "Na sua biblioteca" usa a mesma linha e a mesma ordem da Biblioteca; as contagens seguem o critério da página do item (só registros públicos).

## Vigésima terceira rodada: seleção de vários (ADR 0089)

- Consistência e padrões (H4): "Selecionar" vira "Cancelar" no mesmo lugar, como no iOS e no Google Fotos; o ☑ solto e o ✕ da barra de baixo saem.
- Controle e liberdade (H3): sair pelo mesmo lugar por onde se entrou, por voltar ou por Esc; "Selecionar todos" também na Biblioteca.
- Visibilidade do estado (H1): no modo, o topo da tela muda e fica preso ao rolar.

## Vigésima quarta rodada: minhas publicações (ADR 0090)

- Correspondência com o mundo real (H2): a obra que a pessoa escreveu não passa por "Quero fazer" nem "Concluído"; vai para "Publicações", como num currículo.
- Prevenção de erros (H5): o app só pergunta "Qual destes é você?" quando não dá para saber; a sugestão vem marcada, e mudar os autores de uma obra alheia não é permitido.
- Controle e liberdade (H3): "Não sou eu" na página do autor e em Conta desfaz a ligação; ser autor não impede registrar a obra para reler.

## Vigésima quinta rodada: "Você" primeiro na comparação (ADR 0091)

- Consistência (H4): a comparação de minutos seguia a ordem amigo, você; o desafio e a aba Amigos, você, amigo. Agora é sempre "Você" primeiro.
- Reconhecer em vez de lembrar (H6): ordem fixa, em vez de quem tem mais em cima, para a pessoa não ter que procurar a própria linha a cada dia; sem ranking (ADR 0077).
- "Você" passou a ser link para o próprio perfil, como o nome do amigo.

## Vigésima sexta rodada: escala da comparação (ADR 0092)

- Visibilidade (H1): um dia de 140 min apagava os dias de 3, 6 e 10. Agora todo dia com estudo tem barra visível, e um dia fora da curva é cortado com quebra e número real.
- Consistência (H4): na legenda, o texto fica na cor de texto e a bolinha identifica a pessoa; o azul do link se confundia com a série do amigo.

## Vigésima sétima rodada: avisos do cronômetro (ADR 0093)

- Visibilidade do estado (H1): com a tela apagada, o fim do bloco, o fim da pausa, o cronômetro esquecido e a sessão parada sem salvar agora chegam como notificação, e não só quando a pessoa volta ao app.
- Controle e liberdade (H3): o convite na barra tem "Agora não", e Conta liga e desliga por aparelho. O pedido de permissão do navegador só aparece depois de um toque de quem quer.
- Ajuda e documentação (H10): onde não dá para ativar (iPhone fora da tela de início, permissão bloqueada), Conta explica o motivo e o caminho.
- Estética e minimalismo (H8): o convite usa a mesma faixa do aviso de esquecido, some quando a barra fica compacta e não volta depois de "Agora não".

## Vigésima oitava rodada: notificação fixa no Android (ADR 0094)

- Visibilidade do estado (H1): fora do app, a notificação mostra que o cronômetro está ligado e até quando ("Foco até 10:25"), já que contagem ao vivo não é possível em sites.
- Flexibilidade e eficiência (H7): pausar, continuar, próximo bloco e parar sem abrir o app.
- Prevenção de erros (H5): "Parar e salvar" diz o que faz; botão de notificação velha não mexe em outra sessão; a sessão salva pode ser corrigida depois.

## Vigésima nona rodada: lombada e capa (ADR 0100)

- Consistência (H4): com foto, a Lista mostrava a frente da capa e as Coleções, uma cor sorteada; agora as duas usam a cor tirada da capa oficial.
- Prevenção de erros / segurança: sai a capa por link, a única rota em que o servidor buscava um endereço digitado.
- Estética e minimalismo (H8): o menu do item perde "Trocar capa"; sobra "Buscar capa oficial", só quando faz sentido.

## Trigésima rodada: lombada com volume (ADR 0101)

- Correspondência com o mundo real (H2): a lombada parece um livro (luz cilíndrica, vincos, nervuras), não uma etiqueta de cor.
- Estética e minimalismo (H8): o título vertical ficou de fora, porque no celular saía cortado e repetia o título ao lado.

## Trigésima primeira rodada: forma da lombada pelo tipo (ADR 0102)

- Reconhecer em vez de lembrar (H6): o tipo do item se vê pela forma da lombada, sem ler a linha de metadados, até nas Coleções.
- Correspondência com o mundo real (H2): nem tudo é livro; artigo é folha grampeada, palestra é estojo, prática é caderno de espiral.

## Trigésima segunda rodada: avaliação geral depois das ADRs 0087 a 0102 (10/12)

Percorridas cerca de 30 telas no celular (claro e escuro) e no computador. As telas principais
(Início, Biblioteca em estante e lista, Coleções, item, Caderno, Progresso, Amigos, autor,
entrar) estão coerentes, e a lombada por tipo (ADR 0102) ajuda a reconhecer o item de relance.
Telas secundárias ficaram para trás:

- Consistência (H4): página da coleção, Kanban, Tabela, Continuar e Sessões ainda com cartões,
  pílulas e "·". **Resolvido na ADR 0103.**
- Estética e minimalismo (H8): o Kanban tinha um seletor "mover para" em cada cartão.
  **Resolvido na ADR 0103** (⋯ com os status).
- Visibilidade (H1): a Tabela cortava o status no celular e o Continuar cortava o título.
  **Resolvido na ADR 0103.**
- Pendentes desta rodada:
  - **Perfil sem estudo.** O painel azul aparece grande com "0" e a grade vazia, e logo depois
    vem o calendário vazio. Um estado vazio curto bastaria.
  - **Página pública do item.** Não tem capa nem dados (ano, editora, DOI), e o botão azul
    "Meu registro: Em andamento" parece a ação principal, mas é só um link.
  - **"+ Novo" no Início.** Leva para a Biblioteca rolada até o painel, trocando de aba sem
    pedir; uma folha por cima da tela atual seria melhor.
  - **Minha conta.** Formulários em cartões, rótulos com ":" e cores do avatar sem nome para
    leitor de tela.
  - **Rótulos de revelação** com maiúscula e minúscula misturadas ("alterar progresso", "Mudar
    ou criar meta").
  - **`/meus/adicionar/`** aberto direto no navegador mostra a página em branco.

## Trigésima terceira rodada: frente da capa pela forma do tipo (ADR 0104)

- Consistência (H4): a frente na Estante agora tem a mesma forma da lombada; antes, podcast e
  prática pareciam livros.
- Estética e minimalismo (H8): a etiqueta branca no estojo foi testada e descartada, porque
  pesava mais que as outras capas da grade.

## Trigésima quinta rodada: metas do item (ADR 0107)

- Visibilidade do estado (H1): com prazo, o item diz quanto avançar por semana e se o ritmo de
  agora chega lá.
- Reconhecer em vez de lembrar (H6): a meta do hábito saiu do menu ⋯ e fica à vista em todo
  item em andamento; antes, num curso, parecia não existir.

## Trigésima sexta rodada: edição de prática (ADR 0108)

- Estética e minimalismo (H8): na prática, "Dados do item" mostra título, tipo, plataforma e
  link; ano e autores, que não dizem nada de um Duolingo, ficam escondidos (sem apagar dados).
- Correspondência com o mundo real (H2): "Onde" vira "Plataforma" e "URL" vira "Link do app ou
  site".
- Controle e liberdade (H3), ADR 0110: com o campo escondido, um autor antigo não saía mais;
  agora salvar uma prática remove os autores.

## Trigésima sétima rodada: filtro de visibilidade (ADR 0109)

- Flexibilidade e eficiência (H7): ver só os itens públicos (o que o perfil mostra) ou só os
  privados, num toque, no menu "Tudo ▾" do celular ou nas fichas do computador.
- Visibilidade do estado (H1): com o filtro ativo, o botão diz "Privados ▾"; as fichas mostram
  quantos itens há em cada lado.

## Pendente

- (Computador, Início em uma coluna: resolvido com duas colunas na ADR 0084.)
- **Ícones**: emoji (🎯 📏 ⏱ 🍅) ao lado dos ícones de linha da navegação.
- **Dados do item no catálogo compartilhado (a avaliar).** Só quem cuida do item pode
  editá-lo (`pode_editar_item`, também no servidor). Os outros não conseguem corrigir um título
  ou autor errado, e o dono muda o item para todos sem que eles saibam. (O caso do dono que
  remove o item ou tem a conta apagada foi resolvido na ADR 0086: a posse passa adiante. Desde
  a ADR 0096, quem está no grupo Curadoria também corrige qualquer item.) Há também campos demais para alguns tipos (uma prática não precisa de autores).
  - *Caminhos:* ajuste pessoal sobre o catálogo; atualizar da fonte (DOI ou ISBN); wiki com
    histórico; formulário por tipo.
  - *Desafios do ajuste pessoal:*
    - o título é lido direto (`item.titulo`) em todo o app, inclusive em exportações (BibTeX,
      Markdown, Anki), feed e perfil;
    - a busca teria que incluir os ajustes;
    - autores são uma relação, não um texto;
    - decidir quem vê qual versão;
    - a cor da capa vem do título;
    - quem ajustou deixa de receber correções do catálogo.
  - *Desafios de atualizar da fonte:*
    - não serve para itens sem DOI ou ISBN;
    - a fonte às vezes é pior (editora "de Gruyter GmbH, Walter", títulos em caixa alta);
    - exige guardar a origem de cada campo (migração);
    - pode duplicar autores;
    - depende de serviços externos.
  - *Primeiro passo sugerido:* ajuste pessoal só de título e URL, com um campo único que junta
    ajuste e catálogo, aplicado nas telas principais.
- (Criar item com três entradas: resolvido pelo + contextual da ADR 0064.)
- (Cartões agrupados por tópico ou fonte: feito na ADR 0049.)
- **Desempenho com muitos dados (ADR 0097).** A Biblioteca não pagina: com 600 itens, gera
  10 mil elementos e leva 3,7 s no celular. Amigos faz 2 consultas por pessoa seguida e
  Coleções, 4 por coleção (ainda abaixo de 0,2 s).

## Trigésima quarta rodada: o que aparece no perfil público (ADR 0105, planejada)

- Consistência (H4): o "Tornar público" prometia "anotações e cartões continuam só seus", mas a
  nota do item aparecia no perfil, no Feed, em Amigos e na página do item. A nota passa a ser
  sempre privada.
- Visibilidade do estado (H1): no lugar da nota, a atividade do item ("Estudou hoje; 3 dias
  nesta semana"), no nível do dia, sob "Mostrar minha constância".
- Flexibilidade (H7): botão Compartilhar no topo do item da Biblioteca, com texto pronto e link,
  para quem quer comentar em outra rede.
- Motivo principal: curadoria e moderação, sem texto livre impróprio nem imagens no perfil
  público.
- Feito em 2026-12-12: a nota saiu do perfil, de Amigos e da página do item, e a edição diz
  "Só você vê". Pendentes: a linha de atividade e o botão Compartilhar.

## Trigésima quinta rodada: indicar um item a um amigo (ADR 0111)

- Flexibilidade (H7): dá para mandar um item a amigos pelo menu ⋯ do item, sem ter de torná-lo
  público e esperar que o achem no perfil.
- Prevenção de erros (H5): sem campo de mensagem, não há texto para moderar; o mesmo item vai
  uma vez para cada amigo, e quem já recebeu aparece apagado.
- Visibilidade do estado (H1): selo com o número de indicações novas no item Amigos da
  navegação; o cartão diz quando o item já está na biblioteca.
- Privacidade: quem indica não fica sabendo da resposta.

## Trigésima sexta rodada: avisos de indicação (ADR 0112)

- Visibilidade do estado (H1): quem recebe é avisado no celular, e quem indicou fica sabendo
  quando o amigo quer estudar.
- Controle e liberdade (H3): em Minha conta, os avisos de cronômetro e de indicações se ligam e
  desligam separadamente; indicações não tocam à noite.
- Prevenção de erros (H5): o cartão diz antes que "Quero estudar" avisa quem indicou e que
  dispensar não avisa.
- Segurança: push só para serviços conhecidos, e um aparelho cadastrado não muda de conta sem
  as mesmas chaves.

## Trigésima oitava rodada: telas para o beta (ADR 0113)

- Controle e liberdade (H3): trocar a senha e apagar a conta em Minha conta, com exportar
  oferecido antes de apagar.
- Correspondência com o mundo real (H2): boas-vindas com assuntos gerais e exemplos de apps de
  idiomas, para quem chega de fora da área de geoinformática.
- Visibilidade do estado (H1): Biblioteca, Progresso e perfil vazios dizem o que fazer primeiro,
  sem gráfico ou calendário zerado.
- Estética e minimalismo (H8): sem dois-pontos nos rótulos, sem a opção "0" na avaliação, sem
  "Markdown" à vista no editor; no Início, um botão primário só.
- Prevenção de erros (H5): `/meus/adicionar/` aberto direto leva ao quadro de novo item.
- Consistência (H4): o espelho do Obsidian leva o nome do app, Cotidia.

## Trigésima nona rodada: telas de referências e da seção com data (ADR 0126 e 0127)

Avaliadas no celular (390 px) as telas que entraram em 22 e 23/12: link e linha de referências no
item, página de referências (com login e visitante), ligar à mão, "Cadastrar e ligar" e a seção
com data na coleção. Feito:

1. Consistência (H4) e linguagem (H2): um verbo só, **ligar**. "Ligar uma obra" abre a busca, o
   resultado tem "Ligar", e "Tirar da lista" substitui "Desfazer".
2. Cor com função: "cumprida" da seção sai em verde, com o ícone `certo` no lugar do "✓", e a
   barra da seção cumprida fica verde. (Antes a classe só tinha cor no gráfico do Progresso.)
3. Controle e liberdade (H3): "Ligar" na lista em texto abre o cadastro na própria página, com o
   DOI; quem não tem o item continua vendo "Adicionar".
4. Proximidade (Gestalt): "Ligar" e "Tirar da lista" ficam dentro da linha da obra, antes do
   separador; o botão "Ligar" tem 44 px.
5. Reconhecer em vez de lembrar (H6): o marco vencido tem o link "Marcar nova data", que abre o
   menu da seção já no campo de data (`?secao=<id>`).
6. Linguagem: "Falta 1 item." / "Faltam 3 itens."; "Até hoje, 23/12/2026." e "Até amanhã, …".
7. Os números viram frase, sem "·": "6 referências, 2 delas no Cotidia. Citado por 1 obra."
8. Prevenção de erros (H5): "Excluir seção" em dois passos, numa linha própria no fim do menu,
   dizendo que os itens vão para Fora das seções e a data se perde.
9. Estado vazio sem termos de editora: "Ainda sem referências. Busque abaixo uma obra que este
   item cita."
10. Sem pílula: "Na sua biblioteca." vai no fim da linha de metadados. Corrigido também o
    resultado da busca, que herdava o registro da página e dizia "Na biblioteca" para qualquer obra.
11. Cadastro: a ajuda fica sob o campo de DOI; "Automático" no tipo; sem o segundo
    recolhível quando a busca não acha nada; tipo "Outro" com autores sai como "De Fulano".
12. Acessibilidade: `aria-label` com o título da obra em "Ligar" e "Tirar da lista"; o link do
    DOI diz que abre outra aba e a seta fica `aria-hidden`; links da lista em texto com 32 px.
13. Ícone de traço (`link`) no "N referências" do topo do item, como os vizinhos.
14. Voltar com o título cortado em 40 caracteres.

## Quadragésima rodada: prazos no Início (adendo à ADR 0127)

Três formas comparadas com o esboço sobre o Início real (celular 390 px e computador): linha
recolhida, o próximo prazo sempre à vista e só quando está perto. Escolhida a linha recolhida.
Critérios aplicados:

1. Estética e minimalismo (H8): fechado, ocupa uma linha cinza no fim da tela; quem não usa datas
   não vê nada.
2. Visibilidade do estado (H1): a linha fechada diz quantos prazos há e quando é o próximo; a menos
   de duas semanas, diz qual é.
3. Positivo, sem culpa: data vencida numa linha discreta, sem vermelho, com "Marcar nova data"
   (H6, o mesmo link da coleção); cumprida em verde até a data.
4. Consistência (H4): mesmas palavras e conta da coleção; `details`/`summary` como os recolhíveis
   de Referências e Amigos; nenhum botão primário novo.
5. Toque: resumo com 69 px, linhas com 68 a 83 px, "Marcar nova data" com 58 px (medidos no
   celular). Sem emoji; contraste com as cores já conferidas, no claro e no escuro.

## Quadragésima primeira rodada: prazo do item (ADR 0129)

Pedido dele: um prazo por item, mesmo que seja para ler, na mesma linha recolhida de Prazos do
Início. Critérios aplicados:

1. Um lugar para cada coisa (H4, consistência): a data mora em Detalhes → "Datas e prazo", ao lado
   do início e da conclusão; o "definir prazo" do Estudo virou atalho para lá, em vez de um segundo
   formulário com o mesmo campo.
2. Rótulo na voz da pessoa: "Quero terminar até", que diz que é desejo e não registro, como
   "Estou produzindo".
3. Estética e minimalismo (H8): campo dentro de um recolhível que já existia; nenhum aviso, cor ou
   número novo fora da linha de Prazos. Quem não usa não vê nada diferente além do nome do
   recolhível.
4. Visibilidade do estado (H1): fechado, o recolhível diz "Datas e prazo · até 31/01"; no Início,
   o item usa as mesmas palavras e o mesmo verde das seções.
5. Positivo, sem culpa (H6, H9): prazo que passou vai para a linha discreta com "Marcar nova data",
   que abre o campo; e um prazo vencido não impede salvar as notas e os outros campos.
6. Privacidade: só a pessoa vê; nada no perfil, na página pública do item ou nas coleções públicas.

## Quadragésima segunda rodada: datas automáticas como texto (adendo à ADR 0129)

Achado dele no servidor: "Conclusão" vazia e "Quero terminar até" lado a lado confundem.

1. Correspondência com o mundo real (H2): o que aconteceu vira frase ("Começou em…"), o que a pessoa
   quer fica como campo; a diferença aparece na forma, não só no rótulo.
2. Prevenção de erros (H5): sem o campo de conclusão em item não concluído, não há como preencher
   uma data que o app apagaria.
3. Reconhecer em vez de lembrar (H6) e flexibilidade (H7): "corrigir as datas" fica ao lado da frase,
   para quem precisa mudar; ninguém precisa saber que as datas são automáticas.
4. Toque: "corrigir as datas" com 44 px; campos com 45 px.

## Quadragésima terceira rodada: avaliação do app inteiro (24/12/2026)

Avaliação de todas as telas principais na main 11aad0a, com dados inventados, em quatro tamanhos
(celular 390 × 844, celular pequeno 360 × 640, tema escuro e computador 1280 × 800), axe-core
(WCAG 2.2) e medição de alvos de toque. 21 achados (5 altos, 9 médios, 7 baixos); a pessoa pediu
todos. Feito:

1. Contraste no escuro (WCAG 1.4.3): variável `--sobre-acento` (branco no claro, #0d1117 no escuro)
   em toda regra de texto sobre `--acento`; números das fichas ativas sem transparência.
2. Filtro (H3, H9, Fitts): tudo marcado por padrão, "Desmarcar todos", "Mostrar N itens", Limpar
   que tira também a busca, lista vazia com "Limpar filtros", painel que cabe no celular pequeno
   (adendo à ADR 0130).
3. Cabeçalho do item (H8): título menor no celular, selo Produzindo na linha do tipo, "Quem mais
   estuda" só quando outra pessoa tem o item.
4. Aba Anotações (H2, H4): um bloco "Anotações das sessões" com as três mais novas e "Ver todas
   no diário", no lugar do botão "Diário de leitura" e do recolhível repetido; "Notas do item".
5. Entrar e termo no celular pequeno: painel da marca menor; no termo, só o logo.
6. Semana (H4): Amigos pinta de verde a semana com a meta cumprida, como o Início; a grade de 16
   semanas do Progresso ganhou legenda de tempo.
7. Contadores (H2): "1 de 3 feitos hoje", "0 de 3 com a meta da semana cumprida", "força do
   hábito, em formação".
8. Um primário por tela: o ▶ de Continuar virou contorno.
9. O + some ao rolar para baixo no celular e volta ao rolar para cima.
10. Linguagem: "Baixar como texto"; Backup sem JSON, Markdown e nomes de apps; boas-vindas com o
    título primeiro e o código (ISBN, DOI ou link) opcional.
11. Conta e backup: o título repete o nome do menu e do termo, índice no topo, opção "Amigos"
    curta com a explicação embaixo.
12. Acessibilidade: links no meio do texto sublinhados; nome acessível começando pelo texto à vista
    (filtro, Ver como, Foco); "Mostrar/Esconder respostas" com texto de verdade; calendário
    rolável com foco.
13. Aba Estudo (H4): Meta, Prazo e Progresso com a mesma forma, rótulo, valor e ação.
14. Alvos de toque de 44 px em Hoje/Ontem, Baixar como texto, ações dos cartões e lápis dos
    tópicos (agora o ícone de traço).
15. Cartões do item sem o título repetido; prévia das notas separa os itens de lista; obra em
    produção conta "de trabalho"; conta nova sem "0 min" e "0 semanas"; seção com data sem o
    "0/3" repetido; textos da revisão, dos Prazos (frases em vez de "·") e do Período.

Ficaram para decisão dela: mover Coleções, Referências e Consultas para fora da aba Anotações;
Backup numa página própria; uma Lista compacta; trocar o atalho E-book por Curso.

## Quadragésima quarta rodada: revisão antes de congelar (25/12/2026)

Revisão do app inteiro na main f0301f7 (revisão como hábito, importação em lote, uso sem rede),
com dados inventados, nos mesmos quatro tamanhos da rodada 43, mais o caminho de um aluno da
turma num servidor com o `.env` de fevereiro (link de senha, termo, primeira semana). 16 achados:
5 antes de congelar, pedidos pela pessoa, e 11 para o beta. Feito:

1. Primeiro acesso: o aluno criado por `criar_turma` não passa pelo cadastro e caía num Início
   vazio. Agora, sem nenhum item, o link de senha e o aceite do termo levam às boas-vindas
   (`termo.primeiro_destino`); com itens, ao Início, como antes.
2. Páginas de erro em português (404, 403, 500 e falha de CSRF), no estilo da página Sem
   conexão, com "Voltar ao início". Desenhadas sem request (`tracker/erros.py`), porque o 404
   do /admin fora das redes sai antes do login.
3. O + do celular deixou de flutuar sobre o conteúdo (cobria o ▶ do último hábito e o fim das
   linhas) e virou o botão do meio da barra de navegação. Cada página segue dizendo o que ele
   faz; sem um + da página, ele cria um item. No computador, nada muda.
4. Curso no lugar de E-book nos atalhos de novo item; o e-book virou "Acompanhar em" no atalho
   Livro (páginas, porcentagem ou posições do Kindle).
5. Conta nova sem zeros em Amigos (a contagem de semanas só aparece depois do primeiro estudo) e
   no Progresso (painel da constância e números da semana trocados por uma frase). "Ofensiva"
   saiu dos textos: "semanas seguidas" em todo lugar.

Ficaram para o beta: botões que gravam apagados na cópia sem rede; links para as cópias na
página Sem conexão; "0% força do hábito" na prática da revisão; Conta e backup longa; o seletor
"primeiro" do Revisar; "Terminar por hoje" no Parar aqui; Caderno sem cartões; "Sou autor"
só quando o nome bate; busca de Pessoas; Período do Caderno em fichas; dois avisos do axe.
Decisões: Backup em página própria, Lista compacta e "não contar o tempo da revisão" no beta;
Coleções, Referências e Consultas fora da aba Anotações depois de observar a turma; a prática
da revisão continua na Biblioteca e não entra em coleção.
