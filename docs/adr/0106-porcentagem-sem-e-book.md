# 0106. "Medir em: porcentagem", sem "(e-book)"

- **Status:** Aceita
- **Data:** 2026-12-11
- **Relacionadas:** 0024 (progresso dentro do item), 0025 (ISBN e medida escolhida), 0034 (novo por atalhos)

## Contexto

A opção de medida `percentual` aparecia como "porcentagem (e-book)" no campo "medir em". Ela
nasceu para e-books (ADR 0025), mas serve para outros itens: cursos como o Busuu mostram o
avanço só em porcentagem. Ao cadastrar um curso assim, o "(e-book)" sugeria que a opção não
era para ele.

## Decisão

O rótulo passa a ser só **"porcentagem"**. O valor guardado (`percentual`) não muda, e o
total continua fixo em 100. A ajuda do campo diz que a porcentagem serve para e-books e cursos
que mostram o avanço em %, e que no Kindle há também posições. O atalho "E-book" de "+ Novo"
já mostrava "porcentagem" e continua igual.

## Consequências

- Uma migração só de rótulo e ajuda (`0049_medida_porcentagem`), sem mudança nos dados.
- A contagem do atalho "E-book" (ADR 0034) ainda considera livros medidos em porcentagem ou
  posições; cursos em porcentagem não entram nela, porque são de outro tipo.
