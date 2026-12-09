# 0089. Seleção de vários: "Selecionar" vira "Cancelar" no mesmo lugar

- Status: Aceita
- Data: 2026-12-09

## Contexto e problema

A seleção de vários (ADRs 0045, 0055 e 0060) entrava por um "☑" e saía por um "✕" na barra de
baixo. Na Biblioteca no computador, o ☑ era um caractere solto, sem rótulo, afastado da lupa e
do "Lista ▾" por uma margem automática. Ele parecia uma caixa marcada, não um botão, e era o
"emoji no lugar de ícone ou de palavra" que a linguagem visual evita (seção 3.6). Para sair, o
✕ ficava longe de onde se entrou e, ao lado de "3 selecionados", não deixava claro se fechava o
modo ou só desmarcava.

## Opções consideradas

1. Botão de texto "Selecionar" que vira "Cancelar" no mesmo lugar, com o cabeçalho do modo no
   lugar da linha de ferramentas (padrão do iOS em Fotos, Arquivos e Mail, e da barra de topo
   contextual do Material em Google Fotos, Drive e Gmail).
2. Só trocar ☑ e ✕ por palavras, sem mexer no layout.
3. Caixas de seleção sempre visíveis em cada linha, como no Gmail.

## Decisão

Opção 1, escolhida pelo autor.

1. **Entrar:** um botão de texto "Selecionar", no formato de pílula do "Lista ▾". No
   computador, fica ao lado da lupa e do "Lista ▾"; no celular, continua no menu da visão como
   "Selecionar vários". Em Cartões e Sessões, fica sozinho à direita, acima da lista. Segurar uma
   capa, um cartão ou uma sessão continua entrando no modo.
2. **No modo:** a linha de ferramentas (filtros, lupa, visão) some e dá lugar a
   "Selecionar todos … Cancelar" (`_cabecalho_selecao.html`), com o "Cancelar" onde estava o
   "Selecionar". Ao rolar, essa linha fica presa logo abaixo do cabeçalho do app.
3. **Barra de baixo:** só o contador e as ações (Arquivar, Status…, Coleção…, Remover…), ao
   alcance do polegar. O ✕ e o "todos" saem dela.
4. **Sair:** "Cancelar", o botão voltar do celular e, agora, Esc no computador.
5. A Biblioteca ganha "Selecionar todos", que antes só Cartões e Sessões tinham.

## Consequências

- Positivas: entra-se e sai-se pelo mesmo lugar, com palavras; o modo muda o topo da tela, o
  que deixa claro que se está selecionando. As três telas usam o mesmo cabeçalho.
- Negativas: o botão de texto ocupa mais espaço que o ☑ na linha da Biblioteca no computador.
- Opção 3 descartada: caixas sempre visíveis poluem a lista para uma ação rara.

## Adendo (2026-12-09): fundo em vez de borda na Lista

Na Lista, as linhas ficam coladas, e a borda azul de uma linha marcada encostava na da
vizinha. Agora a linha marcada ganha fundo azul-claro (`--acento-claro`), sem borda, como já
era em Sessões e como fazem o Gmail e o Drive. O círculo com ✓ continua. Na Estante, onde as
capas ficam separadas, a borda continua.

## Adendo (2026-12-09): a lupa não sai da linha

Ao abrir a busca, a lupa e os campos, que estavam no mesmo `<details>`, pulavam juntos para uma
linha própria; a lupa ficava sozinha acima dos campos e o "Selecionar" ia parar entre os filtros
de status. Agora os campos ficam fora do `<details>`: a lupa fica no lugar (destacada em
azul-claro enquanto a busca está aberta) e só os campos abrem numa linha inteira embaixo, via
`:has(details.busca[open])`. Sem JavaScript, continua funcionando. Vale no computador e no celular.
