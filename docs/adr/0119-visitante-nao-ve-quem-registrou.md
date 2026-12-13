# 0119. Visitante não vê quem registrou um item nem quem montou uma coleção

- **Status:** Aceita
- **Data:** 2026-12-13
- **Relacionadas:** 0088 (páginas de autor e de veículo), 0090 (minhas publicações), 0096
  (catálogo visível), 0105 (notas privadas), 0117 (perfil só com login)

## Contexto

A ADR 0117 fechou o perfil, Pessoas e seguidores para quem não entrou, mas deixou abertas as
páginas de item, coleção, autor e veículo, que servem de vitrine do catálogo. Elas ainda
ligavam pessoas a obras para qualquer visitante:

- a página do item lista "Quem registrou publicamente", com o @ de cada pessoa;
- a coleção pública mostra "De @fulano";
- a página do autor que alguém marcou como "Sou eu" mostra "No Cotidia:" com o nome completo
  da conta;
- o Markdown exportado de uma coleção pública assina "@fulano" no rodapé.

Com o Funnel ligado, o visitante é a internet inteira. Saber quem estuda o quê é dado pessoal,
e a avaliação pelo roteiro de segurança e LGPD apontou a página do item como o único ponto a
tratar antes de qualquer abertura. As páginas de veículo e as listas do autor já mostram só
números ("3 pessoas estudam"), sem nomes.

## Decisão

Para quem não entrou, as páginas abertas mostram as obras e os números, nunca as pessoas.
Com login, tudo segue como antes.

1. **Página do item:** no lugar da lista, uma frase com quantas pessoas registraram a obra em
   público e o link "Entre para ver quem". A média das avaliações públicas continua.
2. **Coleção pública:** o "De @fulano" some para o visitante. Itens, seções e notas da
   coleção continuam, porque foram publicados para serem lidos.
3. **Autor:** o "No Cotidia:" com a conta ligada ao autor some para o visitante. O nome do
   autor e o ORCID são dados bibliográficos e continuam.
4. **Markdown da coleção:** baixado por visitante, o rodapé fica "Exportado do Cotidia", sem
   o @. O BibTeX nunca levou nome de usuário.

## Consequências

- O catálogo continua servindo de vitrine: dá para mandar o link de uma obra ou de uma
  coleção para quem não tem conta.
- Quem tem conta continua vendo quem registrou e chega ao perfil, que já pede login.
- `tests/test_visitante_sem_nomes.py` abre as quatro páginas sem login e falha se aparecer um
  @, um link de perfil ou o nome de uma conta.
- Página nova aberta a visitante precisa seguir a mesma regra: números sim, pessoas não.

## Alternativas consideradas

- **Página do item só com login:** mais simples, mas fecha também o catálogo, que hoje pode
  servir de vitrine do app.
- **Só amigos, mesmo com login:** mais restrito, e pede mais trabalho; com login a regra do
  registro público (ADR 0096) já basta.
- **Esconder também a contagem:** o número não identifica ninguém e mostra que a obra é
  estudada, como já fazem as páginas de autor e de veículo.
