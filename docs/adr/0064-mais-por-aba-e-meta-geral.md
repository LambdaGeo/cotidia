# 0064 — Um + por aba e a meta "Geral"

- Status: Aceita
- Data: 2026-12-05

## Contexto

A sexta análise de usabilidade apontou dois pontos de vocabulário e de entrada:

- a meta principal se chamava **"Tudo"**, a mesma palavra dos filtros ("Tudo ▾", "Todos");
  a linha "Tudo: 3 de 4 dias" não dizia que era a meta que segue a ofensiva;
- o botão **+** flutuante só existia na Biblioteca. O Início tinha um link "+ Novo item" no
  fim, os Cartões um "+ Novo cartão" recolhido no topo, e o Progresso não tinha como lançar
  uma sessão feita sem o cronômetro, a não ser abrindo o item.

Também: o calendário do Ano cortava a primeira coluna, os títulos de "Onde foi o seu tempo"
quebravam em três linhas e os cartões de "Continuar" ficavam estreitos no computador.

## Decisão

1. A meta principal passa a se chamar **Geral** ("meta geral", "Até N além da geral").
   Filtros continuam "Tudo"/"Todos": filtro mostra, meta cobra.
2. **Um + por aba**, que cria o que a aba mostra:

   | Onde | O + cria |
   |---|---|
   | Início | item (abre o formulário da Biblioteca) |
   | Biblioteca | item; em Coleções, coleção |
   | Uma coleção | item nesta coleção |
   | Caderno (Diário e Cartões) | cartão |
   | Progresso (Semana, Ano, Sessões) | sessão feita, escolhendo o item |

   No celular é o botão flutuante; no computador, um botão "+ …" ao lado do título. O link
   "+ Novo item" do Início fica só no computador, e o "+ Novo cartão" dos Cartões só abre
   pelo + (padrão `via-fab`).
3. Nova página **Lançar uma sessão feita** (`sessoes/nova/`): item (em andamento primeiro,
   depois pela sessão mais recente; sem concluídos nem arquivados), minutos, dia (hoje por
   padrão, atalhos hoje · ontem, sem futuro) e anotação. Usa `estudo.registrar_sessao`.
4. Ajustes visuais: calendário alinhado à semana e legenda numa linha; títulos do ranking
   numa linha com reticências; "Continuar" dividindo a largura no computador.

## Consequências

- Um gesto só para criar, em qualquer aba, e o que ele cria é previsível pelo lugar.
- Lançar "30 min de Busuu ontem" vira um passo, sem procurar o item.
- O + do Caderno cria cartão, não anotação: anotação continua presa à sessão (ADR 0061).
