# Teste de invasão da configuração da turma (dezembro de 2026)

Teste feito em 19/12/2026, antes do uso na disciplina Projeto e desenvolvimento de software
(02/02 a 20/03/2027). Correções na [ADR 0123](../adr/0123-achados-do-teste-de-invasao.md).

## Escopo

- **Onde:** uma cópia local do app, sem depuração, com chave própria e dados inventados. Nenhum
  servidor de verdade foi tocado.
- **Configuração:** a da turma (`AT_TERMO=1`, `AT_VITRINE=0`, `AT_CADASTRO=0`). No reteste,
  também `AT_SESSAO_HORAS=12`, `AT_ADMIN_REDES=100.64.0.0/10` e `AT_HSTS_SEGUNDOS=3600`. Uma
  segunda cópia com `AT_HTTPS=1` serviu para conferir cookies e HSTS.
- **Contas:** um administrador e dois alunos. A Ana tem item privado com nota, coleção
  privada, coleção pública, sessão de 40 minutos, cartão e meta. O Bob faz o papel do colega
  curioso, com login próprio.
- **Testado:** as rotas sem login e como Bob (GET e POST com token válido, usando os números da
  Ana); CSRF; redirecionamento para fora; página de erro; enumeração de contas; limite de
  login; script injetado em perfil e coleção; link de criar senha; cookies e cabeçalhos;
  restrição do /admin por rede.
- **Fora do escopo:** o proxy do Tailscale, a VM da UFMA, envio de arquivos (capa e
  importação) e negação de serviço.

## Achados

| Id | Severidade | Achado | Situação |
| --- | --- | --- | --- |
| M1 | Médio | A página de uma coleção pública contava os itens privados dela e mostrava os minutos da semana a quem não era dono | Corrigido (8e986a1) |
| B1 | Baixo | Na rede da UFMA, 5 senhas erradas de um colega pausavam o login de outro por 15 minutos | Corrigido para navegador conhecido (8e986a1) |
| B2 | Baixo | HSTS desligado | `.env`: `AT_HSTS_SEGUNDOS` |
| B3 | Baixo | Login de duas semanas, ruim em computador de laboratório | Corrigido: `AT_SESSAO_HORAS` (8e986a1) |
| B4 | Baixo | /admin aberto a qualquer rede | `.env`: `AT_ADMIN_REDES` |
| B5 | Baixo | Num computador onde a pessoa já entrou, alguém ainda pode pausar o login dela em todos os navegadores: o limite dos aparelhos conhecidos conta por conta, não por navegador | Aceito em 19/12/2026: incomoda, mas não mostra dados |

Informativo: o servidor se identifica como uvicorn; a política de conteúdo deixa estilos
inline (ADR 0117); o cookie de aparelho é assinado, não cifrado, e mostra os usuários das
últimas 5 contas daquele navegador; o /admin e o limite de login confiam no endereço que um
proxy confiável acrescenta (`AT_PROXIES_CONFIAVEIS`), o que funciona atrás do `tailscale serve`.

## O que resistiu, no teste e no reteste

- Sem login, só 6 de 108 rotas abrem (entrar, criar senha, /termo e os 3 arquivos de
  instalação), e nenhuma tem dado.
- O Bob não viu nem mudou nada da Ana em nenhuma rota; item e coleção privados dão 404.
- CSRF sem token ou de outro site: 403. `next` e `proximo` para fora voltam ao Início.
- Script injetado sai escapado; a política de conteúdo bloquearia o resto.
- O 404 não mostra código. A pausa de login aparece igual para conta que existe e que não
  existe.
- O link de criar senha vale uma vez e derruba as sessões antigas.
- Com HTTPS, os cookies de sessão, de CSRF e de aparelho têm Secure; sessão e aparelho têm
  HttpOnly.

## Como repetir

Os scripts estão em `scripts/teste-de-invasao/`. Rode numa cópia local, nunca no servidor da
turma:

```sh
source scripts/teste-de-invasao/env.sh
python manage.py migrate
python manage.py shell < scripts/teste-de-invasao/semear.py
python -m uvicorn config.asgi:application --host 127.0.0.1 --port 8765 &
python scripts/teste-de-invasao/acesso.py
python scripts/teste-de-invasao/xss.py
python scripts/teste-de-invasao/reteste.py
python scripts/teste-de-invasao/csrf_e_login.py   # por último: pausa o login do Bob
```

Para conferir HSTS e cookies Secure, suba outra cópia com `AT_HTTPS=1` e mande
`X-Forwarded-Proto: https` do próprio computador. Os testes automatizados que guardam as
correções estão listados na ADR 0123.
