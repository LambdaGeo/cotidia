# 0051 — Terceira rodada de usabilidade

- Status: aceito
- Data: 2026-12-04

## Contexto

A terceira passada (`docs/ux/analise-2026-12.md`) olhou o cronômetro rodando, Sessões,
Kanban, modo escuro e o computador. O contraste do texto secundário foi medido (5,6:1,
acima do mínimo de 4,5:1) e saiu da lista.

## Decisão

1. **Barra do cronômetro no celular numa linha só**: "⏱ 5 min em Designing…" (com
   reticências) e três botões quadrados ⏸ 📝 ■. Os rótulos ("Pausar", "Anotar", "Parar")
   aparecem no computador e ficam no `aria-label`. Ao abrir as anotações, o encerramento ou
   o aviso de esquecido, a barra volta a quebrar linhas. "📝" ganhou o rótulo "Anotar".
2. **Biblioteca no computador**: status, lupa, ☑ (selecionar vários) e o menu de visão numa
   linha. A troca de visão passa a ser o menu "Estante ▾" em qualquer tela (também na
   coleção). A busca fica recolhida até ser usada; aberta, os campos e o "Filtrar" ficam
   numa linha.
3. **Kanban no celular**: cada coluna ocupa ~82% da largura e encaixa ao rolar; dá para ver
   uma coluna inteira e a ponta da próxima.
4. **Sessões**: as do mesmo dia ficam numa lista só; o horário entra na linha dos minutos
   ("20 min · 17:22–17:42") e some quando não existe (nada de "sem hora").

## Consequências

- Com uma sessão rodando, o celular perde ~56 px no topo, não ~125.
- No computador as capas começam logo abaixo da linha de filtros.
