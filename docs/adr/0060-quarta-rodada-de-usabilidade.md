# 0060 — Quarta rodada de usabilidade

- Status: aceito
- Data: 2026-12-05

## Contexto

Quarta passada pelas telas do celular (`docs/ux/analise-2026-12.md`). O app está maduro; o
que sobrou é acabamento.

## Decisão

1. **Conta em três cartões**: Perfil (com "Salvar" e "Ver meu perfil público"), Conectar IA
   (com uma frase do que é) e Backup (exportar e importar). O importar tem botão próprio
   "📄 Escolher arquivo" com o nome do arquivo ao lado, em vez do "Choose File" do
   navegador (que segue o idioma dele). Sem JavaScript, o campo nativo volta.
2. **Seleção de vários nos Cartões** (na lista de um grupo ou em "Ver todos"): segurar um
   cartão ou "☑ Selecionar vários"; a barra tem **todos**, um campo de tópico (com os
   tópicos existentes sugeridos) + **🏷️ Pôr**, e **Apagar…** (com confirmação). Pôr
   tópico acrescenta, não tira os que o cartão já tem. "todos/todas" também nas Sessões.
3. **Alvos de toque**: links de texto dentro de `main` ganham área vertical invisível
   (padding em elemento inline, com especificidade zero via `:where`), e pílulas que são
   links ganham uma área maior por um pseudo-elemento. O visual não muda.
4. **Ícones do cronômetro** no mesmo traço: ❚❚ (pausar), ✎ (anotar), ■ (parar), ▶
   (continuar), em fonte de sistema e sem variante emoji.
5. Menores:
   - em livros, cursos etc., "🎯 definir meta do hábito" vai para o fim da aba Estudo; em
     práticas ou com meta definida, fica no lugar;
   - a barra de progresso da coleção (e das seções, e da lista de coleções) só aparece
     quando há algo concluído; com 0, fica só o texto;
   - "+ meta de um tipo ou coleção · mudar uma meta" vira "+ meta · mudar";
   - no computador, "↗ Abrir …" deixa de ocupar a largura toda.

## Adendo: painel do tópico em lote

No uso, o campo de tópico com lista suspensa na barra foi ruim de escolher no celular, e
"🏷️ Pôr" não parecia o botão que confirma. Agora a barra tem só **🏷️ Tópico** e
**Apagar…**. "Tópico" abre um painel acima da barra: "Pôr um tópico nos 3 selecionados",
as **fichas** dos tópicos que já existem (um toque escolhe), um campo "ou escreva um novo"
e um **botão largo** que diz o que vai fazer: **Pôr "inglês"**. A contagem do painel
acompanha a seleção.

## Adendo: ícones do cronômetro em SVG

No Android, a fonte trocava "❚❚" por um quadrado cheio, e pausar ficou igual a parar.
Os ícones do cronômetro (pausar, continuar, anotar, parar) passaram a ser SVG desenhados
no próprio HTML, iguais em qualquer aparelho e fonte; o rótulo continua no `aria-label` e,
no computador, ao lado do ícone.
