# Cotidia

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25653919.svg)](https://doi.org/10.5281/zenodo.25653919)

*Estudo de todo dia.* Software livre sob a [GNU AGPL-3.0](LICENSE). (Até dezembro de 2026, chamava-se Academic Tracker; veja o [ADR 0042](docs/adr/0042-nome-cotidia.md).)

Projeto pessoal de [Sérgio Costa](https://github.com/profsergiocosta). A [versão Android offline](https://github.com/profsergiocosta/cotidia-flutter) é desenvolvida separadamente em Flutter.

Um diário e um hábito de estudo pessoal. Você guarda o que está estudando (livros, artigos, cursos, práticas como Duolingo ou conversação com IA), estuda com o cronômetro, anota enquanto lê e revisa o que aprendeu em cartões. O Início mostra o que fazer hoje.

<p align="center">
  <img src="docs/img/inicio-celular.png" alt="Início no celular: a semana de estudo, as horas e os hábitos de hoje com os botões de começar e marcar como feito" width="23%">
  <img src="docs/img/item.png" alt="Um livro na Biblioteca, no computador: progresso em páginas, botão Começar, horas de estudo, força do hábito e a semana" width="75%">
</p>
<p align="center">
  <img src="docs/img/biblioteca.png" alt="Biblioteca no computador: abas por tipo, filtros por status e visibilidade, e a lista de itens com progresso" width="76%">
</p>
<p align="center"><sub>Telas com dados inventados.</sub></p>

Tudo funciona sem a parte social: dá para ter uma conta com a biblioteca toda privada. O social é opcional e serve para descobrir coisas boas e ver o que outras pessoas estão estudando, não para montar vitrine ou currículo, que já têm lugar próprio (LinkedIn, Lattes, ResearchGate). Veja o [ADR 0043](docs/adr/0043-diario-de-estudo-social-opcional.md).

**Versão 0.8:** uma aplicação Django para servidor web (individual ou multiusuário) e desktop offline (uso pessoal, sem cadastro). Inclui anotações livres, produções, cartões por coleção e backup portátil com capas. A transferência entre dispositivos é manual, sem sincronização automática.

## O que tem

| Interface | Endereço | Para quê |
|---|---|---|
| Início | `/` | o que fazer hoje: hábitos que faltam (▶ e ✓ feito), cartões para revisar, continuar e a semana numa linha |
| Biblioteca → Itens | `/meus/` | seus itens, com abas por tipo, filtro por status, tópico, coleção ou texto, e visões estante (capa oficial pelo ISBN, que também dá a cor da lombada na lista), lista, tabela e kanban; "+" adiciona livro, e-book, prática, artigo ou outro item |
| Item (seu) | `/meus/<id>/` | abas **Estudo** (cronômetro, sessões, hábito), **Anotações** (Markdown, status, tópicos, diário de leitura) e **Cartões** |
| Biblioteca → Produções | `/producoes/` | acompanhe suas produções por etapa, independentemente do estado de estudo |
| Caderno → Anotações | `/caderno/anotacoes/` | notas livres privadas em Markdown, com tópicos, fixação, busca e importação Markdown/TXT/ZIP |
| Cartões | `/cartoes/` | o que você aprendeu, com revisão espaçada em rodadas e exportação para o Anki |
| Biblioteca → Coleções | `/colecoes/` | trilhas de estudo (em ordem, com progresso) e projetos: recursos de um artigo, TCC, software ou disciplina, com situação (em avaliação, em uso, descartada), nota de uso e exportação BibTeX |
| Progresso | `/progresso/` | aba **Resumo** (ofensiva, meta semanal, minutos por semana, tempo por coleção, tópico e item) e aba **Sessões** (`/progresso/sessoes/`: o que você estudou, dia a dia, com exportação CSV e .ics) |
| Feed | `/feed/` | registros públicos de quem você segue |
| Pessoas | `/pessoas/` | buscar por nome ou @username e seguir (pede login; ADR 0117) |
| Conta | `/conta/` | nome, bio e visibilidade padrão dos novos itens; trocar a senha e apagar a conta |
| Perfil | `/u/<username>/` | o que alguém estuda e já concluiu; seguir (pede login; a constância aparece só para amigos, quem a pessoa segue de volta, ou para quem ela escolher em Conta) |
| Item | `/item/<id>/` | média das avaliações públicas e quem registrou (sem login, só quantos; ADR 0119); "atualizar dados" para quem cadastrou |
| Admin | `/admin/` | ver e corrigir qualquer dado (só superusuário; endereço e redes por `AT_ADMIN_CAMINHO` e `AT_ADMIN_REDES`) |

**Primeiro acesso:** depois de criar a conta, uma tela de boas-vindas pergunta o que você está estudando agora, sobre quais assuntos, quantos dias por semana quer estudar e se seus estudos aparecem no perfil (tudo pode ser pulado). Em Meus itens, um cartão de primeiros passos mostra o que falta experimentar e some quando tudo é feito (ou quando você oculta).

**Anotações em Markdown:** as anotações de um item (aba *Anotações*) e as notas de contexto nas coleções aceitam Markdown (negrito, listas, checklists `- [ ]`, tabelas, código, citações, links), com abas *Escrever | Visualizar*. Por segurança, HTML embutido aparece como texto e imagens não são carregadas.

**Item sem link:** um livro impresso ou uma disciplina presencial pode ser cadastrado só pelo título.

**Tipos de item:** artigo, livro, capítulo, tese (doutorado), dissertação (mestrado), curso, vídeo, palestra, podcast, documentação, repositório/código e outro. Com DOI, o tipo vem do Crossref; com link, escolha no cadastro. Quem cadastrou pode corrigir tipo, título, autores, ano e URL depois (o item é compartilhado, então a correção vale para todos).

**Livros pelo ISBN:** cole o ISBN (com ou sem hífens) onde se cola o DOI; título, autores, editora, ano e número de páginas vêm da Open Library ou do Google Books, e o progresso já começa com o total de páginas.

**Cartões:** guarde o que aprendeu (uma expressão em inglês, um termo, um trecho com a página), com significado, exemplo, tópicos e o item de onde veio. Ficam na página *Cartões* e na aba Cartões de cada item. Nas listas aparece só a frente, e um toque revela a resposta. Para guardar de outro app, selecione o texto e use *Compartilhar → Cotidia* (Android, com o app instalado), ou o favorito "＋ Cartão" no computador. A lista mostra 50 por vez.

**Revisão espaçada:** *Revisar* mostra um cartão por vez em rodadas de até 20, com os que vencem hoje: primeiro os atrasados, depois os novos. A agenda segue as caixas de Leitner: "Sabia" faz o cartão voltar em 1, 3, 7, 16, 35 e depois 60 dias; "Não sabia" faz ele voltar hoje. Quando nada vence, a página mostra "Em dia ✓". Para o algoritmo do Anki, exporte (*Arquivo → Importar* no Anki).

**Progresso e constância:** informe o total de páginas, aulas ou minutos de um item (ou escolha medir em porcentagem, para e-books e cursos como o Busuu, ou em posições do Kindle) e, a cada sessão, onde parou; o cartão mostra a barra ("212 de 616 páginas") e a página do item estima quanto falta no seu ritmo. As datas de início e conclusão são preenchidas sozinhas ao mudar o status. Em Progresso, o calendário dos últimos 12 meses mostra a constância dia a dia, e "Ano em números" traz metas anuais ("12 livros em 2027"), horas, dias com estudo, maior sequência, concluídos e tópicos.

**Backup e exportação:** em Conta → Exportar, escolha tudo ou só algumas coleções, em JSON (para guardar ou importar), ZIP portátil com capas ou Markdown (para ler no GitHub, MkDocs ou Obsidian: trilha vira checklist, projeto vira lista de recursos com a situação; uma coleção baixa um `.md`, várias um `.zip`). O JSON completo leva itens, notas, coleções, sessões, meta e quem você segue (sem senha nem tokens). A importação mostra uma prévia e só acrescenta: nada do que você já tem é alterado, e importar o mesmo arquivo de novo não duplica. Por padrão tudo entra como privado; marque "manter a visibilidade do arquivo" para restaurar o que era público. Serve para backup e para levar seus dados entre servidor, desktop e Android. O ZIP portátil (até 8 MB, com JSON de até 5 MB) inclui capas; o JSON sozinho não inclui as imagens. O intercâmbio não substitui o backup operacional do banco, não restaura o tema nem converte o histórico de rodadas de revisão do Android em sessões de estudo Django.

**Autores e veículos:** autores, periódicos, eventos, editoras, plataformas e instituições ficam em tabelas compartilhadas. Ao digitar, o sistema sugere os já cadastrados, e grafias diferentes do mesmo nome ("Câmara, Gilberto" e "Gilberto Camara", "YouTube" e "Youtube") viram um só. Com DOI, o Crossref traz periódico, editora, volume, número e páginas; links do YouTube trazem título e canal; Coursera, Udemy, GitHub, arXiv e outras plataformas são reconhecidas pelo endereço. Cada autor e veículo tem uma página com os itens públicos dele. Duplicatas que escaparem são mescladas no admin. O BibTeX das coleções sai com journal, booktitle, publisher, school, volume e páginas.

**Tempo de estudo:** na página de um item, "Começar agora" liga um cronômetro (fica visível no topo de todas as páginas até você parar), ou lance os minutos à mão. A **ofensiva** conta semanas seguidas cumprindo a meta (padrão: 4 dias por semana; dá para trocar por minutos semanais). A semana atual só entra na conta quando a meta é batida, mas também não quebra a sequência antes de domingo. Sessões e metas são sempre privadas.

**Durante a sessão:** o cronômetro pode ser pausado, tem modo foco (blocos de 25 minutos) e um ✎ para anotar enquanto estuda, com atalhos para resumo (do que a sessão tratou), destaque (com a página ou o capítulo), ideia e dúvida; um ↗ abre o site ou app do item. Ao parar, dá para corrigir os minutos, dizer onde parou, salvar, descartar ou continuar. Cada item pode ter uma meta de dias por semana (aba Estudo), com calendário e força do hábito. Os itens com meta formam a lista **Hoje**, no Início: o que falta e o que já foi feito, com ▶ para começar e **✓ feito** para registrar sem cronômetro.

**Sessões e diário:** a aba Sessões de Progresso lista o que você estudou, agrupado por dia, com horário, item e começo da anotação; um toque abre a sessão para corrigir. O **Diário de leitura** de um item junta as anotações de todas as sessões, separando destaques, ideias e dúvidas, e baixa em `.md`. Qualquer anotação vira cartão pelo "+ cartão"; selecionar parte dela faz um cartão só com a seleção. As sessões saem em CSV (colunas no formato do Toggl) e em `.ics`, para abrir num calendário.

Um item pode estar em várias coleções, e cada coleção guarda a própria nota sobre ele ("usar na seção 2"). Dentro de uma coleção, **seções** agrupam os itens: módulos de uma trilha (RDF, SPARQL, OWL), com progresso por seção, ou partes de um artigo (Introdução, Trabalhos relacionados), que viram comentários no BibTeX exportado.

**Visões:** Meus itens e as coleções podem ser vistos como **Estante** (capas), **Lista**, **Tabela** (colunas ordenáveis) ou **Kanban** (colunas por estado; nos projetos, por situação: em avaliação, em uso, descartada). No kanban, arraste os cartões no computador ou use "mover para…" em qualquer tela. A visão escolhida fica salva por página.

Registros e coleções são **privados por padrão**. Em **Conta**, dá para fazer os novos itens nascerem públicos (vale também para o que for adicionado pelo Claude). Quem ainda não tem nada público não aparece na lista de Pessoas, só numa busca pelo username exato. Só os marcados como públicos aparecem no perfil, no feed, na página do item e na média de avaliações.

## Documentação

A documentação também é publicada em site, em <https://profsergiocosta.github.io/cotidia/> (MkDocs; para ver localmente: `pip install -r requirements-docs.txt` e `mkdocs serve`).

- [Arquitetura](docs/arquitetura.md): visão geral no modelo arc42, com diagramas C4, modelo de dados, segurança e riscos.
- [Linguagem visual](docs/ux/linguagem-visual.md): cores com função, tipografia e os fundamentos de design.
- [Desempenho](docs/desempenho.md): como medimos com dados de anos de uso, o que mudou e como medir de novo (`scripts/desempenho`).
- [Migração do SQLite para o PostgreSQL](docs/migracao-sqlite-postgres.md): a rotina passo a passo, a conferência e como voltar.
- [Usar o Cotidia numa turma](docs/turma.md): o `.env` da turma, as contas dos alunos em lote, os links de criar senha e o fim da disciplina.
- [Teste de invasão da configuração de turma](scripts/teste-de-invasao/README.md): como repetir o teste numa cópia local; achados e correções na ADR 0123.
- [Guia de uso](docs/guia-de-uso.md): as telas principais, para quem abre o app pela primeira vez.
- [Configuração](docs/configuracao.md): todas as variáveis `AT_` do `.env`, por assunto.
- [Como contribuir](CONTRIBUTING.md), [Código de Conduta](CODE_OF_CONDUCT.md) e [Segurança](SECURITY.md) (como avisar de uma falha).
- [CHANGELOG](CHANGELOG.md): as mudanças de cada versão.
- [Decisões de arquitetura (ADRs)](docs/adr/README.md): o porquê de cada escolha, no formato MADR. Toda decisão nova ganha um ADR.

## App desktop (uso pessoal, sem instalar nada)

Baixe o executável do seu sistema em **Releases** (a partir da 0.7.0). Quem tem acesso ao repositório também acha os de teste na aba **Actions** (workflow *Desktop*, artefatos):

- **Windows:** `cotidia-windows.exe`. Na primeira vez, o SmartScreen avisa que o app não é assinado: *Mais informações → Executar assim mesmo*.
- **macOS:** não há executável pronto (o CI deixou de gerar para economizar minutos). Rode a partir do código, como no fim desta seção, ou gere o app com `pyinstaller --noconfirm desktop/cotidia.spec` depois de `pip install ".[desktop]"`.
- **Linux:** `chmod +x cotidia-linux && ./cotidia-linux`. Abre no navegador padrão.

O app abre numa janela própria, já com você dentro (sem conta nem senha). Feed, pessoas e perfil público ficam escondidos: é o modo de uma pessoa só. Para fechar, feche a janela ou use **Encerrar**.

Em **Configurações**, veja as opções de armazenamento e portabilidade:

- **Backup e portabilidade:** o banco e as capas ficam neste computador. Em Conta → Exportar, baixe JSON ou ZIP com capas para importar em outro dispositivo; use Markdown para leitura. Os backups diários de segurança (JSON e SQLite, até 30 de cada) ficam na pasta local de dados, em `backups/`. Guarde cópias fora da máquina. O backup SQLite não inclui os arquivos de mídia; preserve também `midia/`.
- **Instalações antigas:** não há mais sincronização de pasta. O banco local continua valendo; a pasta antiga não é modificada. Se precisar recuperar o banco da pasta anterior, feche todas as instalações antigas e execute `python -m desktop --recuperar-pasta-antiga` (ou o executável com a mesma opção). A versão local é guardada em `recuperacao/` antes da troca. Para confirmar a opção de manter a versão local (ou começar sem o banco antigo), use `--manter-local`. Não há mesclagem automática.
- **Cofre do Obsidian:** as coleções aparecem em `Cotidia/` dentro do cofre (até a ADR 0113, `Academic Tracker/`; o app limpa a pasta antiga), atualizadas poucos segundos depois de cada mudança. É só leitura: edições lá são sobrescritas. Com o cofre sincronizado, dá para consultar as trilhas no celular.

Para transferir dados pessoais entre Docker, desktop e Android: exporte JSON ou ZIP com capas na origem e importe em **Conta** no Django ou pela opção de importação do Android. Confira a prévia. A importação acrescenta dados, não sobrescreve os existentes. Antes de atualizar uma instalação, faça backup do banco e preserve a mídia.


Para rodar o modo desktop a partir do código (Python 3.12 ou superior): `pip install -e ".[desktop]"` e `python -m desktop` (`--sem-janela` abre no navegador; o banco local só admite uma instância do lançador).

## Rodar com Docker (recomendado para testar em outra máquina)

Só precisa do Docker. O banco SQLite fica num volume (`dados`), então sobrevive a `docker compose down` e a atualizações da imagem. Para um servidor usado todo dia, dá para trocar por PostgreSQL (veja [Migrar do SQLite para o PostgreSQL](#migrar-do-sqlite-para-o-postgresql)).

```bash
git clone https://github.com/profsergiocosta/cotidia && cd cotidia
cp .env.exemplo .env
# gera uma chave secreta aleatória e grava no .env
sed -i "s/^AT_CHAVE_SECRETA=.*/AT_CHAVE_SECRETA=$(openssl rand -hex 32)/" .env
docker compose up -d --build
docker compose ps              # espere aparecer "Up ... (healthy)"
docker compose exec web python manage.py createsuperuser
```

> **Não pule a chave.** Com a chave de exemplo (`troque-esta-chave`), o app se recusa a subir e o container fica reiniciando (`Restarting (1)` no `docker compose ps`). Para confirmar, rode `docker compose logs web --tail 20`: a última linha diz `defina uma AT_CHAVE_SECRETA própria`. Gere a chave com o comando `sed` acima e rode `docker compose up -d` de novo.
>
> No macOS, o `sed` precisa de `-i ''` em vez de `-i`. Sem `openssl`, gere a chave com `python3 -c "import secrets; print(secrets.token_hex(32))"` e cole no `.env`.

Abra http://localhost:8000. Para acessar de outro computador da rede, inclua o IP da máquina em `AT_HOSTS` no `.env` (ex.: `localhost,127.0.0.1,192.168.0.10`) e rode `docker compose up -d` de novo.

| Tarefa | Comando |
|---|---|
| Ver os logs | `docker compose logs -f web` |
| Atualizar depois de um `git pull` | `docker compose up -d --build` (as migrações rodam sozinhas) |
| Backup do banco | `docker compose exec web python manage.py backup` e `docker compose cp web:/data/backups ./backups` |
| Parar | `docker compose down` (os dados ficam no volume) |
| Apagar tudo, inclusive os dados | `docker compose down -v` |

Atrás de HTTPS (num servidor com domínio), use `AT_HTTPS=1` e `AT_ORIGENS_CONFIAVEIS=https://seu.dominio`.


## No celular (app instalável)

O Cotidia é um PWA: aberto por HTTPS no celular, o menu do navegador oferece **Instalar app** (Android) ou **Adicionar à Tela de Início** (iPhone), e ele passa a abrir em tela cheia, com ícone próprio. Nenhuma página com dados fica guardada no aparelho; sem conexão, aparece um aviso.

- **Testar pelo Wi-Fi de casa, com o Docker no computador:** ponha o IP do computador em `AT_HOSTS` (veja `hostname -I`), `AT_HTTPS=0`, `docker compose up -d` e abra `http://IP:8000` no celular. Para poder instalar sem HTTPS, no Chrome do Android abra `chrome://flags`, ative **Insecure origins treated as secure** com `http://IP:8000` e reinicie o Chrome.
- **De qualquer lugar:** use o Tailscale (abaixo), que dá HTTPS válido.

## No ar só para você (máquina virtual + Tailscale)

Para usar no celular e em qualquer lugar sem expor o app na internet: o servidor só responde dentro da sua rede privada do [Tailscale](https://tailscale.com) (gratuita para uso pessoal), com HTTPS válido.

1. **Na VM**, instale Docker e Tailscale (`curl -fsSL https://tailscale.com/install.sh | sh`), rode `sudo tailscale up` e entre com sua conta.
2. Instale o Tailscale no celular e no notebook, na mesma conta.
3. Clone o repositório e crie o `.env` (troque a chave como acima), com o nome da VM no Tailscale (aparece em `tailscale status`, algo como `vm-ufma.tail1234.ts.net`):
   ```
   AT_HOSTS=vm-ufma.tail1234.ts.net,localhost,127.0.0.1
   AT_ORIGENS_CONFIAVEIS=https://vm-ufma.tail1234.ts.net
   AT_HTTPS=1
   AT_PUBLICAR=127.0.0.1:8000
   AT_CADASTRO=0
   AT_SOCIAL=0
   ```
   `AT_SOCIAL=0` tira feed, perfis e seguir: num servidor só seu, a navegação fica com Coleções, Itens, Cartões e Progresso.
   `AT_PUBLICAR` faz a porta 8000 existir só dentro da VM: ninguém na rede da UFMA a alcança.
4. `docker compose up -d --build` e `docker compose exec web python manage.py createsuperuser`.
5. `sudo tailscale serve --bg 8000`. Na primeira vez, ele pede para ligar HTTPS no painel do Tailscale.
6. Abra `https://vm-ufma.tail1234.ts.net` no celular (com o Tailscale ligado). No navegador, *Adicionar à tela inicial* cria o ícone.

**Pela VPN da UFMA, em vez do Tailscale:** publique a porta no IP interno da VM (`AT_PUBLICAR=10.x.x.x:8000`, `AT_HOSTS=10.x.x.x`, `AT_HTTPS=0`) e feche o cadastro com `AT_CADASTRO=0`, porque qualquer pessoa conectada à VPN alcança a página; crie sua conta com `createsuperuser`. O login pausa por 15 minutos depois de 5 senhas erradas para a mesma conta no mesmo endereço, 20 para a conta vindas de qualquer endereço ou 50 de um mesmo endereço em contas diferentes (`AT_LOGIN_TENTATIVAS`, `AT_LOGIN_TENTATIVAS_CONTA`, `AT_LOGIN_TENTATIVAS_IP`, `AT_LOGIN_BLOQUEIO_MINUTOS`; ADR 0098). Atrás do `tailscale serve` ou do Funnel, cada pessoa conta pelo próprio endereço; com outro proxy, ponha o endereço dele em `AT_PROXIES_CONFIAVEIS`.

**Antes de abrir para fora (Funnel, ADR 0117):** com `AT_CADASTRO=0`, deixe o admin só para os seus aparelhos na tailnet com `AT_ADMIN_REDES=100.64.0.0/10,fd7a:115c:a1e0::/48` (de fora, ele responde 404) e, se quiser, troque o endereço com `AT_ADMIN_CAMINHO=gestao-algo`. Perfil, Pessoas e seguidores já pedem login, e a constância de conta nova aparece só para amigos (quem a pessoa segue de volta). Nas páginas de item, coleção e autor, quem não entrou vê as obras e quantas pessoas as estudam, mas não quem (ADR 0119). A página manda uma Content-Security-Policy que só deixa rodar os scripts do próprio app; se alguma tela parar de responder no navegador, `AT_CSP=relatorio` libera tudo e mostra no console o que seria bloqueado.

**Trocar a senha ou apagar a conta:** cada pessoa faz isso em **Conta → Acesso**. Apagar leva tudo o que era da pessoa e pede o usuário e a senha; a conta de quem administra não se apaga por ali (ADR 0113).

**Turma de disciplina:** o passo a passo está em [Usar o Cotidia numa turma](docs/turma.md): as linhas do `.env` (termo, vitrine fechada, sessão de 12 horas, admin só pelo Tailscale), como criar as contas dos alunos de uma vez e entregar os links, e como apagar tudo no fim. Em resumo, as contas saem de uma lista com usuário e nome:
```
docker compose exec -T web python manage.py criar_turma < alunos.csv > links.csv
```
ou, para uma pessoa, no `manage.py shell`: `from tracker.turma import aluno` e `aluno("ana.silva", "Ana Silva")`. O endereço do link vem de `AT_HOSTS` e `AT_HTTPS`, e cada link vale uma vez e vence em 72 horas (ADRs 0120 a 0124).

**Senha esquecida:** no `/admin`, abra a conta da pessoa e use **Gerar link para criar senha nova**. Mande o link só para ela, em mensagem direta: vale uma vez e vence em 72 horas (`AT_LINK_SENHA_HORAS`; ADR 0099). Gere-o pelo endereço que os alunos usam, não por `localhost`. Não precisa de e-mail.

**Avisos do cronômetro (notificações, ADR 0093):** para o celular avisar o fim do bloco, o fim da pausa e o cronômetro esquecido mesmo com a tela apagada, gere as chaves e cole no `.env`:
```
docker compose run --rm web python manage.py gerar_vapid
```
Ponha seu e-mail em `AT_VAPID_CONTATO=mailto:...` e rode `docker compose up -d`. Depois, em **Conta → Avisos do cronômetro**, toque em **Ativar neste aparelho** (no iPhone, só com o app na tela de início, iOS 16.4+). Precisa de HTTPS (o Tailscale dá; pela VPN em `http`, não funciona) e de saída da VM para a internet (serviços de push do Google e da Apple). Sem as chaves, os avisos simplesmente não aparecem. No Android, com os avisos ligados, sair do app com o cronômetro rodando deixa uma notificação fixa ("Foco até 10:25") com **Pausar** e **Parar e salvar** (ADR 0094).

**Backup:** no Docker, o app grava sozinho uma cópia do banco por dia em `/data/backups` (guarda 30; `AT_BACKUPS` e `AT_BACKUPS_GUARDADOS`), e `docker compose exec web python manage.py backup` grava uma na hora. Isso protege de erros e exclusões; contra perda da VM, copie de vez em quando para fora: `docker compose exec -T web tar -C /data -cf - backups | tar -xf -` (o `docker compose cp` também serve, mas na VM deu *permission denied*). A exportação JSON em **Conta → Exportar** também serve. Com PostgreSQL, os backups são arquivos `.dump` do `pg_dump`; para restaurar um: `docker compose exec -T db pg_restore -U cotidia -d cotidia --clean --if-exists < backups/academic_tracker-AAAA-MM-DD.dump`.

### Migrar do SQLite para o PostgreSQL

O SQLite continua o padrão (e é o do app desktop). No servidor, o PostgreSQL aguenta melhor o uso simultâneo do celular, do computador e dos avisos (ADR 0095). A cópia leva tudo: contas e senhas, itens, coleções, sessões, cartões. As capas continuam em `/data/midia`, e o arquivo SQLite fica intacto em `/data`, para voltar atrás se preciso.

```bash
cd cotidia && git pull
docker compose up -d --build            # ainda no SQLite: aplica as migrações novas
docker compose exec web python manage.py backup          # cópia do SQLite em /data/backups
docker compose exec -T web cat /data/academic_tracker.db > antes-do-postgres.db   # e uma fora do volume

# Liga o PostgreSQL no .env
echo "COMPOSE_FILE=compose.yaml:compose.postgres.yaml" >> .env
echo "AT_PG_SENHA=$(openssl rand -hex 24)" >> .env

docker compose stop web                 # ninguém escreve durante a cópia
docker compose run --rm web python manage.py copiar_do_sqlite /data/academic_tracker.db
docker compose up -d
```

O `copiar_do_sqlite` cria as tabelas, copia e mostra quantos registros de cada tipo foram, conferindo que as contagens batem dos dois lados; termina com `Pronto: N registros copiados, contagens iguais.` Ele se recusa a copiar para um banco que já tenha dados. Depois, entre no app e confira se está tudo lá.

**Para voltar ao SQLite:** apague as linhas `COMPOSE_FILE` e `AT_PG_SENHA` do `.env` e rode `docker compose up -d`. O que foi feito depois da troca fica só no PostgreSQL (leve com Conta → Exportar e Importar).

**Guarde a `AT_PG_SENHA`:** ela está só no `.env`, e o volume `postgres` só abre com ela.

A rotina completa, com a conferência depois da troca e o que aconteceu na primeira migração da VM, está em [docs/migracao-sqlite-postgres.md](docs/migracao-sqlite-postgres.md).

## Rodar sem Docker (desenvolvimento)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python manage.py migrate
python manage.py createsuperuser        # sua conta (também dá acesso ao /admin/)
AT_DEBUG=1 uvicorn config.asgi:application --reload
```

Abra http://localhost:8000. O banco é um arquivo SQLite (`academic_tracker.db`), sem servidor de banco para instalar.

`python manage.py runserver` também funciona (sem o backup diário automático). Pelo uvicorn, o modo de depuração só liga com `AT_DEBUG=1`; sem ele, o app exige uma `AT_CHAVE_SECRETA` própria, como em produção.

A lista completa, com o que cada uma faz, está em [docs/configuracao.md](docs/configuracao.md).

| Variável | Padrão | Uso |
|---|---|---|
| `AT_DEBUG` | `1` no `runserver` e nos testes; `0` pelo uvicorn | `0` em produção (liga cookies seguros e exige chave) |
| `AT_HSTS_SEGUNDOS` | `0` | liga o HSTS num endereço público (comece com `3600`) |
| `AT_REDIRECIONAR_HTTPS` | `0` | `1` manda http para https; pede `AT_HTTPS=1` e um proxy que avise que é HTTPS |
| `AT_CHAVE_SECRETA` | chave de desenvolvimento | `SECRET_KEY` do Django; obrigatória com `AT_DEBUG=0` |
| `AT_HOSTS` | `127.0.0.1,localhost` | hosts aceitos |
| `AT_ORIGENS_CONFIAVEIS` | vazio | origens para CSRF, ex. `https://tracker.exemplo.org` |
| `AT_BANCO` | `academic_tracker.db` | caminho do arquivo SQLite (a pasta dele guarda também a mídia) |
| `AT_BANCO_URL` | vazio | `postgres://usuario:senha@host:5432/nome` usa PostgreSQL (`pip install -e ".[postgres]"`) |

## Assistentes de IA (MCP)

O servidor MCP, que deixava um assistente de IA (Claude Code, LM Studio) registrar estudos, saiu do código (ADR 0074). O último estado está no ramo `mcp-arquivado`; volta quando houver servidor público com OAuth.

## Estrutura

```
config/            settings, urls, asgi (Django e backup diário)
desktop/           lançador do app desktop e receita do PyInstaller
tracker/
  models.py        Item = catálogo compartilhado; Registro = sua relação com o item
  servicos.py      regras de negócio e autorização (as páginas passam por aqui)
  recursos.py      o que está ligado em cada modo (web, desktop)
  desktop.py       trava local, recuperação legada, backup diário, espelho no Obsidian
  portabilidade.py exportação e importação em JSON
  exportar_md.py   coleções em Markdown
  catalogo.py      autores e veículos compartilhados (sugestões, mesclagem, plataformas)
  colecoes.py      coleções: trilhas, projetos, ordem, progresso, BibTeX
  estudo.py        sessões, cronômetro, meta semanal, ofensiva, dashboard
  views.py         páginas (só traduzem HTTP <-> serviços)
  crossref.py      metadados por DOI
  admin.py         configuração do /admin/
  templates/       HTML
tests/             pytest-django; test_privacidade.py guarda a regra principal
scripts/desempenho dados falsos e medição de páginas (docs/desempenho.md)
```

## Qualidade e segurança

```bash
ruff check .                                   # lint (inclui regras de segurança)
python manage.py makemigrations --check        # migrações em dia
pytest -q                                      # testes
bandit -q -r config tracker -x tracker/migrations
pip-audit                                      # dependências vulneráveis
```

O mesmo roda no GitHub Actions (`.github/workflows/ci.yml`) a cada push, junto com o `pip-audit` das versões fixadas e o gitleaks, que procura senhas e chaves no histórico do git. Os testes incluem uma varredura que entra como outra pessoa em todas as rotas e confere que nada privado vaza (`tests/test_varredura_autorizacao.py`).

### Versões das dependências

O `pyproject.toml` diz o mínimo de cada dependência; o `requirements.txt` fixa a versão exata, com hash, e é o que a imagem Docker instala. O Dependabot (`.github/dependabot.yml`) junta as versões novas num PR só, uma vez por mês; falha de segurança conhecida abre PR na hora. Para gerar o arquivo de novo depois de mudar o `pyproject.toml` (com Python 3.13, o mesmo da imagem):

```bash
pip install pip-tools
pip-compile --generate-hashes --extra postgres --allow-unsafe --strip-extras -o requirements.txt pyproject.toml
```

## Origem

A ideia vem do TCC "AcademicTracker: Uma rede social com foco em alunos de graduação", de Carlos Eduardo Ferreira Silva e Daniel Tavares de Souza (BICT/UFMA, 2022). Esta versão mantém curadoria, acompanhamento de progresso e perfil público, e deixa de fora mensagens, vagas e feed de posts livres.

## Licença

Copyright (C) 2026 Sérgio Souza Costa.

O Cotidia é software livre: você pode usar, estudar, modificar e redistribuir o código nos termos da [GNU Affero General Public License](LICENSE), versão 3 ou (a seu critério) qualquer versão posterior. Ele é distribuído na esperança de ser útil, mas **sem nenhuma garantia**, nem mesmo a de adequação a um uso específico.

Se você hospedar uma versão modificada para outras pessoas usarem pela rede, a AGPL pede que o código dessa versão fique disponível para quem a usa (seção 13 da licença).

## Como citar

Costa, S. S. (2026). *Cotidia: diário e hábito de estudo* [Software]. Zenodo. https://doi.org/10.5281/zenodo.25653919

Esse DOI representa todas as versões e leva sempre à mais recente. Para citar uma versão exata, use o DOI dela no Zenodo (a 0.7.0 é [10.5281/zenodo.25653920](https://doi.org/10.5281/zenodo.25653920)). Os dados de citação também estão em [`CITATION.cff`](CITATION.cff) (o GitHub mostra o botão *Cite this repository*).
