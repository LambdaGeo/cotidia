# 0117. Perfil só com login, /admin restrito e Content-Security-Policy

- **Status:** Aceita
- **Data:** 2026-12-13
- **Relacionadas:** 0070 (perfil e constância), 0076 (página do amigo), 0098 (limite de
  login), 0105 (notas privadas; revê a alternativa "mostrar só a quem tem login"), 0116
  (ajustes rápidos de segurança)

## Contexto

O Cotidia roda no `tailscale serve`, visível só para a tailnet. Ligar o Funnel (endereço
público, com o cadastro fechado por `AT_CADASTRO=0`) expõe a quem não tem conta tudo o que
hoje abre sem login. A avaliação pelo roteiro de segurança e LGPD apontou quatro pontos que
dependem só do código:

- o perfil `/u/<nome>`, a busca de Pessoas e as listas de seguidores abrem sem login, e a
  constância (ofensiva, horas, calendário de estudo) aparece por padrão para quem visita;
- o `/admin` fica no endereço que todo robô procura, aberto para qualquer origem;
- não há Content-Security-Policy: se um texto escapar do filtro do Markdown, o navegador
  executa o script dele;
- as dependências sem versão fixa (resolvido na ADR 0116; faltava o CI testar com elas).

A ADR 0105 descartou "mostrar só a quem tem login" porque o perfil já era público. Com o
Funnel no horizonte, essa razão se inverte: o público passa a ser a internet inteira.

## Decisão

1. **Perfil, Pessoas e seguidores pedem login.** `perfil`, `pessoas` e `conexoes` ganham
   `@login_required`; quem não entrou vai para `/entrar/`. O link "Pessoas" sai do menu de
   visitante. As páginas de item, coleção, autor e veículo continuam abertas.
2. **Constância oculta por padrão.** `Perfil.mostrar_constancia` passa a `default=False`
   (migração 0055). Vale para perfis criados daqui em diante; quem já tem perfil fica como
   está e pode desligar em Conta. Os desafios saem de dentro do bloco da semana no perfil:
   quem aceitou um desafio já combinou mostrar o andamento dele (Amigos também mostra).
3. **Admin com endereço e redes por variável.** `AT_ADMIN_CAMINHO` (padrão `admin`) troca o
   endereço; o redirecionamento do login do admin para `/entrar/` (ADR 0098) acompanha.
   `AT_ADMIN_REDES` (padrão vazio, sem limite) lista redes de onde o admin abre; fora delas,
   o middleware `AdminRestrito` responde 404 antes de qualquer coisa. O endereço de quem
   acessa vem de `ip_do_cliente` (ADR 0098), que só acredita no `X-Forwarded-For` de um proxy
   confiável e não se engana com endereço escrito pelo cliente. Com o Funnel, a recomendação é
   `AT_ADMIN_REDES=100.64.0.0/10,fd7a:115c:a1e0::/48` (as redes do Tailscale): o admin abre
   dos seus aparelhos na tailnet e de mais nenhum lugar.
4. **Content-Security-Policy com nonce.** O CSP nativo do Django 6
   (`ContentSecurityPolicyMiddleware`, `SECURE_CSP`): `default-src 'self'`, `script-src
   'self' 'nonce-…'`, `style-src 'self' 'unsafe-inline'`, `img-src 'self' data: blob:`,
   `object-src 'none'`, `base-uri 'self'`, `form-action 'self'`, `frame-ancestors 'none'`.
   Todos os `<script>` inline levam `{% csp_nonce_attr %}`; os 17 `onclick`/`onchange` viram
   atributos (`data-abrir-alvo`, `data-enviar-ao-mudar`, `data-fechar-details`,
   `data-preencher`, `data-nome-em`, `data-favorito`) tratados por um script do `base.html`.
   `AT_CSP=1` (padrão no servidor) aplica, `AT_CSP=relatorio` só avisa no console do
   navegador, `AT_CSP=0` desliga. No app desktop fica desligada por padrão.
5. **CI com as versões fixadas.** Os jobs de teste instalam `requirements.txt` com
   `--require-hashes` antes do projeto: os testes rodam com as mesmas versões da imagem.

## Consequências

- Link de perfil mandado para quem não tem conta leva à tela de entrar. Com o cadastro
  aberto, basta criar conta; com ele fechado, o perfil é só para quem você convidou.
- Quem cria conta não aparece com números para os amigos até ligar a constância em Conta:
  em Amigos, a pessoa aparece como "Constância oculta", e a comparação de minutos também
  depende dela. Vale pensar em perguntar isso nas boas-vindas.
- Template novo com `<script>` precisa de `{% csp_nonce_attr %}`, e nada de `onclick=` no
  HTML: `tests/test_csp.py` varre os templates e falha se faltar. Estilos inline seguem
  liberados; tirar o `'unsafe-inline'` de `style-src` pediria mover 180 `style="…"` para o CSS.
- Se algo parar de funcionar no navegador por causa da política, `AT_CSP=relatorio` deixa
  tudo rodar e mostra no console o que seria bloqueado.
- Trocar o `AT_ADMIN_CAMINHO` muda o endereço que você abre (ex.: `/gestao-7f3k/`). Com
  `AT_ADMIN_REDES` ligado e o admin aberto por `localhost` dentro da VM, inclua
  `127.0.0.1/32,::1` na lista.

## Alternativas consideradas

- **Perfil aberto, só a constância oculta:** ainda mostraria a qualquer um quem usa o app e o
  que estuda, e a busca de Pessoas listaria as contas.
- **Desligar a constância de todos os perfis existentes:** não dá para separar quem escolheu
  mostrar de quem só ficou com o padrão; apagaria escolhas feitas.
- **Admin só por `127.0.0.1`:** atrás do `tailscale serve` toda requisição chega do proxy
  local, então ou bloqueia tudo ou libera tudo. A rede do cliente, via `ip_do_cliente`, é o
  que separa a tailnet do Funnel.
- **django-csp:** o Django 6 já traz o mesmo, sem dependência nova.
- **CSP com `'unsafe-inline'` em `script-src`:** não protegeria do caso que importa, script
  injetado na página.
