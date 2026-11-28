# 0019. Exportação em Markdown portátil (GitHub, MkDocs e Obsidian)

- **Status:** Proposta
- **Data:** 2026-11-28
- **Relacionadas:** 0018, 0020

## Contexto

Além do backup, a pessoa quer ler e publicar o que organizou: uma trilha num site MkDocs, as referências de um trabalho num README, as notas num cofre do Obsidian. O Obsidian tem sintaxes próprias (wikilinks `[[...]]`, callouts) que aparecem como texto cru no GitHub e no MkDocs.

## Decisão

Markdown é **só de exportação** (o JSON de 0018 continua sendo o formato de reimportação). Dois produtos:
1. **Uma coleção como documento:** trilha como checklist (`- [x]`/`- [ ]`) por seção; projeto como mapa de recursos por seção, com situação e nota de uso.
2. **Tudo como pasta de notas** (zip): um `.md` por item, com **cabeçalho YAML** (tipo, autores, ano, DOI, status, avaliação, tópicos como `tags`), um `.md` por coleção e um `index.md`.

Usar **links Markdown padrão** (`[título](arquivo.md)`), que o Obsidian também entende, e nomes de arquivo sem `\ / : * ? " < > | # ^ [ ]`. Visitantes de uma coleção pública exportam só os itens públicos.

## Consequências

- O mesmo arquivo abre bem no GitHub, no MkDocs e no Obsidian.
- Uma versão "100% Obsidian" (wikilinks, callouts) pode ser uma opção futura.

## Alternativas consideradas

- **Wikilinks do Obsidian:** melhor no Obsidian, quebrado nos outros lugares.
