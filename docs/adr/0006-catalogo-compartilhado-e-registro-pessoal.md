# 0006. Catálogo compartilhado (Item) separado do registro pessoal (Registro)

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto

Várias pessoas estudam o mesmo artigo. Se cada uma tiver sua própria cópia dos metadados, não há como somar avaliações nem mostrar "quem também está lendo isto".

## Decisão

Separar o **Item** (catálogo: título, autores, ano, tipo, DOI, URL), compartilhado por todos, do **Registro** (a relação de uma pessoa com o item: estado, avaliação, notas, tópicos, visibilidade). Um item é reaproveitado pelo **DOI**; sem DOI, pela **URL**; itens só com título não são deduplicados. Um registro por pessoa e item. Só quem cadastrou o item pode corrigir seus metadados.

## Consequências

- Média de avaliações públicas e lista de quem registrou o item publicamente (página do item).
- Uma correção de metadados vale para todos que registraram o item; a página de edição avisa isso.
- Tópicos ficam no registro, não no item: cada pessoa classifica do seu jeito.

## Alternativas consideradas

- **Cópia por pessoa:** mais simples, mas perde a dimensão social.
- **Edição colaborativa do catálogo (estilo wiki):** exigiria moderação e histórico de versões.

## Adendo: escolher tópicos já usados (2026-12-03)

O campo de tópicos era só texto ("separados por vírgula"), e isso criava quase-duplicatas, como "inglês" e "english". Agora, abaixo do campo (no item e nos cartões), aparecem como fichas os tópicos que a própria pessoa já usa em itens e cartões, os mais usados primeiro (até 40). Um toque põe ou tira o tópico do texto, e a ficha mostra ✓ quando ele já está no item. Para criar um tópico novo, basta escrever no campo. Tópicos de outras pessoas não aparecem. Sem JavaScript, fica só o texto.

O formulário de cartão ganhou ids próprios (`cartao_*`), porque na página do item ele convive com o formulário do registro e os dois tinham `id_topicos_texto`.

Revisão (mesmo dia): as fichas não escalavam, porque com o tempo virariam dezenas na tela. Agora aparecem **no máximo 6 sugestões**:

- **Com o campo vazio:** primeiro as do contexto do item (os tópicos dele, os dos cartões dele e os dos itens das mesmas coleções), depois as mais usadas.
- **Ao digitar:** só as que combinam com o trecho depois da última vírgula, ignorando acentos.
- **Quando nada é igual:** aparece **"+ criar …"**.
- **Ao tocar numa sugestão:** ela entra no texto. As já escolhidas saem da lista.

A lista completa (até 200) vai no HTML como JSON, e o filtro roda no navegador, sem idas ao servidor. Funciona igual com 10 ou 300 tópicos.
