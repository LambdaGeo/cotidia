# 0017. Boas-vindas pulável e cartão de primeiros passos

- **Status:** Aceita
- **Data:** 2026-11-28

## Contexto

Quem criava a conta caía numa lista vazia, sem entender o que o sistema faz de diferente nem descobrir coleções, meta, perfil e o MCP.

## Decisão

Depois do cadastro, uma tela de **boas-vindas** (uma vez, pulável) pergunta o que a pessoa estuda agora (já vira o primeiro item, como Estudando), seus interesses, quantos dias por semana quer estudar (vira a meta) e se o perfil é público (vira a visibilidade padrão). Em Meus itens, um cartão de **primeiros passos** lista o que falta experimentar; some quando tudo é feito ou quando a pessoa oculta.

## Consequências

- A pessoa sai do cadastro com algo na lista e as preferências definidas.
- Nada é obrigatório.

## Alternativas consideradas

- **Tutorial guiado por cima da interface:** mais caro de manter e mais intrusivo.
