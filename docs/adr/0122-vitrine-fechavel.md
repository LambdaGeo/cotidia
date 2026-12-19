# 0122. Vitrine do catálogo fechável por servidor (AT_VITRINE)

- **Status:** Aceita
- **Data:** 2026-12-19
- **Relacionadas:** 0117 (perfil só com login), 0119 (visitante sem nomes), 0120 (termo de
  participação), 0121 (Leve seus dados)

## Contexto

A ADR 0119 deixou abertas a quem não entrou as páginas de item, autor, veículo e coleção
pública, com o BibTeX e o Markdown delas, como vitrine do catálogo. Elas mostram obras e
contagens, nunca quem estuda. Numa revisão das rotas abertas (19/12/2026), vimos que nenhuma
tela aberta leva até elas, mas que elas estão escondidas, não protegidas:

- alguém com login pode copiar o endereço e mandar; postado em lugar público, um buscador
  pode guardar a página, porque nada pede para não indexar;
- os endereços usam números em sequência (/colecoes/1/, /colecoes/2/): quem acha um consegue
  testar os seguintes e ler todas as coleções públicas, com as notas delas.

No servidor da turma (ADR 0120), ninguém de fora precisa da vitrine, e as coleções públicas
são de alunos que podem não imaginar que a internet inteira as lê.

## Decisão

1. `AT_VITRINE=0` fecha a vitrine: as seis páginas (item, autor, veículo, coleção, BibTeX e
   Markdown da coleção) levam quem não entrou à tela de entrar e voltam para a página depois
   do login. Com login, nada muda.
2. O padrão é `AT_VITRINE=1`, como hoje: o servidor pessoal continua com a vitrine.
3. No mesmo envio, "Leve seus dados" (ADR 0121) passou a pedir login: quem não entrou não tem
   dados para levar.

## Consequências

- No servidor da turma, `.env` com `AT_VITRINE=0` e `AT_CADASTRO=0`: sem login, só ficam
  abertos entrar, criar senha, /termo e os arquivos de instalação do app.
- `tests/test_vitrine.py` confere as seis páginas abertas por padrão, fechadas com a variável
  e abertas para quem entrou.
- Os números em sequência continuam; com a vitrine fechada, só quem tem conta consegue
  testá-los, e cada página já mostra só o que é público.

## Alternativas consideradas

- **Fechar a vitrine para todos:** mais simples, mas tira do servidor pessoal o link de obra
  que serve para mostrar o app.
- **Endereços com código aleatório no lugar do número:** resolve a sequência, mas muda todos
  os links e as migrações. Fica para quando a vitrine voltar a ser pública num servidor aberto.
