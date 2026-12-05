# 0062 — Quinta rodada de usabilidade

- Status: aceito
- Data: 2026-12-05

## Contexto

Nova passada depois do Caderno (ADR 0061) e da coleção sem tipo (ADR 0059), agora
seguindo o caminho de uma sessão: começar, anotar, parar.

## Decisão

1. **Anotar durante a sessão**: com o painel aberto, o ✎ some (o "fechar" fica embaixo) e
   os atalhos e o campo vêm logo abaixo da linha do tempo, sem um botão sozinho no meio.
2. **Ao parar**: o ícone de pausado é SVG (a fonte trocava ⏸ por um traço); o campo de
   minutos começa em 1 e não aceita 0 (sessão de 0 min era descartada sem avisar); o "·"
   solto antes de "sem anotações" saiu.
3. **Caderno**: o "→ cartão" em linha própria depois de cada trecho, ideia e dúvida vira um
   "+ cartão" discreto na mesma linha do bloco. Nos filtros (Trechos, Ideias, Dúvidas)
   continua junto da data.
4. **Horas redondas**: "3h" em vez de "3h00", no servidor e no contador do cronômetro.
5. **Item com sessão rodando**: sai a frase "Sessão em andamento: pause ou pare na barra
   amarela", que repetia a barra.
