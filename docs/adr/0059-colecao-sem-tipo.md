# 0059 — Coleção sem tipo

- Status: aceito (substitui os tipos da ADR 0010, a situação da ADR 0011 e a ADR 0058)
- Data: 2026-12-05

## Contexto

A coleção tinha dois tipos: **trilha** (números, subir/descer, progresso) e **projeto**
(situação do recurso — em avaliação, em uso, descartada — e BibTeX). Olhando o que cada
tipo ligava, quase tudo fazia sentido em qualquer coleção, e um caso comum não cabia em
nenhum: "Inglês" (Busuu, Duolingo, Gemini) não é caminho nem projeto. O tipo só obrigava
a decidir, na criação, algo que não precisava ser decidido. A numeração na coleção "Inglês"
passou despercebida no uso.

## Decisão

- Só existe **Coleção**. Criar pede o nome (descrição opcional).
- Toda coleção tem: ordem manual (subir/descer) e números, seções, progresso ("3 de 5
  concluídos", sem práticas nem arquivados), Kanban por status e exportação Markdown.
- **BibTeX** aparece no ⋯ quando a coleção tem artigos, livros, capítulos, teses,
  documentação ou repositórios.
- A **situação** sai. O que ela fazia vira:
  - "Descartada" → tirar da coleção ou arquivar;
  - "Em uso" × "Em avaliação" → seções com o nome que você quiser ("Usadas no artigo",
    "Candidatas");
  - o porquê → a nota no contexto.
- **Migração** (`0035_colecao_sem_tipo`): nas coleções do tipo projeto em que havia mais de
  uma situação, os itens sem seção vão para seções "Em uso", "Em avaliação" e
  "Descartados"; os que já tinham seção a mantêm e ganham "Situação no projeto: …" na
  nota. Depois, os campos `Colecao.tipo` e `Entrada.situacao` são apagados.
- **Importação** de arquivos antigos: `tipo` é ignorado; situação "em uso" ou "descartada"
  vira a linha "Situação no projeto: …" na nota.
- MCP: `criar_colecao` sem `tipo`; `adicionar_a_colecao` sem `situacao` (use `secao`).

## Consequências

- Menos uma decisão ao criar e menos conceitos para explicar e traduzir.
- Perde-se o Kanban pela situação do recurso; o Kanban da coleção é por status.
