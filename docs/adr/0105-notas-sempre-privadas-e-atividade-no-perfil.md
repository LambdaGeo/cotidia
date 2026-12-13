# 0105. Notas sempre privadas; no perfil, a atividade; e um botão Compartilhar

- **Status:** Aceita (item 1 implementado em 2026-12-12; itens 2 a 4 pendentes)
- **Data:** 2026-12-11
- **Relacionadas:** 0007 (privado por padrão), 0020 (Markdown nas notas), 0070 (perfil e
  constância), 0075 (visibilidade à vista), 0077 (comparar minutos), 0096 (curadoria e moderação)

## Contexto

As notas de um registro (`Registro.notas`, a "Nota" da aba Anotações) aparecem para outras
pessoas quando o item é público: inteiras no perfil `/u/<nome>` (aberto sem login) e em "Quem
registrou publicamente" na página do item, e resumidas (280 caracteres) no Feed e em Amigos.
Tudo passa por `_registro.html` com `completas=True` ou pelo resumo.

Isso contradiz o próprio app: o "Tornar público" diz que "anotações e cartões continuam só
seus" (ADR 0075), o comentário de `perfil.html` diz "nada de anotações", e a nota fica
justamente na aba Anotações. Quem escreve ali pensa num caderno pessoal ("monads ainda
confusos, perguntar à Júlia") e não num texto para o público.

A preocupação principal é a **curadoria e a moderação**. A nota é o maior campo de texto
livre visível sem login, em Markdown, com links. Um perfil público pode passar a exibir texto
impróprio, ofensivo ou com dados de terceiros, e, se o filtro do Markdown falhar, imagens. Hoje
o `nh3` tira `<img>`, mas cada campo livre público é mais uma coisa que a moderação (ADR 0096,
ainda sem denúncia, campo "oculto" nem tela) precisaria vigiar. Com estudantes usando o app,
isso pesa mais.

## Decisão

1. **Notas sempre privadas.** `Registro.notas` não aparece para ninguém além do dono, em
   nenhuma tela: perfil, Feed, Amigos e página do item. A visibilidade do registro passa a
   valer para o item, o status, a avaliação, o progresso e a atividade, nunca para o texto.
   Na edição, o campo "Nota" ganha a legenda "Só você vê".
2. **No lugar das notas, a atividade.** Para cada item público, além do status, das estrelas
   e do progresso que já aparecem, uma linha curta:
   - "● Estudou hoje; 3 dias nesta semana";
   - "Última vez 09/12; 2 dias nesta semana", se não estudou hoje;
   - "Concluído em novembro de 2026", para concluídos.
   A mesma linha vale no perfil, no Feed, em Amigos e na página do item. As datas vêm das
   sessões (`Sessao.data`), numa consulta só para a lista inteira.
3. **Privacidade da atividade.** A linha obedece ao "Mostrar minha constância" (padrão
   ligado, que já mostra no calendário os dias de estudo): desligado, a linha some. A
   granularidade é o dia. Nunca aparecem hora (`Sessao.inicio`) nem minutos por item; minutos
   continuam só entre amigos mútuos que compartilham (ADR 0077).
4. **Botão Compartilhar no item da Biblioteca**, no topo, ao lado de "Quem mais estuda". Usa a
   folha de compartilhar do sistema (Web Share API) com um texto pronto: "Estou estudando
   *título*, de *autores*", as estrelas, o progresso e o link da página pública do item. Sem
   suporte no navegador, vira "Copiar texto e link". As notas nunca entram no texto: quem
   quiser comentar escreve o resumo na outra rede, sob a própria responsabilidade e a
   moderação de lá. Se o item só existe na conta da pessoa e é privado (o link daria 404 para
   os outros), vai só o texto.
5. **Sem migração de dados.** O campo continua igual; só deixa de ser exibido para os outros.
   A exportação (Markdown e JSON) não muda.

Continua público, e portanto sob moderação: nome, bio, interesses, nome e descrição das
coleções públicas e a "nota no contexto" de cada entrada numa coleção pública, que foi escrita
para quem lê a coleção.

## Consequências

- Sai do público o maior campo de texto livre; a moderação fica restrita a campos curtos de
  perfil e coleções, e a curadoria ao catálogo.
- A promessa "anotações e cartões continuam só seus" passa a ser verdade.
- Quem usava a nota como resenha pública perde esse espaço no app; o botão Compartilhar leva
  isso para fora, sem texto livre do Cotidia exposto.
- O perfil fica mais motivador e menos íntimo: mostra constância por item, não conteúdo.
- Novo teste obrigatório: o HTML que outra pessoa vê (perfil, Feed, Amigos, item) nunca contém
  o texto da nota.

## Alternativas consideradas

- **Manter notas públicas com aviso:** não resolve a moderação; o texto impróprio continua
  visível sem login.
- **Escolha por item (nota pública ou privada):** mais um controle, e a moderação continua
  necessária para quem liga.
- **Mostrar minutos por item:** expõe demais a rotina; fica só o dia, como no calendário.
- **Mostrar só a quem tem login:** o perfil já é público sem login e a constância também;
  seguir a mesma regra é mais simples de explicar.
  (Revisto pela ADR 0117: com o Funnel em vista, o perfil passou a pedir login.)

## Implementação

- **2026-12-12, item 1.** `_registro.html` só mostra a nota quando `editavel` (Biblioteca e
  vitrines do dono); perfil, Amigos e página do item deixaram de passar `completas`, que saiu.
  No próprio perfil a pessoa vê o que os outros veem, sem a nota. Na edição, o campo "Nota"
  tem a legenda "Só você vê" (com o social ligado). Testes em `tests/test_notas_privadas.py`:
  visitante sem login e outra pessoa não veem a nota no perfil, em Amigos, na página do item
  nem numa coleção pública (tela e Markdown). Os itens 2 (linha de atividade), 3 e 4 (botão
  Compartilhar) continuam pendentes.
