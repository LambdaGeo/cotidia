# 0013. Sessões de estudo, com cronômetro e lançamento manual

- **Status:** Aceita
- **Data:** 2026-11-27
- **Relacionadas:** 0012

## Contexto

Ofensiva, tempo por item e dashboard dependem de saber quando e por quanto tempo se estudou. Se registrar der trabalho, ninguém registra.

## Decisão

Registrar **sessões** (item, data, minutos, nota curta) por três caminhos: **cronômetro** (um por pessoa, visível no topo de todas as páginas), **lançamento manual** e **MCP**. Regras: ligar o cronômetro em outro item encerra e salva o anterior; menos de 1 minuto é descartado; acima de 12 h é limitado (cronômetro esquecido); não se lança sessão no futuro.

## Consequências

- O dashboard (Progresso) sai das sessões: minutos por semana, por item, por tópico e por coleção.
- Um item com vários tópicos conta o tempo em cada tópico.
- O sistema mede tempo de estudo, não tempo de trabalho em geral.

## Alternativas consideradas

- **Só lançamento manual:** menos preciso e mais esquecido.
- **Integração com Pomodoro/Toggl:** fora do escopo do MVP.
