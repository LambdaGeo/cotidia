# 0036: Início pela biblioteca (Itens)

- Status: substituído pelo ADR 0041 (antes: substituía a parte "página inicial" do ADR 0029)
- Data: 2026-12-01

## Contexto

O ADR 0029 levou o início para Coleções porque a lista de itens crescia sem formas boas de navegar. Com a faixa de tipos, o filtro lembrado e a estante (ADR 0035), Itens passou a funcionar como uma biblioteca, e é por ali que se procura "o que estou lendo".

## Decisão

- `/` e o login levam a **Itens**, que reabre no último filtro.
- Na navegação, Itens volta a ser a primeira aba.
- O bloco **Continuar** (ADR 0030) sai de Coleções e vai para o topo de Itens, para que retomar o estudo continue a um toque a partir do início.

## Consequências

- Coleções continua como a forma de organizar trilhas e projetos, a um toque na barra de navegação.
- O ícone do app instalado (que abre `/`) passa a abrir em Itens sem precisar ser reinstalado.
