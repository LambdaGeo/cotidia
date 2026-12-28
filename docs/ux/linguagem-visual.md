# Linguagem visual do Cotidia

Este documento registra **o que mudou** no visual do app na revisão de dezembro de 2026,
**por que** mudou e **em que fundamentos** as escolhas se apoiam. As decisões formais estão
nas ADRs [0080](../adr/0080-telas-de-acesso.md) (telas de acesso) e
[0081](../adr/0081-revisao-de-design-inicio-progresso.md) (Início, Progresso e perfil). Os
critérios de avaliação de usabilidade estão em [criterios-e-principios.md](criterios-e-principios.md);
o histórico das rodadas, em [analise-2026-12.md](analise-2026-12.md).

Antes de mexer no visual de uma tela, leia as seções 3 e 4.

## 1. Ponto de partida: o que a avaliação encontrou

Depois de 80 decisões funcionais, o app funcionava bem, mas tinha cara de kit genérico. A
avaliação, feita com capturas em celular (390 px), tema claro e escuro, apontou:

| Problema | Onde | Critério ferido |
|---|---|---|
| Tudo dentro de cartões com borda e sombra iguais | Início, Progresso, perfil | Estética e minimalismo (Nielsen H8); sem hierarquia |
| Rótulos em CAIXA ALTA e textos "A · B · C" | cartões de estudo, tabelas, metadados | Legibilidade; ruído visual |
| Emoji carregando significado (🔥 = ofensiva, ✓ = cumprida) | Progresso, perfil, Amigos | Consistência (H4): o emoji muda de desenho em cada sistema |
| O azul da marca usado para tudo: link, botão, dia estudado, gráfico | todo o app | A cor não informava nada |
| A identidade da marca (a grade de quadrados da logo) só aparecia na logo | todo o app | Falta de identidade própria |
| Tela de entrar "brega e desatualizada" (avaliação do autor) | entrar, criar conta | Primeira impressão |

## 2. O que foi feito

### 2.1 Base (vale para todas as telas)

- **Cores com função.** Cada cor passou a significar uma coisa só (seção 3.1).
- **Escala de texto.** Título de página maior e mais apertado (1,95rem, peso 760,
  espaçamento −0,03em); números com algarismos de largura fixa (`tabular-nums`), para não
  "dançarem" quando mudam; rótulos em caixa normal.
- **Ícones no lugar de emojis.** `chama` (ofensiva), `tocar` (iniciar cronômetro), `certo`
  (marcar feito), desenhados no mesmo traço dos outros ícones do app.
- **Menos cartões.** Seções separadas por espaço e por um título curto, não por caixas.
  Cartão ficou só para o que é um objeto à parte (um convite, um desafio).

### 2.2 Telas de entrar e criar conta (ADR 0080 e adendo)

- Painel azul-noite com a grade de estudo animada (a logo "acontecendo") e a frase
  **"Anote, acompanhe, estude junto."**, que resume o app: diário, acompanhamento e o lado social.
- Formulário em "folha" clara sobre o painel, sem confirmação de senha (trocada pelo
  botão de mostrar senha, o olho).

### 2.3 Início

```
Terça-feira, 8 de dezembro        ← o título é o dia de hoje
[S][T][Q][Q][S][S][D]             ← a semana: ciano estudou, verde meta cumprida,
32 min         12                    hoje contornado, futuro apagado
nesta semana   semanas seguidas   ← toca e vai para o Progresso

Hábitos de hoje  0 de 3
  Busuu        (▶) (✓)            ← botões redondos, grandes, perto do polegar
Com amigos
Caderno
Continuar
```

O Início responde em um segundo à pergunta "como estou indo?" e mostra logo o que dá para
fazer agora.

### 2.4 Progresso

O cartão com 🔥 virou um **painel azul-noite** com o número da ofensiva em destaque e a
**grade das últimas 16 semanas** (um quadrado por dia, colunas por semana), na mesma
linguagem da logo e das telas de acesso. O tamanho dos quadrados é calculado pela largura do
painel (container queries, `cqw`), e por isso a grade cabe em qualquer tela.

### 2.5 Perfil (o seu e o de amigos)

- "Esta semana" usa a **mesma faixa de 7 dias** do Início, com "1 de 5 dias da meta" e
  "12 semanas seguidas".
- "Constância" usa o **mesmo painel** do Progresso; abaixo, três números em linha (horas no
  ano, em andamento, concluídos) e o calendário dos últimos 12 meses, agora em tons de ciano.
