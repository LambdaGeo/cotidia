# 0108. Edição de prática sem ano e autores

- **Status:** Aceita (autores: substituída em parte pela 0110)
- **Data:** 2026-12-11
- **Relacionadas:** 0021 (autores e "onde" compartilhados), 0053 (prática medida em seções), 0066 (abrir o site do item pelo cronômetro)

## Contexto

Na tela "Dados do item", uma prática (Duolingo, conversa com IA) mostrava os mesmos campos de
um livro: Ano, Autores com a busca de autor e a ajuda sobre "Sobrenome, Nome", Onde, Categoria
e URL. Ano e autores não dizem nada de uma atividade contínua, e o formulário ficava longo no
celular. Em várias práticas o ano vinha preenchido sozinho (2026), sem significado.

## Decisão

1. Quando o tipo é **Prática**, a edição esconde **Ano** e **Autores** (com a busca de autor).
2. **Plataforma** continua: o campo "Onde" passa a se chamar "Plataforma" na prática, e a
   categoria segue sugerida como Plataforma. Serve quando o título não diz onde se pratica
   ("Inglês com IA" no Claude, por exemplo).
3. **URL** continua, com o rótulo "Link do app ou site", porque é ele que faz funcionar o
   botão de abrir do cronômetro (ADR 0066).
4. Os campos são escondidos com o atributo `hidden` (marcados com `data-ocultar="pratica"`) e
   **continuam no formulário**: ao salvar, os valores que já existiam voltam intactos. Quem
   muda o tipo de prática para curso vê de novo o ano e os autores que estavam lá.

Também foi considerado esconder Plataforma e Categoria, deixando só título, tipo e link.
Sergio preferiu manter a plataforma.

Curso e repositório não mudam: instrutores, mantenedores, ano e plataforma fazem sentido ali,
inclusive no BibTeX.

## Consequências

- Só o template `editar_item.html`, uma regra de CSS (`#form-item [hidden]`, porque `.grade`
  tem `display: grid` e anulava o `hidden`) e o rótulo da prática em `ROTULOS_POR_TIPO`.
- Nenhuma migração; nenhum dado é apagado.
- O formulário de "+ Novo" não muda: o atalho de prática já pede pouco.
