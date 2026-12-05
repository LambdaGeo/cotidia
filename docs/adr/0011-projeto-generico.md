# 0011. Projeto genérico, com situações Em avaliação, Em uso e Descartada

- **Status:** Aceita (revê parte de 0010)
- **Data:** 2026-11-28
- **Relacionadas:** 0010

## Contexto

O tipo "Projeto de escrita" tinha as situações Candidata, Citada e Descartada. Ao pensar no uso para desenvolvimento de software (documentação, bibliotecas, repositórios de referência), "citada" não fazia sentido. Criar um terceiro tipo duplicaria a estrutura só para mudar o vocabulário.

## Decisão

Renomear o tipo para **Projeto** (artigo, TCC, dissertação, software, disciplina) e as situações para **Em avaliação → Em uso → Descartada** (`avaliando`, `em_uso`, `descartada`). Uma migração converte os dados (candidata → avaliando, citada → em_uso) e é reversível.

## Consequências

- Um único vocabulário na tela, no código e no MCP.
- Perde-se a precisão de "citada" na escrita; a nota de contexto supre isso ("citado na seção 2").

## Alternativas consideradas

- **Terceiro tipo "Projeto de software":** mais tipos, mesma estrutura.
- **Mudar só os rótulos e manter os valores internos:** deixaria o código e a API do MCP com um vocabulário diferente da tela.

> **Substituída em parte pela [ADR 0059](0059-colecao-sem-tipo.md):** a coleção não tem mais tipo nem situação.
