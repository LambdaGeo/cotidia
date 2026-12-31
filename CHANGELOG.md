# Changelog

As mudanças de cada versão do Cotidia. Cada item aponta para a decisão de arquitetura (ADR) em
`docs/adr/`. O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e as
versões seguem o [versionamento semântico](https://semver.org/lang/pt-BR/).

## [0.8.0] - Em preparação

Evolução do Cotidia Web e Desktop com foco em autonomia offline, portabilidade e organização da aprendizagem e da produção. O mesmo código Django continua atendendo os dois modos; a versão Android em Flutter é independente.

- Repositório e documentação transferidos para `profsergiocosta/cotidia`; créditos e contato atualizados, sem alteração no DOI, licença ou identificadores de instalação.

### Desktop e portabilidade

- Banco SQLite local com acesso exclusivo por instância; o desktop não depende de uma pasta sincronizada.
- Backup diário local (SQLite e JSON) e recuperação explícita do banco legado, preservando a pasta original e uma cópia da versão local.
- Exportação e importação manual de JSON e ZIP portátil com capas, manifesto e hashes SHA-256, com prévia e confirmação. A importação é incremental, sem substituir registros existentes.
- Capas pessoais importadas não alteram o catálogo compartilhado. Não há sincronização automática entre dispositivos.

### Aprendizagem e produção

- Anotações livres privadas no Caderno, com Markdown, título opcional, tópicos, fixação, busca e vínculos opcionais com itens e coleções.
- Importação de anotações Markdown/TXT/ZIP, com prévia, opção de organizar pastas em coleções e exportação individual em Markdown.
- Aba Produções, com seis etapas independentes do estado de estudo, filtros, paginação e sugestões de autoria que exigem confirmação.
- Coleções opcionais nos cartões privados, com filtro, agrupamento e revisão por coleção; intercâmbio de vínculos e metas anuais compatíveis.

### Compatibilidade e atualização

- Migrações aditivas 0063 a 0067. Faça backup do banco e dos arquivos de mídia antes de atualizar; as migrações são aplicadas ao iniciar o desktop ou o serviço Docker.
- Limites do intercâmbio: JSON de 5 MB e ZIP portátil de 8 MB. O tema e o histórico de rodadas de revisão do Flutter não são restaurados no Django; a transferência não é uma sincronização.
- O servidor mantém autenticação, permissões, papéis e recursos sociais opcionais. A PWA continua com suporte offline limitado, distinto do desktop local.

## [0.7.0] - 2026-12-26

A primeira versão como software livre, sob a GNU AGPL-3.0, e a primeira com o nome Cotidia.
São mais de 250 commits e 108 ADRs (0026 a 0133) desde a 0.6.0.

### Licença e publicação

- Código aberto sob a AGPL-3.0-or-later, com `CITATION.cff` e `.zenodo.json` para o DOI no
  Zenodo. Antes, o `pyproject.toml` dizia MIT, mas nada tinha sido publicado.
- O repositório passa a ser lambdageo/cotidia, e o projeto Python, a imagem Docker e o
  executável desktop passam a se chamar cotidia. Banco, backups, pasta de dados e formato de
  exportação ficam com os nomes antigos, para não perder instalações (adendo da ADR 0042).
- Executáveis da release só para Windows e Linux; o macOS saiu do CI para economizar minutos
  e continua rodando a partir do código (adendo da ADR 0022).
- A versão fica num lugar só, `tracker/__init__.py`, e a release confere a tag contra ela.
- Documentação para quem chega de fora: guia de uso, todas as variáveis `AT_`, como
  contribuir, código de conduta e política de segurança. Site da documentação em MkDocs,
  publicado no GitHub Pages quando o repositório for público.

### Nome e identidade

- O app passa a se chamar Cotidia, um diário e hábito de estudo com social opcional (0042, 0043).
- Nova linguagem visual: cores com função, capas geradas pela forma do tipo, lombadas e
  layout no computador (0081 a 0085, 0100 a 0104). Tema automático, claro ou escuro (0073).

### Estudo

- App instalável no celular (PWA) (0026). Uso sem rede: fila da revisão e cópia das páginas
  lidas (0133).
- Tipo Prática para atividades contínuas, com etapas (0031, 0053). Meta semanal por item,
  força do hábito e calendário (0037), metas por tipo e coleção (0047), meta "terminar até" e
  prazo do item (0107, 0129).
- Cronômetro: abrir o site ou app do item, resumo da sessão, avisos por Web Push e
  notificação fixa no Android (0066, 0068, 0093, 0094).
- Exportar sessões em CSV e .ics (0038).

### Cartões e anotações

- Cartões com revisão em rodadas, grupos, Markdown leve e rótulos neutros (0027, 0049, 0052,
  0079, 0115). Revisão de cartões como hábito, com tempo contado (0131).
- Caderno com Diário e Cartões, destaques, ícones e cartão de qualquer anotação (0061, 0065,
  0067, 0069). Notas sempre privadas (0105).

### Biblioteca e coleções

- Biblioteca com tipos, estante, lista, seleção de vários e filtro com escolha múltipla
  (0035, 0045, 0109, 0130). Capas oficiais pelo ISBN (0044).
- Coleções como prateleiras, sem tipo, com seções datadas (0057 a 0059, 0085, 0127).
- Página do autor e "Minhas publicações" (0088, 0090), marca Produzindo (0114), DOI editável
  (0125), referências entre itens e Consultas (0126, 0128).
- Importar em lote de outros apps: BibTeX, RIS, Anki, Goodreads e StoryGraph (0132). Exportar
  a biblioteca inteira em BibTeX e RIS e a página "Leve seus dados" (0121).

### Social opcional

- Perfil, avatares, aba Amigos, página do amigo, comparar minutos e desafio em dupla (0070,
  0071, 0076 a 0078, 0091, 0092). Indicar um item a um amigo, com avisos (0111, 0112).
- Visitante não vê quem registrou um item nem quem montou uma coleção (0119). Vitrine do
  catálogo fechável por servidor (0122).

### Servidor, turma e segurança

- PostgreSQL opcional; o SQLite continua o padrão (0095). Desempenho com muitos dados (0097).
- Papéis de curadoria e moderação (0096). Senha esquecida por link de uso único gerado pelo
  administrador, sem e-mail (0099).
- Uso numa turma: termo de participação, contas em lote com `criar_turma` e fim com
  `encerrar_turma` (0120, 0124, `docs/turma.md`). O texto do termo pode vir de um arquivo do
  servidor (`AT_TERMO_ARQUIVO`); o texto que vem no app não traz mais nome nem instituição
  (adendo da 0120).
- Limite de tentativas de login, perfil só com login, /admin restrito, Content-Security-Policy
  e as correções do teste de invasão e da avaliação de 25/12/2026 (0098, 0116, 0117, 0123).
- Dependabot mensal e agrupado; imagem no Python 3.13 (0118).

### Removido

- Servidor MCP e "Conectar IA" (0074). Status "Abandonado" (0040).

### Banco de dados

- Migrações 0016 a 0062. No servidor, `docker compose up -d --build` aplica todas ao subir.
  O app desktop migra sozinho ao abrir.

## [0.6.0] - 2026-11-29

Versão de partida do histórico de releases: Django, coleções, tempo de estudo, ofensiva e
calendário de constância, progresso dentro do item, metas anuais, livros pelo ISBN, admin e app
desktop com sincronização por pasta.

[0.8.0]: https://github.com/profsergiocosta/cotidia/compare/v0.7.0...feature/desktop-evolution
[0.7.0]: https://github.com/profsergiocosta/cotidia/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/profsergiocosta/cotidia/releases/tag/v0.6.0
