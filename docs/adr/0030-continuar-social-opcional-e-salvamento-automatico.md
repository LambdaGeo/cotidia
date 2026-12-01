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
