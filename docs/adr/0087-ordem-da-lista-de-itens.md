# 0087. Ordem da lista de itens: por status e, em cada grupo, os cadastrados mais recentes

- Status: Aceita
- Data: 2026-12-08

## Contexto e problema

Nas visões Lista e Estante, os itens vinham pelo último mexido (`-atualizado_em`), sem olhar o
status. Um item em espera que recebia uma nota subia para o topo, à frente do que estava em
andamento. Na tabela, a ordenação por status punha "Em espera" em segundo lugar.

## Decisão

1. **Ordem padrão:** Em andamento, Quero fazer, Em espera, Concluído. Dentro de cada grupo, os
   cadastrados mais recentes primeiro (`-criado_em`). Vale para Lista, Estante e para a Tabela
   quando nenhuma coluna está escolhida (`servicos.ordem_padrao`).
2. **A ordenação "Status" da tabela usa a mesma sequência** (`_ORDEM_STATUS`).
3. **O Kanban não muda:** o status já separa as colunas, e cada coluna segue pelo último mexido.
4. Os concluídos ficam depois dos em espera, por escolha do usuário: o que foi terminado é
   histórico, e o que está em espera ainda pode voltar.

## Consequências

- Positivas: o que está em andamento fica sempre no topo; a ordem não muda só porque um item
  foi editado.
- Negativas: um item antigo em andamento fica abaixo de um recém-cadastrado do mesmo grupo,
  mesmo que tenha sido estudado ontem. O bloco "Continuar" segue mostrando o último estudado.
