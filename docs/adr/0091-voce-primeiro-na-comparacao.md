# 0091. Comparação e desafio no perfil do amigo: "Você" sempre primeiro e com link

- Status: Aceita
- Data: 2026-12-09

## Contexto e problema

Na página do amigo, a comparação de minutos (ADR 0077) mostrava o amigo primeiro, nas barras e
na legenda, enquanto o cartão do desafio (ADR 0078) e a aba Amigos mostram "Você" primeiro. Além
disso, o nome do amigo era link para o perfil dele, mas "Você" não levava ao próprio perfil.

O dono do app perguntou se quem tem mais minutos (ou dias) deveria aparecer em cima.

## Opções consideradas

1. **"Você" sempre primeiro, com link (escolhida).** Ordem fixa em todo o app.
2. **Quem tem mais em cima, só no gráfico.** A legenda e as barras mudariam de ordem durante a
   semana.
3. **Quem tem mais em cima, no gráfico e no desafio.**
4. **Só o link**, mantendo a ordem de hoje.

## Decisão

- No gráfico de minutos, a barra "Você" (cinza) vem à esquerda em cada dia e "Você" é a
  primeira linha da legenda. A descrição para leitor de tela segue a mesma ordem.
- Na legenda, os dois nomes são links: "Você" para o próprio perfil e o nome do amigo para o
  perfil dele, na cor de acento, com área de toque de 32px.
- No cartão do desafio, "Você" também vira link para o próprio perfil, como o nome do amigo.

## Consequências

- Uma ordem só no app inteiro: Você, depois o amigo (Amigos, desafio, comparação).
- Ordenar por quem tem mais seria um ranking de duas pessoas, que as ADRs 0077 e 0078
  descartaram, e a ordem trocaria ao longo da semana, fazendo a pessoa procurar qual linha é a
  dela. Os totais ao lado da legenda já mostram quem estudou mais.
- As cores não mudam: amigo em acento, você em cinza.
