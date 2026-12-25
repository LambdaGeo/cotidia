# Arquitetura do Cotidia

Documento no modelo [arc42](https://arc42.org) (versão enxuta), com diagramas no estilo [C4](https://c4model.com) em Mermaid. As decisões que justificam cada escolha estão nos [ADRs](adr/README.md); este documento descreve o sistema como ele é e aponta para elas.

Última revisão: 2026-11-28 (v0.4 + seções, visões, boas-vindas).

## 1. Introdução e objetivos

O Cotidia (antes Academic Tracker, ADR 0042) é um diário e um hábito de estudo pessoal. Ele organiza o que uma pessoa estuda (livros, artigos, cursos, vídeos, documentação, práticas), mede o tempo e a constância, guarda anotações e o que foi aprendido (cartões com revisão espaçada) e mostra, a cada dia, o que fazer. A parte social é opcional (ADR 0043): serve para descobrir coisas interessantes e ver o que outras pessoas estudam, e o app é completo sem ela.

A ideia nasceu no TCC de Carlos Eduardo Ferreira Silva e Daniel Tavares de Souza (BICT/UFMA, 2022), como uma rede social de estudantes, uma vitrine para quem ainda não tinha currículo no LinkedIn ou no ResearchGate. O foco mudou: a vitrine profissional fica no LinkedIn, e o Cotidia cuida do estudo em si.

**Requisitos principais**

| Requisito | Onde |
|---|---|
| Registrar itens por DOI, link ou só título, com estado, avaliação, notas e tópicos | Meus itens |
| Organizar em coleções (sem tipo; em ordem, com seções e notas por contexto) | Coleções |
| Medir tempo de estudo e manter o ritmo com meta semanal e ofensiva | Progresso |
| Perfil público, seguir pessoas, feed | Pessoas, Feed, Perfil |

**Objetivos de qualidade**, em ordem de prioridade:

1. **Privacidade:** nada privado aparece para outra pessoa, por nenhuma interface.
2. **Baixo atrito de uso:** registrar algo deve levar segundos (Crossref, cronômetro, atalhos).
3. **Simplicidade de operação:** rodar com um comando, sem serviços externos obrigatórios.
4. **Manutenibilidade:** código legível e testado, servindo também de referência para ensino.

**Partes interessadas:** o autor (primeiro usuário e product owner), colegas e orientandos que compartilham estudos, e estudantes da disciplina de Projeto e Desenvolvimento de Software, que usarão o sistema como base.

## 2. Restrições

- Python 3.12+, Django 5, SQLite ([0002](adr/0002-django-e-sqlite.md)); no servidor, PostgreSQL opcional ([0095](adr/0095-postgresql-opcional-no-servidor.md)).
- Software livre; sem dependência de serviço pago. O Crossref é opcional (o sistema funciona se ele falhar).
- Interface em português do Brasil, fuso `America/Fortaleza`.
- Deve rodar num computador comum e num servidor pequeno, via Docker ([0016](adr/0016-docker-imagem-unica.md)).

## 3. Contexto e escopo

```mermaid
flowchart LR
    pessoa["Pessoa que estuda<br/>(navegador)"]
    visitante["Visitante<br/>(perfil e coleções públicas)"]
    sistema["Cotidia"]
    crossref["Crossref<br/>(metadados por DOI)"]

    pessoa -- "HTTPS, sessão" --> sistema
    visitante -- "HTTPS, sem login" --> sistema
    sistema -- "HTTPS, consulta por DOI" --> crossref
```

**Fora do escopo:** gerenciamento de tarefas e issues, armazenamento de PDFs, mensagens diretas, vagas, feed de posts livres (lições do TCC de 2022), grupos.

## 4. Estratégia de solução

| Objetivo | Estratégia |
|---|---|
| Privacidade | Toda autorização numa camada de serviços única ([0004](adr/0004-autorizacao-na-camada-de-servicos.md)); 404 para recursos alheios ([0005](adr/0005-404-para-recursos-de-outros.md)); privado por padrão ([0007](adr/0007-privado-por-padrao.md)) |
| Baixo atrito | Crossref por DOI ([0009](adr/0009-metadados-crossref-e-item-sem-link.md)); cronômetro ([0013](adr/0013-sessoes-e-cronometro.md)); boas-vindas ([0017](adr/0017-boas-vindas-e-primeiros-passos.md)) |
| Operação simples | Monólito Django + SQLite num processo ASGI, numa imagem Docker |
| Manutenibilidade | Views finas sobre serviços testados; CI com lint, testes, análise de segurança e build da imagem |

## 5. Visão de blocos

### 5.1 Contêineres (C4 nível 2)

```mermaid
flowchart TB
    subgraph proc["Processo ASGI (Uvicorn): config/asgi.py"]
        direction TB
        web["Django<br/>páginas, sessões, admin"]
        bkp["Backup diário<br/>(ciclo de vida ASGI)"]
        serv["Camada de serviços<br/>regras e autorização"]
        web --> serv
    end
    db[("SQLite<br/>/data/academic_tracker.db")]
    cr["Crossref"]
    serv --> db
    serv --> cr
```

Um único processo serve as páginas; o ciclo de vida ASGI liga o backup diário. O servidor MCP, que também morava aqui, saiu do código ([0074](adr/0074-ia-desligada-por-padrao.md)).

### 5.2 Componentes (app `tracker`)

| Módulo | Responsabilidade |
|---|---|
| `models.py` | Modelo de dados (seção 5.3) |
| `servicos.py` | Itens, registros, social, perfil, visões, boas-vindas |
| `colecoes.py` | Coleções, seções, entradas, progresso, BibTeX |
| `estudo.py` | Sessões, cronômetro (pausa, foco, anotação), meta, ofensiva, hábito por item, painel |
| `diario.py` | Diário de leitura: anotações das sessões separadas em trechos, ideias e dúvidas |
| `exportar_sessoes.py` | Sessões em CSV (cabeçalhos do Toggl) e iCalendar (RFC 5545) |
| `catalogo.py` | Autores e veículos compartilhados: reaproveitar, sugerir, mesclar, detectar plataforma, páginas visíveis |
| `normalizacao.py` | Chaves sem acento e sem caixa que identificam a mesma pessoa ou veículo |
| `recursos.py` | O que está ligado em cada modo (web, desktop) e o decorador `requer_recurso` |
| `desktop.py`, `acesso_local.py`, `views_desktop.py` | Modo desktop: trava, sincronização por pasta, backup diário, espelho no Obsidian, acesso com segredo, configurações |
| `crossref.py` | Busca de metadados por DOI, inclusive periódico, editora, volume e páginas (substituível nos testes) |
| `isbn.py` | Livros pelo ISBN: validação, Open Library e Google Books (substituível nos testes) |
| `oembed.py` | Título e canal de vídeos do YouTube (substituível nos testes) |
| `desafios.py` | Desafio da semana em dupla (ADR 0078): qualquer estudo, um tipo (livros, artigos, cursos, podcasts, práticas) ou um item de cada um ("fazendo juntos"); propor, responder, encerrar e o andamento calculado das sessões |
| `cartoes.py` | Cartões (o que se aprendeu): guardar sem duplicar, buscar, revisão espaçada (caixas de Leitner), exportar para o Anki |
| `diario.py`, `views_caderno.py` | Diário: as anotações das sessões em trechos, ideias e dúvidas, por item e de todos os itens (aba Caderno, ADR 0061) |
| `portabilidade.py` | Exportação (tudo ou coleções escolhidas) e importação em JSON versionado, com validação e prévia |
| `exportar_md.py` | Coleções em Markdown portátil (GitHub, MkDocs, Obsidian) |
| `markdown.py` | Notas em Markdown: renderização sanitizada e resumo em texto puro |
| `views_cartoes.py` | Páginas dos cartões: lista, revisão, resposta (`POST`), Anki |
| `views.py`, `urls.py`, `forms.py`, `templates/` | Interface web; só traduzem HTTP ↔ serviços. Cada aba tem um + que cria o que ela mostra (ADR 0064) |
| `contexto.py`, `templatetags/` | Dados comuns a todas as páginas (cronômetro), filtros de template |
| `admin.py` | Admin do Django (sem as notas dos registros e das sessões) |
| `papeis.py` | Papéis com grupos do Django: Curadoria e Moderação (ADR 0096) |

### 5.3 Modelo de dados

```mermaid
erDiagram
    User ||--o| Perfil : tem
    User ||--o| MetaEstudo : define
    User ||--o{ Registro : registra
    User ||--o{ Colecao : possui
    User ||--o{ Sessao : estuda
    User ||--o| Cronometro : "liga (no máx. 1)"
    User ||--o{ Seguir : segue
    Item ||--o{ Registro : "é registrado em"
    Item ||--o{ Autoria : "tem (em ordem)"
    Autor ||--o{ Autoria : assina
    Veiculo |o--o{ Item : "publica (onde)"
    Veiculo |o--o{ Item : "edita (editora)"
    Registro }o--o{ Topico : classifica
    Registro ||--o{ Sessao : "recebe tempo"
    Colecao ||--o{ Secao : "divide-se em"
    Colecao ||--o{ Entrada : contem
    Registro ||--o{ Entrada : "aparece em"
    Secao |o--o{ Entrada : agrupa
    Registro ||--o{ Consulta : "levou a (de)"
    Registro |o--o{ Consulta : "foi consultado (para)"
    User ||--o{ Cartao : aprende
    Registro |o--o{ Cartao : "de onde veio"
    Cartao }o--o{ Topico : classifica
```

- **Item** é o catálogo compartilhado; **Registro** é a relação pessoal com ele ([0006](adr/0006-catalogo-compartilhado-e-registro-pessoal.md)).
- **Autor** e **Veiculo** (periódico, evento, editora, plataforma, instituição, organização) são tabelas compartilhadas; uma chave normalizada impede variações de grafia. Qualquer pessoa logada cria, só a curadoria e o admin editam e mesclam ([0096](adr/0096-papeis-curadoria-e-moderacao.md)); as páginas de autor e veículo mostram só itens com registro público, mais os do leitor ([0021](adr/0021-autores-e-veiculos.md)).
- **Cartao** guarda o que se aprendeu, opcionalmente ligado ao registro de onde veio; `caixa` e `proxima_revisao` agendam a revisão espaçada ([0027](adr/0027-cartoes.md)).
- **Entrada** liga um registro a uma coleção, com ordem, nota de contexto e seção ([0010](adr/0010-colecoes-trilhas-e-projetos.md), [0059](adr/0059-colecao-sem-tipo.md)).
- **Consulta** liga dois registros da mesma pessoa (estudando um, ela consultou o outro) ou um registro a um link solto, com uma nota curta; só a pessoa vê ([0128](adr/0128-consultas.md)).
- Restrições no banco: um registro por pessoa e item; uma entrada por coleção e registro; ninguém segue a si mesmo; avaliação até 5.

## 6. Visão de execução

### 6.1 Adicionar um item por DOI

```mermaid
sequenceDiagram
    actor P as Pessoa
    participant V as View (Django)
    participant S as servicos.adicionar
    participant C as Crossref
    participant DB as SQLite
    P->>V: POST /meus/adicionar/ (DOI)
    V->>S: adicionar(usuario, doi, ...)
    S->>DB: item com este DOI já existe?
    alt já existe
        DB-->>S: item
    else novo
        S->>C: GET /works/{doi} (5 s)
        C-->>S: título, autores, ano, tipo (ou falha)
        S->>DB: cria Item
    end
    S->>DB: cria Registro (visibilidade padrão da pessoa)
    S-->>V: registro
    V-->>P: redireciona para editar o registro
```

### 6.2 Mover um cartão no kanban

O cartão é arrastado no navegador, que envia um `POST` por `fetch` com o token CSRF. O servidor aplica a mudança pelo serviço e responde `204`. Sem JavaScript, ou no celular, o menu "mover para…" envia o mesmo `POST` como formulário e recebe um redirecionamento ([0015](adr/0015-visoes-fixas.md)).

## 7. Implantação

```mermaid
flowchart LR
    subgraph host["Máquina com Docker"]
        subgraph c["Contêiner web (usuário app, sem root)"]
            u["Uvicorn :8000<br/>migrate na subida<br/>healthcheck /entrar/"]
        end
        vol[("Volume dados<br/>/data")]
        u --- vol
    end
    navegador["Navegador"] -- ":8000" --> u
```

- Configuração por `.env` (`AT_CHAVE_SECRETA`, `AT_HOSTS`, `AT_HTTPS`, `AT_ORIGENS_CONFIAVEIS`). Com `AT_DEBUG=0`, a aplicação recusa chave fraca.
- Atrás de HTTPS (proxy reverso), usar `AT_HTTPS=1` para cookies seguros.
- Backup: copiar `/data/academic_tracker.db` (`docker compose cp`), ou exportar em JSON pela página Conta ([0018](adr/0018-exportacao-importacao-json.md)).

### 7.1 App desktop ([0022](adr/0022-modo-desktop.md), [0023](adr/0023-sincronizacao-pessoal.md))

```mermaid
flowchart LR
    subgraph pc["Computador da pessoa"]
        lanc["Lançador (desktop/)<br/>AT_MODO=desktop"]
        janela["Janela (pywebview)<br/>ou navegador"]
        srv["Uvicorn 127.0.0.1:8765<br/>Django"]
        local[("Pasta local<br/>trabalho.db, chave, config")]
        tarefas["Tarefas em 2º plano<br/>espelho, envio, trava, backup"]
        lanc --> srv & tarefas & janela
        janela -- "segredo da execução" --> srv
        srv --- local
        tarefas --- local
    end
    subgraph nuvem["Pasta sincronizada (Google Drive…)"]
        copia[("academic-tracker.db<br/>estado.json, trava, backups/")]
    end
    subgraph cofre["Cofre do Obsidian"]
        md["Cotidia/*.md"]
    end
    tarefas -- "cópia consistente" --> copia
    copia -- "ao abrir, se mais nova" --> local
    tarefas --> md
```

- O mesmo código da versão web; `settings.RECURSOS` liga e desliga social, cadastro, login e as peças do desktop.
- Executáveis gerados pelo workflow `desktop.yml` (PyInstaller) para Windows e Linux, cada um verificado com `--verificar` (o macOS saiu em 25/12/2026; o `.spec` ainda gera o app à mão).
- Mais de um computador: um por vez, com trava; conflitos vão para `conflitos/` sem perder dados.

## 8. Conceitos transversais

**Autorização e privacidade.** Funções de serviço recebem o usuário e só devolvem o que ele pode ver ou alterar. Registros, coleções e entradas de outra pessoa respondem 404. Em coleções e perfis públicos, registros privados são filtrados no serviço, inclusive no BibTeX. Sessões e metas nunca são expostas.

**Segurança da aplicação.**
- Templates do Django escapam todo texto; URLs de itens só aceitam http(s) (evita `javascript:` em links públicos).
- CSRF em todo `POST`, inclusive no arrastar do kanban; redirecionamentos `next` só para o próprio site.
- Senhas com Argon2.
- Notas em Markdown: renderização no servidor (`markdown-it-py`), HTML desligado, sanitização com `nh3` (lista fechada de tags; links só http(s)/mailto) e sem imagens ([0020](adr/0020-markdown-nas-notas.md)). A pré-visualização usa o mesmo renderizador.

**Persistência.** ORM do Django com migrações versionadas; migrações de dados quando um valor muda (ex.: situações em [0011](adr/0011-projeto-generico.md), reversível). Trocar SQLite por PostgreSQL é mudança de configuração.

**Modos de execução.** O modo (web ou desktop) é definido por quem inicia o processo, nunca adivinhado, e vira uma lista de recursos em `settings.RECURSOS`. Views de recurso desligado respondem 404; templates escondem os links. Regras de negócio não mudam entre modos ([0022](adr/0022-modo-desktop.md)).

**Tempo e fuso.** Datas guardadas em UTC; "hoje" e semanas (segunda a domingo) calculados no fuso do sistema.

**Testes e CI.** `pytest-django` cobre serviços, páginas e privacidade. O Crossref é substituído por uma função falsa. O CI roda `ruff` (incluindo regras de segurança), checagem de migrações pendentes, testes, `bandit`, `pip-audit` e um job que sobe o `docker compose` e testa as páginas. Outro workflow empacota o app desktop nos três sistemas e abre cada executável em modo de verificação.

## 9. Decisões de arquitetura

Ver o [índice de ADRs](adr/README.md).

## 10. Requisitos de qualidade (cenários)

| Qualidade | Cenário | Resposta esperada |
|---|---|---|
| Privacidade | Uma pessoa troca o id na URL para o registro privado de outra | 404, idêntico a id inexistente |
| Privacidade | Um visitante abre uma coleção pública com itens privados | Vê só os itens públicos, também no BibTeX |
| Privacidade | Alguém troca o id na URL para um item que só outra pessoa tem, em privado | 404, também na capa e em "Quero estudar" |
| Segurança | Uma nota pública contém `<script>` | Exibida como texto, sem executar |
| Atrito | Cadastro por DOI | Título, autores, ano e tipo preenchidos em até 5 s |
| Operação | Máquina nova com Docker | Rodando com quatro comandos (README) |
| Robustez | Crossref fora do ar | Item salvo com os dados informados |

## 11. Riscos e dívida técnica

| Item | Impacto | Mitigação ou plano |
|---|---|---|
| SQLite com muitas escritas simultâneas | Bloqueios sob uso intenso | Trocar para PostgreSQL ao abrir para turmas grandes |
| Sem integração com assistentes de IA | O MCP saiu (ADR 0074) | Voltar do ramo `mcp-arquivado`, com OAuth, quando houver servidor público |
| Catálogo editável só pelo responsável pelo item | Erros que ele não corrige ficam no catálogo | Grupo Curadoria corrige qualquer item (ADR 0096) |
| Menu do topo com 9 links | Quebra em duas linhas | Agrupar perfil, conta e IA num menu |
| Autores e veículos sem moderação prévia | Duplicatas que a chave não pega ("Tomlin, Dana" × "Tomlin, C. Dana") | Mesclar pelo admin; ORCID quando houver |
| Sem moderação de conteúdo público | Abuso se o sistema for aberto a qualquer pessoa | Cadastro por convite; o grupo Moderação já existe (ADR 0096), falta a fila de denúncias |

## 12. Glossário

| Termo | Significado |
|---|---|
| Item | Um recurso do catálogo compartilhado (artigo, livro, curso…) |
| Registro | A relação de uma pessoa com um item: estado, avaliação, notas, tópicos, visibilidade |
| Coleção | Conjunto de registros do dono, em ordem, com seções, progresso e BibTeX; sem tipo (ADR 0059) |
| Seção | Subtítulo que agrupa itens dentro de uma coleção |
| Entrada | Um registro dentro de uma coleção, com ordem, nota de contexto, situação e seção |
| Consulta | Ligação de estudo, só da pessoa: estudando um item, ela consultou outro item seu ou um link solto |
| Autor | Pessoa ou canal que assina itens; compartilhado e citado como "Sobrenome, Nome" |
| Veículo | Onde o item saiu: periódico, evento, editora, plataforma, instituição ou organização |
| Sessão | Um bloco de estudo num item, com data, hora de início, minutos, onde parou e anotação |
| Cartão | Algo aprendido (pergunta, termo, expressão, trecho), com frente, resposta, contexto e o item de onde veio |
| Caixa (Leitner) | Acertos seguidos de um cartão; define quando ele volta na revisão (1, 3, 7, 16, 35, 60 dias) |
| Meta / Ofensiva | Meta semanal em dias ou minutos / semanas seguidas cumprindo a meta |

## Design e usabilidade

Critérios de avaliação (Nielsen, Fitts/Hick/Jakob, WCAG 2.2, contagem de toques) e os
princípios que o app segue estão em [`docs/ux/criterios-e-principios.md`](ux/criterios-e-principios.md);
o histórico das rodadas, em [`docs/ux/analise-2026-12.md`](ux/analise-2026-12.md).