- Hábitos em lista simples, sem cartão; "cumprida" em verde e por escrito, não só ✓.
- Os textos "A · B" viraram frases ("Em andamento: 3 práticas, 2 livros e 1 curso.").

### 2.6 Amigos

```
Fazendo juntos                     ← desafios e convites primeiro: pedem ação
Esta semana
(av) Você      [S][T][ ][ ]…   🔥12   ← você na mesma lista, em primeiro
     Estudou ontem            semanas
(av) Bruno     [S][T][ ][ ]…   🔥5
     Estudou hoje, 25 min
Seguem você
```

- Sem cartões: seções com título curto e listas com linha fina entre as pessoas.
- A semana de cada pessoa em quadradinhos, iguais aos da faixa do Início, em tamanho menor.
- A ofensiva em número, à direita, com o ícone da chama (apagado quando é zero), para
  comparar de relance quem está mantendo a constância.
- "Você" entra no topo da lista, em vez de um cartão separado: comparar fica mais fácil
  quando tudo está na mesma régua.
- Linhas de desafio sem "·": "Você 0 de 3, Bruno 1 de 3. Bruno já estudou hoje".
- Ordem fixa em todo lugar que põe você e um amigo lado a lado (lista, desafio, comparação de
  minutos): "Você" primeiro, nunca quem tem mais (ADR 0091). Os dois nomes levam ao perfil.
- Gráficos de barra: sempre a partir do zero e lineares. Dia com valor tem altura mínima; um
  valor fora da curva (mais de 3× o segundo) é cortado com quebra diagonal e o número escrito
  em cima (ADR 0092). Texto de legenda na cor de texto; a cor fica só na bolinha.

### 2.7 Biblioteca (ADR 0082)

- **Capas em dez tons sóbrios** derivados da marca, em cor sólida e sem degradê. O tipo vem
  escrito em vez de emoji e o autor em caixa normal.
- **Abaixo da capa, uma informação só**: a barra com o percentual quando há progresso, senão
  o status em texto.
- **A visão Lista** (antes "Cards") usa linhas com uma **lombada** na cor da capa: o mesmo livro
  tem a mesma cor na estante e na lista, e o olho o reconhece nas duas.
- **A lombada é sempre uma cor, nunca uma foto (ADR 0100).** Com capa oficial, a cor é a que
  mais ocupa a capa, escurecida até ter 3:1 de contraste com o branco; sem capa, é a cor gerada
  pelo título. A mesma cor aparece na Lista, no catálogo do autor e nas Coleções. A frente da
  capa só aparece na Estante e nas prateleiras de Coleções. Não há capa pessoal.
- **A lombada tem volume (ADR 0101)**, feito só com gradientes CSS: luz cilíndrica em todas,
  e vincos e nervuras onde ela é larga (Lista e catálogo do autor). Sem título, textura nem
  dourado.
- **A forma da lombada diz o tipo (ADR 0102)**: encadernado (livro, tese), folha grampeada
  com canto dobrado (artigo, capítulo, documentação), estojo com etiqueta (vídeo, palestra,
  podcast, curso) e caderno de espiral (prática, repositório). "Outro" fica só com a luz.
- **A frente da capa gerada tem a mesma forma (ADR 0104)**: livro com dobradiça, folha de
  cantos retos com grampo e canto dobrado, estojo de cantos redondos com aro (sem etiqueta) e
  caderno com furos na borda. Vale na Estante e nas capas pequenas das Coleções.
- **Ordem (ADR 0087)**: Em andamento, Quero fazer, Em espera e Concluído; em cada grupo, os
  cadastrados mais recentes primeiro. Vale para Lista, Estante e Tabela sem coluna escolhida.

| Tom | Hex | Contraste com branco |
|---|---|---|
| azul-noite | #0c3b78 | 11,0:1 |
| petróleo | #0d5c63 | 7,7:1 |
| ciano escuro | #006e7a | 6,0:1 |
| floresta | #2e6b3f | 6,4:1 |
| musgo | #56652a | 6,4:1 |
| ocre | #8a5a0f | 5,9:1 |
| tijolo | #8c3b2b | 7,6:1 |
| ameixa | #5a3a6e | 9,3:1 |
| ardósia | #3d4b5c | 8,9:1 |
| vinho | #6b2f4a | 9,9:1 |

### 2.7.1 Coleções como prateleiras (ADR 0085)

