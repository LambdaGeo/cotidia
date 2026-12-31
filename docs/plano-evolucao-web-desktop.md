# Plano de evolução do Cotidia Web e Desktop

Data: 2026-12-30. Branch: `feature/desktop-evolution`.
Referências: Cotidia Django (`main`, c3d8186c931d46dd73a3c7ce39263ec3d2db5247) e Cotidia Flutter (`v1.0.0`).

## Objetivo e princípios

Evoluir a mesma aplicação Django, sem criar um segundo backend nem manter uma bifurcação permanente. O servidor continua oferecendo contas, catálogo, recursos sociais opcionais e suporte à turma. O executável desktop continua oferecendo uso individual offline, com SQLite e servidor restrito a loopback. Os novos recursos pessoais são compartilhados pelos dois modos. A versão Android continua separada e interoperável por arquivos.

- Preservar `AT_MODO=web|desktop`, `RECURSOS` e os controles existentes (`tracker/recursos.py`, `config/settings.py`, ADR 0022). Recursos exclusivos de um modo devem usar a política de capacidades já existente.
- Manter autenticação, autorização, isolamento por usuário, CSRF, CSP e controles de acesso no servidor; no desktop manter a sessão local protegida pelo segredo de janela e acesso somente em loopback (`tracker/acesso_local.py`, `desktop/__main__.py`).
- Não exigir internet para as funcionalidades pessoais do desktop. Enriquecimento bibliográfico de rede continua opcional e não faz parte da importação local.
- Preservar as funcionalidades web (incluindo sociais e de turma), o banco SQLite existente, o PostgreSQL no servidor e o contrato de portabilidade. Não alterar a branch main nem gerar release até revisão e testes.
- Não confundir desktop offline com a PWA: esta já possui cache de leitura e fila limitada de revisão (`tracker/offline.py`, ADR 0133). Não implementar um banco sincronizado multiusuário no navegador neste ciclo.

## Decisão de arquitetura: desktop local, sem sincronização de pasta

O Desktop seguirá o princípio adotado no Android: dados locais como fonte principal, autonomia offline e transferência explícita de arquivos. A aplicação não dependerá de uma pasta sincronizada por Google Drive, Dropbox, OneDrive ou equivalente.

- Usar SQLite e arquivos de mídia em diretório de dados local da aplicação; separar a localização dos dados ativos dos destinos de backup e exportação.
- Oferecer, nos dois modos Django, importação/exportação de JSON interoperável e backup/restauração ZIP dos dados pessoais, incluindo capas. Exportações específicas (Markdown, BibTeX, Anki e demais formatos suportados) permanecem independentes.
- O usuário escolhe quando e onde exportar ou guardar uma cópia, inclusive em uma pasta de nuvem de sua preferência. Isso não configura uma sincronização do banco ativo. Importar/restaurar exige ação explícita, prévia e confirmação.
- Manter backup local de segurança e recuperação do SQLite, separado do backup portátil iniciado pelo usuário, e manter os backups operacionais do servidor. Não eliminar mecanismos de recuperação por causa da retirada da sincronização.
- Planejar migração segura das instalações desktop que usam pasta sincronizada: com o banco fechado e sem outra instância escrevendo, identificar a cópia válida, apresentar conflitos ou divergências ao usuário, criar backup de segurança, copiar banco e mídia para o diretório local e validar a integridade antes de trocar a configuração. Não sobrescrever silenciosamente nem apagar a pasta original. Se a migração falhar, preservar a configuração e os dados anteriores.
- Depois de validar migração e recuperação, desativar a configuração de pasta sincronizada, locks e cópias de conflito específicos desse fluxo. Preservar proteções necessárias ao acesso concorrente local.
- O espelho Obsidian existente é uma exportação unidirecional, não uma sincronização do banco: preservar compatibilidade nesta etapa, tornar a exportação manual Markdown a alternativa preferencial e avaliar a retirada do espelho automático separadamente.
- Não implementar sincronização automática entre Web, Desktop e Android nesta evolução.

## Comparação inicial (leitura do código)

