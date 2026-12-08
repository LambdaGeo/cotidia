# 0085. Coleções como prateleiras, com "Sem coleção" para organizar

- Status: Aceita
- Data: 2026-12-08

## Contexto e problema

A aba Coleções era a última tela principal no visual antigo: cartões com borda, "4 itens ·
pública" e ⏱. Ela não mostrava o que havia dentro de cada coleção nem como iam os itens. Só
as coleções com sessão na semana mostravam atividade, a coleção vazia dizia apenas "0 itens",
e mais da metade da tela ficava em branco. Também não havia como ver quais itens estavam fora
de qualquer coleção.

## Decisão

1. **Cada coleção é uma prateleira**:
   - o nome e, se for pública, o ícone do globo;
   - um resumo em frase ("4 itens: 2 em andamento, 1 concluído. 1h46 nesta semana, última
     sessão hoje.");
   - as capas pequenas, nas mesmas cores da Estante, com uma barra fina de progresso (ciano)
     ou de concluído (verde). Tocar numa capa abre o item.
2. **Toda coleção mostra atividade**: "Sem estudo nesta semana" e "Nenhuma sessão ainda"
   também contam.
3. **A coleção vazia** mostra um espaço tracejado que leva à Biblioteca em modo de seleção.
4. **"Sem coleção"** é uma prateleira discreta no fim, em cinza, sem globo nem atividade. Não
   conta arquivados nem práticas, que raramente pertencem a uma coleção; com elas, a prateleira
   nunca zeraria. "Organizar" abre a Biblioteca filtrada nesses itens e já em modo de seleção,
   onde "Coleção…" coloca vários de uma vez. A prateleira some quando não há itens soltos.
   Quem ainda não tem coleção vê a mesma prateleira como "Seus itens", com o convite para criar
   a primeira.
5. **O filtro de coleção da Biblioteca** ganha a opção "sem coleção" (`?colecao=nenhuma`).
6. **`?selecionar=1`** na Biblioteca abre direto o modo de seleção.
7. **No computador**, as capas quebram em linhas em vez de rolar para o lado.

## Adendo: lista compacta com muitas coleções

Cada prateleira mostra no máximo 10 capas; o resto vira "+N". A partir de 8 coleções
(`COMPACTA_A_PARTIR`), a página passa sozinha para uma lista compacta, uma linha por coleção:

- lombadas com as cores de até 5 capas (tracejado se a coleção estiver vazia);
- o nome e, se for pública, o globo;
- uma barra dividida pela situação dos itens: verde concluídos, ciano em andamento, ocre em
  espera, cinza quero fazer;
- "1 de 4 concluídos, 1h46 nesta semana".

"Sem coleção" vira a última linha, em cinza, e leva direto à seleção em lote.

## Consequências

- Positivas: a tela mostra o conteúdo e o andamento de cada coleção e dá um caminho curto para
  organizar o que está solto.
- Negativas: a página faz uma consulta a mais por coleção (capas e contagens). A lista compacta
  limita as capas a 5 e mantém a página curta, mas as consultas continuam uma por coleção.
