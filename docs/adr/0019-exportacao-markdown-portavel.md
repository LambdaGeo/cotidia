# 0019. Exportação em Markdown portátil (GitHub, MkDocs e Obsidian)

- **Status:** Aceita
- **Data:** 2026-11-28
- **Relacionadas:** 0018, 0020

## Contexto

Além do backup, a pessoa quer ler e publicar o que organizou: uma trilha num site MkDocs, as referências de um trabalho num README, as notas num cofre do Obsidian. O Obsidian tem sintaxes próprias (wikilinks `[[...]]`, callouts) que aparecem como texto cru no GitHub e no MkDocs.

## Decisão

Markdown é **só de exportação** (o JSON de 0018 continua sendo o formato de reimportação) e é **por coleção**: a conta inteira em Markdown não seria lida por ninguém; o backup completo é o JSON.

- **Uma página de exportação** com duas escolhas: o quê (tudo, ou as coleções marcadas) e o formato (JSON ou Markdown). A seleção vale também para o JSON: o arquivo parcial leva as coleções e os itens delas, com notas e sessões, sem perfil, meta e quem a pessoa segue, e se importa normalmente.
- **Cada coleção vira um documento:** trilha como checklist (`- [x]`/`- [ ]`) por seção, com o progresso no topo; projeto como lista de recursos por seção com a situação, e os descartados numa seção no fim. Cada item traz título com link, autores, ano e onde saiu; a nota da coleção e as notas pessoais vêm recuadas abaixo.
- **Uma coleção baixa um `.md`; várias (ou "tudo"), um `.zip`** com um arquivo por coleção e um `index.md`.
- A página da coleção tem "Exportar Markdown", ao lado do BibTeX.

Usar **links Markdown padrão** (`[título](arquivo.md)`), que o Obsidian também entende, e nomes de arquivo sem `\ / : * ? " < > | # ^ [ ]`. Visitantes de uma coleção pública exportam só os itens públicos, sem as notas pessoais do dono.

## Consequências

- O mesmo arquivo abre bem no GitHub, no MkDocs e no Obsidian.
- Uma versão "100% Obsidian" (wikilinks, callouts) pode ser uma opção futura.
- Um cofre com uma nota por item (cabeçalho YAML, tags) fica como opção futura, se fizer falta.

## Alternativas consideradas

- **Wikilinks do Obsidian:** melhor no Obsidian, quebrado nos outros lugares.
- **Pasta de notas com tudo (um `.md` por item):** descartada por ora; o caso de uso real é ler e publicar coleções.
