# 0030: Continuar, social opcional e salvamento automático

- Status: aceito
- Data: 2026-12-01

## Contexto

Uma avaliação de usabilidade no celular apontou três atritos no uso diário:

1. Começar a estudar levava quatro toques: Coleções → coleção → item → Começar agora.
2. Num servidor de uso pessoal, o Feed ocupava uma das cinco abas, e o app mostrava "público" e "quem mais estuda" sem sentido.
3. Na página do item, as notas só eram gravadas no botão Salvar, que ficava no fim da página. Quem saía antes perdia o texto.

## Decisão

1. **Continuar:** no topo de Coleções (o início) e de Itens, aparecem os 3 itens em andamento estudados por último, cada um com um botão ⏱ que liga o cronômetro. Se faltarem itens, a lista é completada com itens "Estudando" ainda sem sessão. Ficam de fora os arquivados, concluídos e abandonados.
2. **`AT_SOCIAL=0`:** desliga o recurso `social` no modo web, como o modo desktop já faz. Somem feed, perfis, pessoas e seguir.
3. **Salvamento automático:** o formulário do item é enviado 1,2 s depois que a pessoa para de digitar, e também ao trocar de aba ou sair da página. O envio usa o cabeçalho `X-Salvamento: automatico`, e a view responde em JSON. A página mostra "Salvo ✓ hh:mm" ou o erro. O botão Salvar continua funcionando sem JavaScript e agora permanece na página do item.

## Consequências

- Retomar o estudo leva um toque a partir do início.
- Com `AT_SOCIAL=0`, a barra de navegação fica com Coleções, Itens, Cartões e Progresso.
- Mudanças em posição ou total digitadas pela metade podem ser salvas num estado intermediário. Como o envio espera 1,2 s, isso é raro, e o valor final sobrescreve o anterior.

## Anotar durante a sessão (2026-12-02)

A nota da sessão só podia ser escrita ao parar o cronômetro. Agora a barra do cronômetro tem um botão 📝, que abre um campo de anotações. O texto é salvo sozinho em `Cronometro.nota`, 0,8 s depois de parar de digitar. Ao tocar em "Parar", o campo "o que estudou" já vem preenchido com essas anotações. Parar pela IA (MCP), sem informar nota, usa o rascunho.

A nota de uma sessão passou de 500 para 2.000 caracteres. Um ponto ciano no 📝 indica que já há anotação.

## "Parar" congela o tempo; anotações só no 📝 (2026-12-02)

Antes, "Parar" só abria um painel: o tempo continuava contando e, para desistir, era preciso tocar de novo no botão, o que ninguém adivinhava. Além disso, a nota aparecia em dois lugares com nomes diferentes ("📝" e "o que estudou").

Agora:

- **"■ Parar" pausa o cronômetro na hora** e abre o painel de encerramento:
  - "Sessão de 25 min · 📝 2 linhas anotadas";
  - "Parei em", só para itens com total;
  - os botões **Salvar sessão**, **Descartar** e **▶ Continuar**.
- **Continuar** retoma o tempo de onde parou. Os minutos gastos decidindo não contam.
- Quem fecha o app com o painel aberto deixa a sessão **pausada**, não rodando.
- O estado "encerrando" fica na sessão do navegador. Ele é limpo ao continuar, ao salvar, ao descartar, ao iniciar outro cronômetro e ao usar Pausar.
- **Anotações da sessão** têm um lugar só, o 📝, que continua disponível com o painel aberto. O painel não tem mais a caixa de texto, e ao salvar a nota da sessão vem das anotações.

## Anotações estruturadas e diário do item (2026-12-02)

- As anotações das sessões usam o mesmo **Markdown** das notas do item: aparecem formatadas no Histórico, no diário e na exportação para Markdown/Obsidian.
- **Atalhos no 📝** (e em "Editar sessão"):
  - **❝ Trecho** insere `> ` e a referência de onde você está (`(p. 42)`, `(cap. 3)`, `(35%)`), tirada do "parei em";
  - **💡 Ideia** e **❓ Dúvida** inserem os emojis.
  - Cada atalho abre uma linha nova depois da linha atual. Depois de uma citação, entra uma linha em branco, para o Markdown não juntar a linha seguinte à citação.
- **Diário:** a aba Notas ganhou "Anotações das sessões", com todas as anotações do item em ordem, com data, tempo e "até onde". Vem aberto até 5 anotações.
- **Exportação:** o Markdown de coleção leva as anotações das sessões para o dono.
- Próximo passo possível: trechos como entidade própria (com página, busca e "virar cartão"), se o "❝ Trecho" for muito usado.

## Página do diário (2026-12-02)

Em `/meus/<id>/diario/`, acessada por "ver diário completo →" na aba Notas:

- **Tudo** mostra uma linha do tempo das sessões com anotação, agrupadas por mês, da mais recente para a mais antiga, com data, tempo e "até onde".
- **❝ Trechos**, **💡 Ideias** e **❓ Dúvidas** listam só aquele tipo, cada um com a data e a referência.
- **baixar .md** gera o diário inteiro num arquivo, para o Obsidian, uma resenha ou um fichamento.

A separação vem de `tracker/diario.py`, que lê as marcas que os atalhos do 📝 escrevem: linhas com `>`, `💡` e `❓`. O resto é texto livre da sessão. Não há modelo novo.

Dúvidas como pendências (marcar como resolvida) ficam para depois, porque exigem guardar estado por dúvida.
