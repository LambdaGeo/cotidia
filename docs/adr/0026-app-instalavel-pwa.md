# 0026. App instalável no celular (PWA), sem guardar dados no aparelho

- **Status:** Aceita
- **Data:** 2026-11-29
- **Relacionadas:** 0022 (modo desktop), 0023

## Contexto

O uso mais natural do Academic Tracker é no celular: registrar uma sessão com o livro na mão, marcar onde parou, colar um ISBN. A versão web já é responsiva (abas embaixo, filtros recolhidos, modo escuro), mas abre como um site, com a barra do navegador. Um app nativo (Flutter, por exemplo) exigiria uma segunda base de código e uma API; ver ADR futuro, se o uso justificar.

## Decisão

- **PWA:** manifesto (`/manifest.webmanifest`) com nome, cores, ícones (192, 512 e "maskable") e atalhos para Meus itens e Progresso; `display: standalone`, então o app instalado abre em tela cheia.
- **Service worker mínimo (`/sw.js`, escopo `/`):** páginas sempre vêm da rede; o cache guarda só a página "sem conexão" e um ícone. Nenhuma página com dados pessoais fica no aparelho, e não há risco de ver dados velhos.
- **Ícone próprio:** a grade de constância (nove quadrados do azul ao verde), na família visual do LambdaGeo (paleta azul #1565C0, ciano #00ACC1 e verde #2E7D32; nome em duas cores, "Academic" em azul e "Tracker" em verde). Também usado como favicon, ícone do iPhone e marca no cabeçalho.
- **Só no modo web:** o app desktop (pywebview) não inclui manifesto nem service worker.
- Instalar exige contexto seguro (HTTPS ou `localhost`): na VM com Tailscale, ou, para testes no Wi-Fi, a opção do Chrome "Insecure origins treated as secure".

## Consequências

- "Instalar app" / "Adicionar à tela inicial" cria um app de verdade, sem loja.
- Sem uso offline: registrar sessão exige conexão. Fazer isso direito (fila de envio, conflitos) é o passo que justificaria um app nativo ou um PWA mais complexo.
- Notificações ficam de fora por ora (no iPhone, só para PWA instalado e com permissão).

## Adendo (2026-12-25)

O service worker passou a guardar cópia das páginas de leitura, só da conta que as abriu, e a
tela Revisar ganhou uma fila para as respostas e o tempo sem rede. Ver ADR 0133. Com
`AT_OFFLINE=0`, volta ao comportamento desta ADR (nada com dados guardado).