```
English                                🌐
4 itens: 2 em andamento, 1 concluído. 1h46 nesta semana.
[capa][capa][capa][capa]               ← barra fina: ciano andamento, verde concluído
─────────────────────────
Sem coleção                       5 itens   ← cinza, discreta, no fim
[capa][capa][capa]
Organizar ›                        ← Biblioteca filtrada e em modo de seleção
```

- As capas pequenas usam as mesmas cores da Estante: a coleção se reconhece pelo conteúdo.
- "Sem coleção" é um recorte, não uma coleção: não conta práticas nem arquivados e some quando
  zera. Ela serve para organizar sem virar cobrança, por isso não tem destaque de cor nem número na aba.
- Com 8 coleções ou mais, a página vira uma lista compacta: lombadas nas cores das capas, nome
  e uma barra dividida pela situação dos itens (verde, ciano, ocre, cinza).

### 2.7.2 Seleção de vários (ADR 0089)

```
Todos 13  Quero fazer 3   (lupa) [Selecionar] [Lista ▾]     ← fora do modo
Selecionar todos                         [Cancelar]     ← no modo, no mesmo lugar
...
2 selecionados        [Arquivar] [Status…] [Coleção…]  ← barra de baixo
```

- Entrar e sair pelo mesmo lugar, com palavras, e não com ☑ e ✕.
- O mesmo cabeçalho em Biblioteca, Cartões e Sessões.
- Na Lista, a linha marcada ganha fundo azul-claro, sem borda; na Estante, a capa marcada tem borda.
- Abrir a busca não mexe na linha: a lupa fica no lugar, destacada, e os campos abrem embaixo.
- Visibilidade (ADR 0109): no celular, terceiro grupo do menu "Tudo ▾"; no computador, duas
  fichas com 🌐 e 🔒 depois das de status, separadas por uma linha fina. Filtro de duas ou três
  opções fixas vira ficha; o que tem muitas opções (coleção, tópico) fica na busca.

### 2.7.3 Publicações (ADR 0090)

```
Publicações 3                      ← perfil, logo abaixo da bio e dos interesses
[lombada] Programação funcional com Haskell
          Livro de Sérgio Souza Costa, 2024
Ver como autor, com coautores
```

- A mesma linha do catálogo da página do autor (`_obra.html`): lombada, título, "Tipo de
  Autores, onde, ano". Sem status, progresso nem tempo: obra escrita não é leitura.
- "Eu escrevi" é uma caixa no fim do "+ Novo", com uma linha de ajuda; não vira um atalho a mais.
- Na página do autor, uma linha discreta (`meta`) diz quem ele é no Cotidia; "Sou eu" e "Não
  sou eu" são botões com aparência de link.

### 2.8 Página do item e Caderno (ADR 0083)

```
Understanding Software
Livro de Max Kanat-Alexander
🔒 Privado   👥 Quem mais estuda

32%  84 de 260 páginas            ← o progresso é o destaque
[==========                    ]
Faltam 176 páginas.
[ ▷ Começar ] [ Foco 25′ ]
9h57         18
de estudo    dias em 6 meses
```

- A aba Estudo e as outras seções ficam sem cartões, separadas por título e uma linha fina.
- A semana do hábito usa os mesmos quadradinhos da aba Amigos.
- No Caderno, a linha do tempo com o ponto ciano já agrupa cada sessão, então o cartão em
  volta saiu.
