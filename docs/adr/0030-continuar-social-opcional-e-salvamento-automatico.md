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
