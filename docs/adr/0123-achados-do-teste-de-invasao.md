# 0123. Correções do teste de invasão de 19/12/2026

- **Status:** Aceita
- **Data:** 2026-12-19
- **Relacionadas:** 0098 (limite de login), 0099 (link de senha), 0117 (constância só para
  amigos), 0120 (termo), 0122 (vitrine fechável)

## Contexto

Um teste de invasão numa cópia local com a configuração da turma (scripts em
[scripts/teste-de-invasao](../../scripts/teste-de-invasao/README.md)) achou um problema médio e quatro baixos:

1. a página de uma coleção pública contava os itens privados dela e mostrava os minutos da
   semana a quem não era dono;
2. na rede da universidade, onde a turma sai pelo mesmo endereço, 5 senhas erradas de um
   colega pausavam o login de outro por 15 minutos;
3. HSTS desligado; 4. login de duas semanas; 5. /admin aberto a qualquer rede.

## Decisão

1. **Coleção pública:** para quem não é dono (colega ou visitante), o resumo conta só os itens
   que ele pode ver e não mostra o tempo de estudo. O dono continua vendo tudo.
2. **Aparelho conhecido:** quem entra com a senha certa, ou cria a senha pelo link, recebe um
   cookie assinado com o nome da conta (até 5 contas por navegador, para o laboratório). Com
   ele, as contagens por endereço e por conta não valem para essa conta naquele navegador;
   vale um limite próprio, de `AT_LOGIN_TENTATIVAS` erros, que só quem já entrou como ela
   consegue mexer. Navegador novo segue as regras da ADR 0098.
3. **Duração do login:** `AT_SESSAO_HORAS` (padrão 336, as duas semanas de antes). Para a
   turma, 12.
4. **HSTS e /admin:** já eram variáveis (`AT_HSTS_SEGUNDOS`, `AT_ADMIN_REDES`); só mudam no
   `.env` do servidor.

## Consequências

- Um colega ainda consegue pausar o login de outra pessoa num navegador onde ela nunca entrou.
  Como o primeiro acesso é pelo link de criar senha, o celular ou computador de cada aluno já
  fica conhecido desde o início.
- O reteste achou uma sobra (B5): o limite dos aparelhos conhecidos conta por conta, então
  quem usa um computador onde a pessoa já entrou ainda pausa o login dela em todos os
  navegadores. Aceito em 19/12/2026: incomoda por 15 minutos, mas não mostra dados.
- Apagar os cookies do navegador volta às regras normais da ADR 0098.
- Testes: `test_colecao_publica_nao_conta_privados_nem_minutos` (colega e visitante) e, em
  `test_servidor.py`, o colega na mesma rede, o limite do aparelho conhecido, o cookie forjado,
  o link de senha marcando o aparelho e a duração do login.
