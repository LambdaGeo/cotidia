# 0100. Capa: sai a foto pessoal, e a lombada ganha a cor da capa oficial

- **Status:** Aceita
- **Data:** 2026-12-10
- **Relacionadas:** 0044 (capas), 0082 (Biblioteca: capas e lista), 0085 (Coleções), 0088 (página do autor)

## Contexto

A ADR 0082 ligou a Lista à Estante pela lombada: o mesmo livro tem a mesma cor nas duas. Essa
ligação quebrava justamente nos livros com imagem. Na Lista, a lombada dava lugar a uma
miniatura da frente da capa. Nas linhas compactas das Coleções, a lombada continuava com a cor
sorteada pelo título, que não tinha nada a ver com a foto (um livro de capa verde-escura podia
aparecer como uma lombada cor de tijolo). E ninguém tem fotos da frente e da lombada de cada
livro.

A capa tinha duas origens (ADR 0044): a **oficial**, baixada sozinha da Open Library pelo
ISBN, igual para todos, e a **pessoal**, por foto, galeria ou link da internet, que só o dono
via. A pessoal era a parte mais cara: baixar a imagem por link exigia a proteção contra SSRF
(endereços internos, redirecionamentos, `og:image`), a foto não entrava no backup em JSON e
ninguém mais a enxergava.

## Decisão

1. **Sai a capa pessoal.** Saem a tela "Trocar capa" (foto, galeria e link), as rotas da tela e
   da imagem pessoal, o campo `Registro.capa` e o código de download por link (`endereco_publico`,
   `baixar_imagem`, `capa_por_link`). A migração apaga do disco as fotos que existiam, e esses
   itens voltam à capa oficial ou à gerada.
2. **A capa oficial dá a cor da lombada.** Ao baixar a capa da Open Library, o app reduz a
   imagem e pega a cor que mais ocupa a capa (`cor_da_lombada`, com o Pillow, que já era
   dependência). A cor fica em `Item.cor_capa`. A migração calcula a cor das capas que já existem.
3. **Contraste mínimo de 3:1 com o branco** (WCAG 1.4.11, componentes de interface). Uma capa
   clara demais (branca, amarela, ciano vivo) tem a cor escurecida aos poucos, sem mudar o matiz,
   até chegar lá.
4. **A lombada é sempre lombada.** Na Lista, no catálogo do autor e nas linhas compactas das
   Coleções, a lombada usa `cor_lombada`: a cor tirada da capa oficial, senão a cor gerada pelo
   título. A Estante e as prateleiras de Coleções continuam mostrando a frente da capa oficial.
5. No menu ⋯ do item, "Trocar capa" vira **"Buscar capa oficial"**, que só aparece quando o item
   tem ISBN e ainda não tem capa (ISBN corrigido depois, ou a Open Library fora do ar no cadastro).

## Consequências

- Positivas: o mesmo livro tem a mesma cor em todo lugar, com ou sem capa oficial, sem nenhum
  passo a mais. Sai a única rota em que o servidor buscava um endereço digitado pela pessoa
  (menos superfície para SSRF). O item "Backup com imagens" da ADR 0044 deixa de existir: a
  capa oficial é baixada de novo pelo ISBN.
- Negativas: apostilas, livros antigos e cursos sem ISBN ficam sempre com a capa gerada. As
  fotos pessoais que existiam são apagadas, e não há como recuperá-las. Se a Open Library tiver
  a capa errada para um ISBN, não dá mais para trocá-la por uma foto.
- A Lista perde a miniatura, que ajudava a reconhecer o livro pela imagem. Fica a cor, igual à
  da Estante.