| Recurso | Django atual | Flutter 1.0.0 | Decisão |
|---|---|---|---|
| Biblioteca, hábitos, cronômetro, coleções, sessões, revisão | Existem | Existem | Preservar |
| Importação JSON | `tracker/portabilidade.py`, formato academic-tracker v1 | Mesmo formato, com extensões opcionais | Validar compatibilidade bidirecional |
| Importadores bibliográficos | `tracker/importar_outros.py`: BibTeX, RIS, Goodreads, StoryGraph, Anki em texto; prévia transacional (ADR 0132) | Anki/CSV; exportação BibTeX | Reutilizar os existentes; conferir disponibilidade na interface desktop |
| Caderno | Diário e Cartões (`_abas_caderno.html`); notas vinculadas a item/sessão | Diário, Anotações livres e Cartões | Acrescentar aba Anotações sem confundir com diário |
| Importação Markdown | Exportação Markdown de coleções e espelho Obsidian de leitura | Importação de .md e ZIP de Notion/Obsidian | Implementar importação e exportação manual de anotações; preservar compatibilidade do espelho existente |
| Produções | `Registro.producao` booleano | Aba própria e etapas independentes | Evoluir a estrutura existente; não duplicar registro |
| Capas | Capa oficial no Item compartilhado e lombada simbólica | Imagem privada por registro local | Avaliar capa personalizada por usuário/registro, sem sobrescrever o catálogo compartilhado |
| Filtros de biblioteca | Tipo, estado, tópico, coleção, texto | Seleção múltipla de tipo e estado | Evoluir os filtros sem quebrar visões e consultas salvas |
| Backup integral | JSON, backup local e do servidor; sincronização desktop por pasta | ZIP com cotidia.json, manifesto e capas | Backup/restauração portátil e intercâmbio explícito; substituir sincronização de pasta por armazenamento local, mantendo backup nativo |

## Fases

### 1. Caderno e anotações livres
- Criar modelo de anotação com dono, título opcional, texto Markdown, tópicos, fixação, datas e vínculos opcionais com registro/item e coleção do próprio usuário.
- Reutilizar renderizador/editor Markdown do Django; impedir HTML ativo, carregamento automático de conteúdo remoto e XSS. Permitir criar/editar/excluir, buscar, agrupar por tópicos, fixar e converter trecho em cartão.
- Incluir aba Anotações no Caderno nos dois modos e acesso pelas coleções/itens vinculados. Vínculos opcionais devem ser removidos sem apagar as notas quando o destino for excluído.
- Migração aditiva, testes de propriedade e isolamento entre contas, testes de título vazio, tema/interface e regressão do Diário e dos Cartões.

### 2. Intercâmbio e importação Markdown
- Estender o JSON v1 sem invalidar arquivos anteriores. Mapear `_anotacoes` (identificador portátil `_id_local`, título, texto, item, coleção, tópicos, fixação e datas) e vínculo opcional `_colecao` dos cartões, conforme o código Flutter.
- Preservar prévia, transação única, importação repetida idempotente, sem sobrescrever registros existentes. Não usar IDs de outro sistema como PK Django; resolver referências no contexto do dono. Incluir avisos explícitos para campos não suportados.
- Importar arquivo Markdown/TXT e ZIP de páginas Markdown do Notion/Obsidian para anotações, mapeando pastas em coleções mediante prévia. Exportar anotações Markdown. Não interpretar anexos ou HTML ativo.
- Reaproveitar o seletor/importadores existentes; avaliar interface desktop e CSV genérico de cartões, sem reimplementar Anki/BibTeX/RIS/Goodreads/StoryGraph.
- Limites de tamanho, quantidade e descompressão; proibir caminhos absolutos, traversal, arquivos perigosos e ZIP aninhados não tratados; não aumentar limites globais de upload sem justificativa. Testar fixtures Android reais e ida/volta Django → Flutter → Django.

### 3. Produções
- Aproveitar `Registro.producao`. Evoluir para etapa opcional e independente do estado de estudo: a definir, planejada, em produção, em espera, concluída e publicada.
- Aba Produções, mudança de etapa, autoria opcional e sugestões com confirmação, preservando os recursos de catálogo, métricas e registros.
- Compatibilidade com o campo `_etapa_producao` no registro Flutter. Migração conservadora dos registros antigos; não inventar etapas ou datas.

### 4. Backup integral, capas e transição do desktop local
- Avaliar importação/exportação do contêiner `cotidia-backup` v1 (manifesto, cotidia.json e capas PNG) com hashes, limites, validação e prévia; preservar a exportação JSON.
- Capas pessoais devem pertencer ao usuário e registro; nunca modificar capa de catálogo global por upload individual.
- Implementar backup/restauração pessoal pelo fluxo de arquivos, com distinção clara entre importação de registros e restauração de backup, opções apresentadas em prévia e backup de segurança antes de qualquer substituição. Testar restauração sem perda de registros, anexos ou metadados.
- Preservar backups SQLite locais e backups operacionais do servidor. Migrar instalações desktop de pastas sincronizadas conforme a decisão de arquitetura; só retirar a configuração legada após validar migração, recuperação e exportação manual. Não modificar os dados originais na pasta sincronizada.
- Transferência manual de arquivos é portabilidade, não sincronização automática entre Android e desktop. Não prometer resolução de conflitos multi-dispositivo neste ciclo.

