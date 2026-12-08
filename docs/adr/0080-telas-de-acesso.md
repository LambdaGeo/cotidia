# 0080 — Telas de entrar e criar conta: marca, frase e mostrar senha

- Status: Aceita
- Data: 2026-12-08

## Contexto

As telas de entrar e criar conta eram um formulário solto num cartão pequeno: nada dizia o
que o Cotidia é, e quem chega pela primeira vez (um amigo, um filho) via uma tela de sistema
qualquer. No topo, "Pessoas · Entrar · Criar conta" (um link para a própria página e a lista
de pessoas antes de entrar); botão pequeno à esquerda; rótulos com dois-pontos; sem mostrar
senha; sem caminho para senha esquecida; no cadastro, "Usuário" e "Nome" sem explicação e as
regras de senha só depois do erro.

## Decisão

- **Marca e frase**: símbolo grande, "Cotidia", o título **"Anote, acompanhe, estude junto."**
  e a linha "Seu diário de estudo. Constância que se vê, motivação que se divide.". A
  ilustração são as bolinhas da semana (você e um amigo), a linguagem visual do próprio app.
- **Computador**: duas colunas; à esquerda a marca e três linhas com ícone (Anote, Acompanhe,
  Estude junto); à direita o formulário.
- **Celular**: o topo some (a marca já está na página); Entrar e Criar conta em largura total.
- **Topo**: sem os links de visitante nas telas de acesso.
- **Mostrar senha**: olho dentro de todo campo de senha (entrar, criar conta, trocar senha);
  ao enviar, volta a esconder. Olho e não cadeado: é o símbolo que se reconhece (lei de Jakob).
- **Criar conta sem confirmação de senha**: o olho substitui o segundo campo; as regras do
  Django continuam valendo sobre o único campo. Ajuda visível em cada campo.
- **Senha esquecida**: "Fale com quem administra este Cotidia" (o app não tem e-mail).
- Logo do topo extraído para `_logo.html`, reaproveitado na tela.
