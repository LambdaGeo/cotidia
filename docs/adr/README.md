# Registros de decisão de arquitetura (ADRs)

Formato [MADR](https://adr.github.io/madr/). Como funciona: [0001](0001-registrar-decisoes-em-adrs.md). Visão geral do sistema: [arquitetura.md](../arquitetura.md).

Para uma decisão nova, copie [`modelo.md`](modelo.md) com o próximo número.

| Nº | Decisão | Status |
|---|---|---|
| 0001 | [Registrar decisões de arquitetura em ADRs](0001-registrar-decisoes-em-adrs.md) | Aceita |
| 0002 | [Django com SQLite como base do sistema](0002-django-e-sqlite.md) | Aceita (substitui a v0.1 em FastAPI) |
| 0003 | [Sem API REST no MVP; o MCP é a interface programática](0003-sem-api-rest-no-mvp.md) | Aceita |
| 0004 | [Autorização centralizada na camada de serviços](0004-autorizacao-na-camada-de-servicos.md) | Aceita |
| 0005 | [Responder 404, e não 403, a recursos privados de outra pessoa](0005-404-para-recursos-de-outros.md) | Aceita |
| 0006 | [Catálogo compartilhado (Item) separado do registro pessoal (Registro)](0006-catalogo-compartilhado-e-registro-pessoal.md) | Aceita |
| 0007 | [Privado por padrão, com visibilidade padrão configurável](0007-privado-por-padrao.md) | Aceita (ajustada em 2026-11-28) |
| 0008 | [Servidor MCP via HTTP, autenticado por token pessoal](0008-mcp-com-token-pessoal.md) | Substituída por 0074 |
| 0009 | [Metadados pelo Crossref e itens só com título](0009-metadados-crossref-e-item-sem-link.md) | Aceita (item sem link em 2026-11-28) |
| 0010 | [Coleções com dois tipos, seções e dados por entrada](0010-colecoes-trilhas-e-projetos.md) | Aceita (situações revistas em 0011) |
| 0011 | [Projeto genérico, com situações Em avaliação, Em uso e Descartada](0011-projeto-generico.md) | Aceita (revê parte de 0010) |
| 0012 | [Ofensiva conta semanas cumprindo uma meta semanal](0012-ofensiva-semanal.md) | Aceita |
| 0013 | [Sessões de estudo, com cronômetro e lançamento manual](0013-sessoes-e-cronometro.md) | Aceita |
| 0014 | [Cinco estados de estudo](0014-estados-de-estudo.md) | Aceita |
| 0015 | [Três visões fixas (Cards, Tabela, Kanban), lembradas por página](0015-visoes-fixas.md) | Aceita |
| 0016 | [Docker: imagem única, SQLite em volume e recusa de chave fraca](0016-docker-imagem-unica.md) | Aceita |
| 0017 | [Boas-vindas pulável e cartão de primeiros passos](0017-boas-vindas-e-primeiros-passos.md) | Aceita |
| 0018 | [Exportação e importação em JSON versionado, mesclando sem duplicar](0018-exportacao-importacao-json.md) | Aceita |
| 0019 | [Exportação em Markdown portátil (GitHub, MkDocs e Obsidian)](0019-exportacao-markdown-portavel.md) | Aceita |
| 0020 | [Markdown nas notas, renderizado e sanitizado no servidor](0020-markdown-nas-notas.md) | Aceita (implementada em 2026-11-28) |
| 0021 | [Autores e veículos como tabelas compartilhadas](0021-autores-e-veiculos.md) | Aceita |
| 0022 | [Modo desktop: o mesmo código, avisado pelo lançador](0022-modo-desktop.md) | Aceita |
| 0023 | [Sincronização pessoal por pasta (Google Drive) e espelho no Obsidian](0023-sincronizacao-pessoal.md) | Substituída parcialmente pela 0134 |
| 0024 | [Progresso dentro do item, datas de início e fim, meta anual e calendário de constância](0024-progresso-datas-e-constancia.md) | Aceita |
| 0025 | [Livros pelo ISBN e unidade de medida escolhida (e-books)](0025-isbn-e-medida-do-progresso.md) | Aceita |
| 0026 | [App instalável no celular (PWA), sem guardar dados no aparelho](0026-app-instalavel-pwa.md) | Aceita |
| 0027 | [Cartões: o que se aprendeu, curto e revisável](0027-cartoes.md) | Aceita |
| 0028 | [Página do item enxuta (campos opcionais recolhidos)](0028-pagina-do-item-enxuta.md) | Aceita |
| 0029 | [Início pelas coleções e itens arquivados](0029-inicio-pelas-colecoes-e-arquivar.md) | Aceita |
| 0030 | [Continuar, social opcional e salvamento automático](0030-continuar-social-opcional-e-salvamento-automatico.md) | Aceita |
| 0031 | [Tipo "Prática" para atividades contínuas](0031-tipo-pratica.md) | Aceita |
| 0032 | [Tipos ordenados pelo uso; tese e dissertação num tipo só](0032-tipos-pelo-uso-e-tese-com-grau.md) | Aceita |
| 0033 | [Ajustes da segunda avaliação de usabilidade](0033-segunda-avaliacao-de-usabilidade.md) | Aceita |
| 0034 | ["+ Novo" por atalhos de tipo](0034-novo-por-atalhos.md) | Aceita |
| 0035 | [Itens como biblioteca: tipo, filtro lembrado e estante](0035-biblioteca-tipos-e-estante.md) | Aceita |
| 0036 | [Início pela biblioteca (Itens)](0036-inicio-pela-biblioteca.md) | Substituída por 0041 |
| 0037 | [Meta semanal por item (hábito), força do hábito e calendário](0037-meta-semanal-por-pratica.md) | Aceita |
| 0038 | [Exportar sessões para time trackers (CSV) e calendário (.ics)](0038-exportar-sessoes-csv-e-ics.md) | Aceita |
| 0039 | [Ajustes da terceira avaliação de usabilidade](0039-terceira-avaliacao-de-usabilidade.md) | Aceita |
| 0040 | [Sem o status "Abandonado"](0040-sem-status-abandonado.md) | Aceita |
| 0041 | [Início é o dia; Biblioteca junta Itens e Coleções](0041-inicio-do-dia-e-biblioteca.md) | Aceita |
| 0042 | [O app passa a se chamar Cotidia](0042-nome-cotidia.md) | Aceita |
| 0043 | [Diário e hábito de estudo; social opcional](0043-diario-de-estudo-social-opcional.md) | Aceita |
| 0044 | [Capas: gerada por padrão, oficial pelo ISBN, pessoal por foto](0044-capas.md) | Aceita |
| 0045 | [Seleção de vários itens na Biblioteca](0045-selecao-de-varios-na-biblioteca.md) | Aceita |
| 0046 | ["Esta semana" e as 12 semanas no topo do Progresso, com filtro](0046-semanas-no-topo-do-progresso.md) | Aceita |
| 0047 | [Metas da semana por tipo e por coleção](0047-metas-por-tipo-e-colecao.md) | Aceita |
| 0048 | [Ajustes de usabilidade no celular](0048-ajustes-de-usabilidade-no-celular.md) | Aceita |
| 0049 | [Cartões em grupos, por tópico ou por fonte](0049-cartoes-em-grupos.md) | Aceita |
| 0050 | [Segunda rodada de usabilidade](0050-segunda-rodada-de-usabilidade.md) | Aceita |
| 0051 | [Terceira rodada de usabilidade](0051-terceira-rodada-de-usabilidade.md) | Aceita |
| 0052 | [Revisão com o lado de cima escolhido ou misturado](0052-revisao-com-lado-misturado.md) | Aceita |
| 0053 | [Prática pode acompanhar etapas (seção 3 de 8)](0053-pratica-com-etapas.md) | Aceita |
| 0054 | [Rótulos de status neutros](0054-rotulos-de-status-neutros.md) | Aceita |
| 0055 | [Apagar várias sessões](0055-apagar-varias-sessoes.md) | Aceita |
| 0056 | [Tópicos no topo da página do item](0056-topicos-no-topo-do-item.md) | Aceita |
| 0057 | [Arquivados escondidos na coleção](0057-arquivados-escondidos-na-colecao.md) | Aceita |
| 0058 | ["Trilha", sem "de estudo"](0058-trilha-sem-de-estudo.md) | Substituída em parte |
| 0059 | [Coleção sem tipo](0059-colecao-sem-tipo.md) | Aceita |
| 0060 | [Quarta rodada de usabilidade](0060-quarta-rodada-de-usabilidade.md) | Aceita |
| 0061 | [Caderno: Diário e Cartões numa aba](0061-caderno.md) | Aceita |
| 0062 | [Quinta rodada de usabilidade](0062-quinta-rodada-de-usabilidade.md) | Aceita |
| 0063 | [Cor da barra do cronômetro pelo estado](0063-cor-da-barra-pelo-estado.md) | Aceita |
| 0064 | [Um + por aba e a meta "Geral"](0064-mais-por-aba-e-meta-geral.md) | Aceita |
| 0065 | [Referência do trecho: só página ou capítulo, numa linha própria](0065-referencia-do-trecho.md) | Aceita |
| 0066 | [Abrir o site ou app do item pelo cronômetro](0066-abrir-o-item-pelo-cronometro.md) | Aceita |
| 0067 | [Destaques, ícones de traço e cartão de qualquer anotação](0067-destaques-icones-e-cartao-de-qualquer-nota.md) | Aceita |
| 0068 | [Resumo da sessão](0068-resumo-da-sessao.md) | Aceita |
| 0069 | [Marcas das anotações em palavras](0069-marcas-das-anotacoes-em-palavras.md) | Aceita |
| 0070 | [Social para motivar: perfil, avatares e conexões](0070-social-para-motivar-perfil-e-avatares.md) | Aceita |
| 0071 | [Aba Amigos no lugar do Feed](0071-aba-amigos.md) | Aceita |
| 0072 | [Aba Estudo do item enxuta; ações no ⋯](0072-aba-estudo-enxuta.md) | Aceita |
| 0073 | [Escolha de tema: automático, claro ou escuro](0073-escolha-de-tema.md) | Aceita |
| 0074 | [Servidor MCP e "Conectar IA" fora do código](0074-ia-desligada-por-padrao.md) | Aceita |
| 0075 | [Visibilidade à vista: Detalhes na aba Estudo, atalho no ⋯ e indicador](0075-visibilidade-a-vista.md) | Aceita |
| 0076 | [Página do amigo: semana e metas primeiro; "Pessoas" sai do menu](0076-pagina-do-amigo.md) | Aceita |
| 0077 | [Comparar minutos com amigos: competição leve, opcional e só entre amigos mútuos](0077-comparar-minutos.md) | Aceita |
| 0078 | [Desafio da semana em dupla](0078-desafio-em-dupla.md) | Aceita |
| 0079 | [Cartões com várias linhas, Markdown leve e prévia](0079-cartoes-com-markdown.md) | Aceita |
| 0080 | [Telas de entrar e criar conta: marca, frase e mostrar senha](0080-telas-de-acesso.md) | Aceita |
| 0081 | [Revisão de design: cores com função, Início e Progresso](0081-revisao-de-design-inicio-progresso.md) | Aceita |
| 0082 | [Biblioteca: capas na paleta da marca e lista no lugar de cartões](0082-biblioteca-capas-e-lista.md) | Aceita |
| 0083 | [Página do item e Caderno na nova linguagem visual](0083-item-e-caderno-sem-cartoes.md) | Aceita |
| 0084 | [Layout no computador: Início em duas colunas e painel na horizontal](0084-layout-no-computador.md) | Aceita |
| 0085 | [Coleções como prateleiras, com "Sem coleção" para organizar](0085-colecoes-como-prateleiras.md) | Aceita |
| 0086 | [Posse dos dados do item: passa adiante e não trava a exclusão de contas](0086-posse-dos-dados-do-item.md) | Aceita |
| 0087 | [Ordem da lista de itens: por status e, em cada grupo, os cadastrados mais recentes](0087-ordem-da-lista-de-itens.md) | Aceita |
| 0088 | [Página do autor (e do veículo) na nova linguagem visual](0088-pagina-do-autor.md) | Aceita |
| 0089 | [Seleção de vários: "Selecionar" vira "Cancelar" no mesmo lugar](0089-selecionar-vira-cancelar.md) | Aceita |
| 0090 | [Minhas publicações: a pessoa se liga a um autor, sem status de leitura](0090-minhas-publicacoes.md) | Aceita |
| 0091 | [Comparação e desafio no perfil do amigo: "Você" sempre primeiro e com link](0091-voce-primeiro-na-comparacao.md) | Aceita |
| 0092 | [Escala da comparação de minutos: altura mínima e teto com quebra](0092-escala-da-comparacao.md) | Aceita |
| 0093 | [Avisos do cronômetro por Web Push, calculados pelo servidor](0093-avisos-do-cronometro-por-push.md) | Aceita |
| 0094 | [Notificação fixa do cronômetro no Android, com Pausar e Parar](0094-notificacao-fixa-do-cronometro.md) | Aceita |
| 0095 | [PostgreSQL opcional no servidor, SQLite continua o padrão](0095-postgresql-opcional-no-servidor.md) | Aceita |
| 0096 | [Papéis com grupos do Django: curadoria e moderação; item escondido é 404](0096-papeis-curadoria-e-moderacao.md) | Aceita |
| 0097 | [Desempenho com muitos dados: tópicos por página, Caderno em 3 meses, CSS em arquivo e gzip](0097-desempenho-com-muitos-dados.md) | Aceita |
| 0098 | [Limite de tentativas de login por conta e por endereço, com o IP real atrás do Tailscale](0098-limite-de-tentativas-de-login.md) | Aceita |
| 0099 | [Senha esquecida: link de uso único gerado pelo administrador, sem e-mail](0099-link-de-senha-gerado-pelo-admin.md) | Aceita |
| 0100 | [Capa: sai a foto pessoal, e a lombada ganha a cor da capa oficial](0100-capa-sem-foto-pessoal-e-lombada-pela-cor.md) | Aceita |
| 0101 | [Lombada com volume: luz cilíndrica, vincos e nervuras em CSS](0101-lombada-com-volume.md) | Aceita |
| 0102 | [Lombada pela forma do tipo: livro, folha, estojo e espiral](0102-lombada-pela-forma-do-tipo.md) | Aceita |
| 0103 | [Telas secundárias na linguagem visual: coleção, Kanban, Tabela, Continuar e Sessões](0103-telas-secundarias-na-linguagem-visual.md) | Aceita |
| 0104 | [Frente da capa pela forma do tipo](0104-frente-da-capa-pela-forma-do-tipo.md) | Aceita |
| 0105 | [Notas sempre privadas; no perfil, a atividade; e um botão Compartilhar](0105-notas-sempre-privadas-e-atividade-no-perfil.md) | Aceita (notas privadas em 2026-12-12; atividade e Compartilhar pendentes) |
| 0106 | ["Medir em: porcentagem", sem "(e-book)"](0106-porcentagem-sem-e-book.md) | Aceita |
| 0107 | [Meta "terminar até" e metas à vista no item](0107-meta-de-prazo-e-metas-a-vista.md) | Aceita |
| 0108 | [Edição de prática sem ano e autores](0108-edicao-de-pratica-sem-ano-e-autores.md) | Aceita |
| 0109 | [Filtro de visibilidade na Biblioteca](0109-filtro-de-visibilidade-na-biblioteca.md) | Aceita |
| 0110 | [Prática sem autores: salvar a edição os remove](0110-pratica-sem-autores.md) | Aceita |
| 0111 | [Indicar um item a um amigo](0111-indicar-item-a-um-amigo.md) | Aceita (item 5 mudado pela 0112) |
| 0112 | [Avisos de indicação e retorno a quem indicou](0112-avisos-de-indicacao.md) | Aceita |
| 0113 | [Revisão das telas para o beta](0113-revisao-de-telas-para-o-beta.md) | Aceita |
| 0114 | [Marca "Produzindo": a obra em produção na Biblioteca](0114-producao-sem-tarefas.md) (adendo: "Produzindo" como botão de ligar e desligar) | Aceita |
| 0115 | [Rótulos neutros nos cartões: Frente, Resposta e Contexto](0115-rotulos-neutros-dos-cartoes.md) | Aceita |
| 0116 | [Ajustes rápidos de segurança do roteiro de produção](0116-ajustes-rapidos-de-seguranca.md) | Aceita (item 3 mudado pela 0118) |
| 0117 | [Perfil só com login, /admin restrito e Content-Security-Policy](0117-perfil-com-login-admin-restrito-e-csp.md) | Aceita (item 1 ampliado pela 0119) |
| 0118 | [Dependabot agrupado, uma vez por mês, e imagem no Python 3.13](0118-dependabot-mensal-agrupado.md) | Aceita |
| 0119 | [Visitante não vê quem registrou um item nem quem montou uma coleção](0119-visitante-nao-ve-quem-registrou.md) | Aceita |
| 0120 | [Termo de participação para o Cotidia como experimento de disciplina](0120-termo-de-participacao.md) | Aceita |
| 0121 | [Biblioteca inteira em BibTeX e RIS e a página "Leve seus dados"](0121-leve-seus-dados.md) | Aceita |
| 0122 | [Vitrine do catálogo fechável por servidor (AT_VITRINE)](0122-vitrine-fechavel.md) | Aceita |
| 0123 | [Correções do teste de invasão de 19/12/2026](0123-achados-do-teste-de-invasao.md) | Aceita |
| 0124 | [Comando criar_turma: contas da turma em lote, com o link de criar senha](0124-criar-turma.md) | Proposta |
| 0125 | [DOI editável em "Editar dados do item"](0125-doi-editavel.md) | Aceita |
| 0126 | [Referências entre itens: o que um item cita e quem o cita](0126-referencias-entre-itens.md) | Proposta |
| 0127 | [Seção com data: o marco de uma coleção](0127-secao-com-data.md) | Aceita |
| 0128 | [Consultas: a ligação de estudo entre itens](0128-consultas.md) | Aceita |
| 0129 | [Prazo do item em Detalhes e nos Prazos do Início](0129-prazo-do-item.md) | Proposta |
| 0130 | [Filtro da Biblioteca com escolha múltipla](0130-filtro-com-escolha-multipla.md) | Proposta |
| 0131 | [Revisão de cartões como hábito, com tempo contado](0131-revisao-como-habito.md) | Proposta |
| 0132 | [Importar em lote de outros apps](0132-importar-de-outros-apps.md) | Proposta |
| 0133 | [Uso sem rede: fila da revisão e cópia das páginas lidas](0133-uso-sem-rede.md) | Proposta |
| 0134 | [Desktop local e portabilidade explícita](0134-desktop-local-portabilidade.md) | Aceita na branch de evolução |
| 0135 | [Anotações livres no Caderno](0135-anotacoes-livres.md) | Aceita na branch de evolução |