### 5. UX e validação final
- Filtros múltiplos (OR dentro de tipo/estado, AND entre grupos e busca), destaque de seleção e limpeza individual; preservar lista, estante, tabela, kanban e consultas.
- Revisar operações offline, telas pequenas e grandes, estados vazios, navegação, acessibilidade e documentação.
- Executar suíte Django, verificação de migrações e testes em SQLite e PostgreSQL; testar servidor com contas e recursos sociais ligados/desligados, desktop local e PWA sem regressões. Exercitar o executável empacotado sem rede, instalação/migração de banco existente (inclusive pasta sincronizada e cópias conflitantes), recuperação após falha, importação e exportação real para Android.
- Registrar decisões novas em ADR conforme convenções do projeto; documentar compatibilidade/limitações e changelog. Revisar e validar a branch diretamente, sem abrir PR nem integrar na main.

## Estado

Primeira etapa de arquitetura implementada na branch: sincronização automática removida do lançador, armazenamento local exclusivo, backup diário local e recuperação explícita da pasta anterior. Importação/exportação JSON continua compartilhada. Anotações livres adicionadas no Caderno dos dois modos e incluídas no JSON v1 (`_anotacoes`). A integração Android foi mapeada pelo código Flutter v1.0; o teste real no Android segue pendente. Importação Markdown/TXT/ZIP com prévia e agrupamento opcional por pasta, mais exportação individual Markdown, implementadas. A aba Produções e as seis etapas independentes foram implementadas nos dois modos, com migração
conservadora para "A definir", filtro, paginação e intercâmbio JSON usando os mesmos identificadores
do Flutter. Desmarcar uma produção limpa sua etapa, como no aplicativo móvel.
ZIP portátil v1 implementado: manifesto e SHA-256 compatíveis com Flutter; capas importadas
ficam privadas no registro, sem mudar o catálogo. Limite conservador de 8 MB (JSON de 5 MB);
arquivos maiores podem ser divididos por coleção na exportação Django. A aparência usa o valor
"system" no manifesto e não modifica o tema do navegador. O ZIP é portabilidade, não substitui
o backup SQLite do desktop. Sugestões por autoria implementadas: nome privado opcional, comparação pelo nome completo
normalizado, seleção explícita apenas entre registros próprios ativos; sem alterar publicações
ou a identidade de autoria no catálogo. O campo `_autor_local` segue o Flutter v1.0 e só
preenche uma configuração vazia. Cartões agora têm coleção opcional e privada, filtro, agrupamento e revisão por coleção;
JSON/ZIP usa `_colecao` para o nome da coleção e preserva a última revisão e metas anuais
compatíveis (`_metas_anuais`). Em exportação parcial, cartões de coleções selecionadas são
incluídos mesmo sem item associado; links a itens ou coleções fora do escopo são omitidos.
Datas de revisão são preservadas na exportação completa, como antes. O histórico
`_rodadas_revisao` do Flutter não tem equivalência direta com sessões de tempo do Django
e não é convertido em sessões fictícias. O intercâmbio completo Android → Django → Android ainda requer validação com arquivos reais. O CI do commit fce31b9 passou em SQLite e PostgreSQL, incluindo Docker, segurança e migrações. Em 31/12/2026, o desenvolvedor confirmou que testou o modo desktop offline e que a importação funcionou (formato e cobertura dos dados não especificados).

## Preparação da versão 0.8.0

- [x] CI da implementação aprovado.
- [x] Teste manual inicial de desktop e importação confirmado pelo desenvolvedor.
- [x] Versão, changelog, citação e documentação preparados na branch.
- [ ] Revalidar CI no commit de preparação.
- [ ] Gerar e verificar os executáveis Windows/Linux com o workflow Desktop, selecionando a branch.
- [ ] Testar exportação e restauração com dados reais nos dois sentidos Android/Django, incluindo capas e reimportação.
- [ ] Confirmar a atualização de uma instalação 0.7.x e manter cópia do banco e mídia.
- [ ] Definir data efetiva da release no CHANGELOG e CITATION.cff, confirmar a tag v0.8.0 e publicar somente após decisão do desenvolvedor. Não abrir PR nem fazer merge nesta preparação.