- Os "·" das telas principais viraram frases ("Nos últimos 12 meses, 85 dias com estudo e
  48h04 no total.").

### 2.8.1 Página do autor e do veículo (ADR 0088)

```
Gilberto Câmara
Citado como Câmara, Gilberto. ORCID ↗
3 itens no catálogo, de 1996 a 2005.

Na sua biblioteca  1               ← só se houver; mesma linha e ordem da Biblioteca
No catálogo  2
▌Bancos de Dados Geográficos
  Livro de Marco Casanova, Gilberto Câmara, 2005
  2 pessoas estudam. ★ 4,5 em 2 avaliações.

Escreveu com                       ← no computador, coluna à direita
Marco Casanova  2 itens
```

- O nome do autor é link no cabeçalho do item; nas listas e capas, não (um alvo de toque por linha).
- Pessoas e avaliações contam só registros públicos.

### 2.8.2 Telas secundárias (ADR 0103)

A lombada passou a identificar o item em todas as listas: página da coleção, Kanban, Continuar
e Sessões, além da Biblioteca e das Coleções. Nessas telas:

- o status vem em texto colorido, nunca em pílula;
- os metadados formam uma frase;
- o mover do Kanban é um ⋯ com os status, sem um seletor em cada cartão.

### 2.9 Computador (ADR 0084)

```
Terça-feira, 8 de dezembro            Com amigos
[S][T][Q][Q][S][S][D]                 Carla chamou você...
32 min   12                           Fazendo juntos com Bruno
Hábitos de hoje                       Caderno
Continuar                             11 cartões para revisar hoje
```

- O Início ganha duas colunas: o seu dia à esquerda, o que envolve outras pessoas à direita.
- O painel da ofensiva fica na horizontal, com o número à esquerda e a grade de quadrados de
  tamanho fixo à direita.
- O celular continua com a mesma ordem de leitura.

### 2.10 Avisos do cronômetro (ADR 0093; em Minha conta, "Avisos no aparelho", ADR 0112)

- **Convite na barra:** usa a mesma faixa clara do aviso de esquecido, dentro da cor da
  barra (foco, rodando ou pausada). "Ativar avisos" em azul de link e negrito; "Agora não"
  em cinza, para ter menos peso. Some quando a barra fica compacta.
- **Notificação:** ícone do app e, na barra do Android, um selo monocromático com a grade
  de quadrados da logo (`selo-96.png`). Títulos curtos, sem emoji: "Bloco 2 concluído",
  "A pausa acabou", "Ainda estudando?", "Sessão ainda não salva".
- **Conta:** seção própria, com o estado do aparelho em texto suave e um botão só por vez
  (ativar ou desativar).
- **Notificação fixa (Android, ADR 0094):** silenciosa, com horário fixo no título ("Foco até
  10:25", "Pausa até 10:30") e no máximo dois botões, sempre com "Parar e salvar" por último.

### 2.11 Indicações (ADR 0111)

- **Cartão de indicação:** o mesmo fundo azul-claro do convite de desafio, com a lombada do
  item à esquerda. Uma linha "Fulano indicou *título*", uma linha cinza com tipo, autores e ano,
  e os botões (o primário "Quero estudar" e o secundário "Dispensar").
- **Retorno a quem indicou (ADR 0112):** linha simples em "Com amigos", como a do desafio, com
  "Ok" em azul de link à direita. Sem fundo colorido: é notícia, não pede decisão.
- **Notificação:** títulos curtos com o nome de quem fez ("Sérgio indicou um item", "Ana quis
  estudar sua indicação"); o corpo é o título do item.
- **Selo na navegação:** número branco num círculo vermelho (`--erro`). No celular fica sobre o
  ícone de Amigos; no computador, depois da palavra. Só aparece quando há algo para responder.

## 3. Fundamentos

### 3.1 Cor como informação, não como enfeite

| Token | Claro | Escuro | Significa | Onde |
|---|---|---|---|---|
| `--acento` | #1565C0 | (mais claro) | **ação**: botão, link | todo o app |
| `--estudo` | #00A3B8 | #26c6da | **dia com estudo** | faixa da semana, grades, gráficos |
| `--cumprida` | #2E7D32 | #66bb6a | **meta cumprida** | semana cumprida, hábitos, gráfico |
| `--noite` | #0c3b78 | #0c2f5e | **marca, constância** | painel da ofensiva, telas de acesso |

O ciano e o verde integram a paleta do Cotidia (azul, verde, ciano). A regra: uma cor, um
significado. Com isso, o olho aprende uma vez e reconhece em todas as telas (Nielsen H4,
consistência). Segundo a teoria dos **atributos pré-atentivos** (Ware, *Information
Visualization*), a cor é percebida antes da leitura; por isso ela deve carregar a informação
mais importante (estudou ou não, cumpriu ou não) e não decorar.

Na faixa e nas grades, cada estado também tem algo além da cor: a letra do dia, o contorno
em "hoje", a opacidade no futuro, a palavra "cumprida" por escrito e um `aria-label` com o
resumo. Assim ninguém depende só da cor (WCAG 1.4.1).

### 3.2 Contraste (WCAG 2.2, nível AA)

| Par | Razão | Uso |
|---|---|---|
| Branco sobre `--noite` | 11,0:1 | texto do painel |
| Branco sobre `--acento` | 5,8:1 | botões |
| Branco sobre `--cumprida` (claro) | 5,1:1 | letra no dia cumprido |
| Tinta #0b2530 sobre `--estudo` (claro) | 5,2:1 | letra no dia estudado |
| Tinta #0b2530 sobre `--estudo` (escuro) | 7,7:1 | idem |

O branco sobre o ciano dá só 3,0:1, abaixo do mínimo de 4,5:1 para texto pequeno; por isso
a letra sobre o ciano é escura (tokens `--sobre-estudo` e `--sobre-cumprida`).

### 3.3 Hierarquia e agrupamento

- **Gestalt, proximidade e região comum.** Coisas próximas são lidas como grupo. Espaço
  em branco entre seções (1,8rem) separa melhor e com menos ruído que uma borda em volta de
  cada uma. A borda (região comum) ficou para o que é objeto à parte: um convite, um desafio.
- **Um ponto de destaque por tela.** No Início, a faixa da semana; no Progresso e no perfil,
  o painel azul-noite. O resto fica quieto. Se tudo está em destaque, nada está.
- **Escala tipográfica.** Poucos tamanhos com saltos claros (título, título de seção, número,
  texto, legenda), como recomenda Bringhurst em *The Elements of Typographic Style*. Rótulos
  em caixa alta são mais lentos de ler (perde-se o desenho das palavras) e foram removidos.

### 3.4 Motivação

- **A grade de estudo** é uma visualização de constância, como o gráfico de contribuições do
  GitHub: mostra a sequência sem precisar de texto, e um buraco na sequência é visível.
- **Efeito de gradiente de meta** (Kivetz, Urminsky e Zheng, 2006): as pessoas se esforçam
  mais quando veem quanto falta. Por isso "1 de 5 dias da meta" e os dias futuros apagados,
  que mostram o espaço ainda disponível na semana.
- **Ofensiva semanal, não diária.** A sequência conta semanas com a meta cumprida, não dias,
  para não punir quem descansa um dia ([ADR 0012](../adr/0012-ofensiva-semanal.md)). O verde marca a semana cumprida.

### 3.5 Toque e movimento

- **Lei de Fitts.** Os botões de hábito (tocar e feito) são redondos, com 44 px ou mais, e
  ficam à direita, ao alcance do polegar.
- **Movimento.** Só a grade das telas de acesso anima, uma vez, ao abrir. Ela respeita
  `prefers-reduced-motion`. No resto do app não há animação de entrada.

### 3.6 Coisas que evitamos de propósito

Estes são sinais de visual genérico, feito sem decisão:

- tudo em cartões iguais, com o mesmo raio e a mesma sombra;
- rótulo em caixa alta acima de cada título;
- metadados emendados com "·";
- emoji no lugar de ícone ou de palavra;
- a mesma cor para ação, estado e decoração;
- animação de entrada em todas as seções.

## 4. Como aplicar numa tela nova

1. Qual é **o** número ou estado mais importante da tela? Ele ganha o destaque; o resto fica quieto.
2. Use os tokens de cor pela função (seção 3.1). Não invente cor nova para estado.
3. Separe seções por espaço e `h2.titulo-secao`; use cartão só para objeto à parte.
4. Nada de caixa alta, "·" ou emoji com significado. Escreva a frase.
5. Números com `class="num"`.
6. Teste em 390 px, claro e escuro, e confira o contraste de qualquer texto sobre cor.

## 5. Próximas etapas

- Telas pouco usadas (importar, configurações do desktop, remoções): tirar os "·" restantes quando forem mexidas.
- Computador: duas colunas também no Progresso (metas ao lado do gráfico) e na página do item.

## Referências

- Nielsen, J. *10 Usability Heuristics for User Interface Design*. Nielsen Norman Group, 1994/2020.
- Ware, C. *Information Visualization: Perception for Design*. 4. ed. Morgan Kaufmann, 2020.
- Bringhurst, R. *The Elements of Typographic Style*. 4. ed. Hartley & Marks, 2012.
- Kivetz, R.; Urminsky, O.; Zheng, Y. The goal-gradient hypothesis resurrected. *Journal of Marketing Research*, 43(1), 2006.
- W3C. *Web Content Accessibility Guidelines (WCAG) 2.2*, 2023.
- Wertheimer, M. Princípios da Gestalt (proximidade, região comum), 1923; ver Lidwell, Holden e Butler, *Universal Principles of Design*, 2010.
- Fitts, P. M. The information capacity of the human motor system. *Journal of Experimental Psychology*, 47(6), 1954.
