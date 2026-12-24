# 0129. Prazo do item em Detalhes e nos Prazos do Início

- **Status:** Proposta
- **Data:** 2026-12-24
- **Relacionadas:** 0107 (meta "terminar até"), 0127 e seu adendo (seção com data; Prazos no Início), 0114 (Produzindo)

## Contexto

A linha recolhida de Prazos no Início (adendo à ADR 0127) mostra só as seções com data. Para dar
prazo a um livro, mesmo que seja para ler, era preciso montar uma coleção com uma seção. O item já
tinha `Registro.terminar_ate` (ADR 0107), mas só aparecia no Estudo de itens com progresso medido
("definir prazo") e não ia para lugar nenhum fora da página do item.

## Decisão

1. **Um lugar para editar.** O campo vira "Quero terminar até" em Detalhes, no recolhível que passa
   a se chamar "Datas e prazo", ao lado do início e da conclusão (que guardam o que aconteceu; o
   prazo é o que a pessoa quer). Vale para qualquer item, para ler ou para produzir. Entra no
   mesmo salvamento automático dos outros campos; data vazia tira o prazo. Fechado, o resumo diz
   "Datas e prazo · até 31/01" enquanto o item não está concluído.
2. **No Estudo, só o atalho.** Em itens com progresso medido, "definir prazo" (ou "Prazo: terminar
   até … Alterar") continua à vista (ADR 0107), mas leva a Datas e prazo em vez de abrir um segundo
   formulário. A frase do ritmo ("uns 7% por semana") fica como estava.
3. **Nos Prazos do Início.** Seções e itens entram juntos, pela data (no mesmo dia, a seção
   primeiro), no máximo 5. A linha do item tem o título, o tipo (ou "Produzindo") no lugar da
   coleção, a data e a porcentagem quando o progresso é medido, e leva à página do item. Concluído
   antes da data aparece em verde, "concluído", até a data chegar; depois sai. Data passada sem
   concluir vai para a linha discreta do fim: "Era até 20/12: Livro. Marcar nova data", que abre
   Datas e prazo. "Mais N nas coleções" só quando as que não couberam são todas seções; senão,
   "E mais N depois destes", sem link. Arquivados ficam de fora.
4. **Só a pessoa vê.** O prazo não aparece no perfil, na página pública do item, em coleção pública
   nem para amigos. Sem aviso, notificação ou destaque fora da linha recolhida.
5. **Prazo que passou não trava.** Mudar para uma data no passado continua recusado (ADR 0107), mas
   um prazo que já passou segue salvo junto quando a pessoa edita outra coisa. O campo só tem
   `min` (hoje) quando o prazo atual não passou.

## Consequências

- Sem migração: o campo é o mesmo da ADR 0107. Exportação e importação já levavam o prazo.
- A rota `meta_de_prazo` continua (o formulário do Estudo saiu, mas ela não atrapalha e os testes
  a usam).
- O cálculo fica em `colecoes.prazos_do_inicio`, agora com seções e itens; `Prazos.mais` vira lista.

## Adendo (24/12): início e conclusão como texto

No servidor, "Conclusão" vazia ao lado de "Quero terminar até" confundiu: as duas pareciam campos
para preencher. As datas de início e conclusão já eram automáticas (ADR 0024), então viram texto
("Começou em 14/12/2026 · concluído em 24/12/2026."), com "corrigir as datas" (ou "pôr a data à
mão", quando não há nenhuma) abrindo os campos. "Quero terminar até" passa a ser o primeiro e único
campo à vista em Datas e prazo. O campo de conclusão só aparece em item concluído, porque fora disso
a conclusão é apagada de todo jeito.
