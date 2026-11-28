# 0009. Metadados pelo Crossref e itens só com título

- **Status:** Aceita (item sem link em 2026-11-28)
- **Data:** 2026-11-27

## Contexto

Cadastrar título, autores e ano à mão desestimula o uso. A maior parte do material acadêmico tem DOI. Mas há material sem link nenhum: livro impresso, apostila, disciplina presencial.

## Decisão

Ao cadastrar por DOI, buscar os metadados no **Crossref** (tempo limite de 5 s). Se o Crossref falhar, o item é salvo com o que a pessoa informou. O tipo do Crossref é mapeado para os tipos do sistema (artigo, livro, capítulo, tese…). Sem DOI, aceitar URL (só http/https) com título; sem nada, aceitar **só o título**. O Crossref não distingue dissertação de tese: entra como tese e pode ser corrigido.

## Consequências

- Cadastro rápido no caso comum; o sistema continua funcionando sem internet externa.
- URLs que não são http(s) são recusadas, para evitar links `javascript:` nas páginas públicas.
- Nos testes, o Crossref é substituído por uma função falsa (sem rede).

## Alternativas consideradas

- **OpenAlex ou Semantic Scholar:** boas opções futuras para itens sem DOI; o Crossref é a fonte oficial dos DOIs.
