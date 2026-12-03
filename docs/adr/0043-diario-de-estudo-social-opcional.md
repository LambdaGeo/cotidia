# 0043: Diário e hábito de estudo; social opcional

- Status: aceito (revisa a visão do TCC e a da arquitetura)
- Data: 2026-12-03

## Contexto

A ideia original, no TCC (BICT/UFMA, 2022), era uma **rede social de estudantes**: uma vitrine para quem ainda não tinha currículo para o LinkedIn nem perfil no ResearchGate. Nas primeiras versões, o README falava em "Goodreads para estudos acadêmicos… e uma camada social".

O uso real foi para outro lado. O que mais se usa é o hábito diário (Duolingo, Busuu, conversação com IA), o cronômetro, as anotações durante a leitura, o diário de leitura e os cartões com revisão espaçada. A lista Hoje (ADR 0041) virou a porta de entrada. Ao mesmo tempo, a vitrine profissional tem lugar melhor: o LinkedIn serve como vitrine mesmo para quem ainda está construindo o currículo.

## Decisão

O Cotidia é um **diário e um hábito de estudo pessoal**.

- **O núcleo funciona sozinho**, sem rede: biblioteca, sessões e cronômetro, hábito e lista Hoje, anotações e diário, cartões e revisão, progresso e exportações.
- **O social é opcional e tem papel limitado**: descobrir coisas interessantes para estudar e ver o que outras pessoas estão estudando. Não é vitrine nem currículo, e o app não deve empurrar a pessoa a publicar.
- **Lançado, ele é um serviço único e social**: cada pessoa tem sua conta, e o social vem ligado. Mesmo assim, uma conta com a biblioteca toda privada é um uso completo e esperado, não um modo reduzido. Tudo nasce privado, e publicar é sempre escolha de cada item ou coleção.
- **Valor para uma pessoa só primeiro, rede depois.** A ideia do TCC dependia de muita gente para ter valor: uma rede social vazia não atrai ninguém, o problema da partida a frio (*cold start*). Aqui a pessoa entra pela ferramenta, e o social ganha valor conforme a rede cresce (*come for the tool, stay for the network*, o caminho de Goodreads, Strava e Letterboxd).
- **O recurso `social` (`AT_SOCIAL`, ADR 0030) continua existindo**, para instalações de uso pessoal ou de teste, como a VM atual. Não é o modo de lançamento.

## Consequências

- Novas funções são julgadas primeiro por servirem ao estudo diário de uma pessoa. Funções sociais só entram se ajudarem a descobrir o que estudar.
- O README e a arquitetura passam a descrever o produto assim. O TCC fica registrado como origem da ideia.
- `AT_SOCIAL` continua ligado por padrão, porque é o modo do lançamento.
- Para medir a saúde do produto, importa mais quantas pessoas usam sozinhas e voltam todo dia (a lista Hoje, as revisões) do que quantas se seguem.
