# 0061 — Caderno: Diário e Cartões numa aba

- Status: aceito (muda a ADR 0041 na aba "Cartões")
- Data: 2026-12-05

## Contexto

As anotações das sessões só eram lidas por item (aba Anotações → Diário de leitura) ou
como detalhe em Progresso → Sessões, que é uma lista de tempo. Para um "diário de estudo",
o diário em si estava escondido. Os cartões tinham uma aba principal só para eles.

## Decisão

- A aba **Cartões** vira **Caderno** (em inglês, *Notebook*): o que você aprendeu. As quatro
  abas respondem a quatro perguntas: Início (o que faço hoje?), Biblioteca (o que estudo?),
  Caderno (o que aprendi?) e Progresso (quanto e com que constância?).
- O Caderno tem, no topo, **"N cartões para revisar · Revisar"** e duas abas:
  - **Diário** (padrão, `/caderno/`): só as sessões **com anotação**, de todos os itens, da
    mais recente para a mais antiga, agrupadas por dia, com o item e os minutos num
    cabeçalho pequeno. Filtros: Tudo · Trechos · Ideias · Dúvidas, período (3 meses, 1 ano,
    tudo) e item (`?item=`); "baixar .md".
  - **Cartões** (`/cartoes/`, como antes): grupos, lista, busca.
- **Ponte**: cada trecho, ideia ou dúvida do Diário tem **→ cartão**, que abre o cartão novo
  com o texto e o item como fonte (`novo_cartao?text=…&item=…`).
- **Início**: uma linha, só quando há anotação nos últimos 3 dias: "📖 Ontem você anotou em
  *Designing Data…* ›", que leva ao Caderno.
- **Sessões** continua no Progresso (é tempo). O Diário de leitura por item continua.
- Atalho do app instalado: "Caderno".
- Fica para depois: marcar uma dúvida como resolvida (e contar "dúvidas abertas").

## Adendo: editar a anotação pelo Diário

Cada anotação do Diário tem um **✎** no canto, que abre a sessão para editar (minutos, dia,
"parei em" e a anotação). Ao salvar ou apagar, volta para o Diário, no mesmo ponto
(`?next=` com `#s<id>`). A página de editar sessão passou a aceitar `next` em geral: vindo
de Progresso → Sessões, volta para Sessões; sem `next`, volta para o item, como antes.
