# Guia de uso

Um passeio pelas telas principais do Cotidia, para quem abre o app pela primeira vez. Os
detalhes de cada escolha estão nos [ADRs](adr/README.md).

## A ideia

Você guarda o que está estudando (livros, artigos, cursos, vídeos e práticas como Duolingo ou
conversação), estuda com o cronômetro, anota enquanto lê e revisa o que aprendeu em cartões. A
parte social é opcional: dá para usar com tudo privado.

## Primeiro acesso

Depois de criar a conta, a tela de boas-vindas pergunta o que você está estudando, sobre quais
assuntos, quantos dias por semana quer estudar e se seus estudos aparecem no perfil. Tudo pode
ser pulado. Num servidor de turma, a primeira tela é o termo de participação.

## A barra de baixo

- **Início:** o que fazer hoje. Hábitos que faltam (▶ para estudar, ✓ para marcar feito),
  cartões para revisar, prazos das próximas semanas e a semana numa linha.
- **Biblioteca:** os seus itens, as coleções e as produções. O filtro escolhe tipo, situação e tópico (vários
  de uma vez), e a visão pode ser estante, lista, tabela ou kanban.
- **+ (no meio):** adiciona um item. Livro pelo ISBN, artigo pelo DOI, curso, prática, vídeo
  ou qualquer outro item por link.
- **Caderno:** o diário do que você anotou, as anotações livres e os cartões.
- **Progresso:** minutos por semana, ofensiva, metas e o histórico de sessões, com exportação
  em CSV e .ics.
- **Amigos:** quem você segue e o que estão estudando (só com o social ligado no servidor).

## Um item

- **Estudo:** o cronômetro (▶, pausa, parar), as sessões e a meta de hábito (dias por semana).
- **Anotações:** notas em Markdown, trechos com página, destaques, o resumo de cada sessão
  (que monta o "O que já vi" do item), referências (o que o item cita e quem o cita) e
  Consultas (outros itens que você abriu estudando este).
- **Cartões:** o que vale lembrar, frente e resposta. Qualquer anotação vira cartão.
- **⋯ e Detalhes:** visibilidade (privado, amigos ou público), prazo, tópicos, coleção e
  "Sou um dos autores", para as suas publicações.

As notas são sempre privadas. A visibilidade do item só decide se ele aparece no seu perfil.

## Cartões e revisão

**Revisar** mostra um cartão por vez, em rodadas: toque para virar e diga se sabia. No fim, os
que você errou voltam. A revisão conta como prática do próprio app, com tempo contado, e pode
virar um hábito com meta. "Parar aqui" encerra a rodada no meio. Os cartões também saem para o
Anki.

## Coleções

Uma coleção junta itens em ordem: uma trilha de estudo, os recursos de um artigo, de um TCC ou
de uma disciplina. Cada item tem situação (em avaliação, em uso, descartado) e nota de uso, e a
coleção pode ter seções com data, que aparecem nos prazos do Início. Sai em BibTeX, RIS e
Markdown.

## Produções

Na Biblioteca, abra **Produções** para acompanhar trabalhos, artigos e projetos que você marcou como produção. As etapas são A definir, Planejada, Em produção, Em espera, Concluída e Publicada; não alteram o estado de estudo. As sugestões por autoria dependem de confirmação.

## Anotações livres

No Caderno, abra **Anotações** para registrar ideias e trechos sem vincular uma sessão.
Título, item e coleção são opcionais; o texto aceita Markdown. Fixe notas importantes,
pesquise por texto ou tópico e crie cartões a partir de uma anotação. As notas permanecem
privadas mesmo quando o item ou a coleção é público. A exclusão de um vínculo não apaga
a nota. Tanto no servidor como no desktop, a exportação JSON inclui as anotações e a
importação preserva as que já existem pelo identificador portátil.
Em Anotações → Importar Markdown, texto ou ZIP, pré-visualize arquivos do Notion ou Obsidian.
Pastas podem virar coleções; anexos não são importados. Limite de 5 MB (também descompactado)
e 500 notas por vez. Cada anotação pode ser baixada como Markdown.

## Conta e backup

- **Preferências:** visibilidade padrão dos itens novos, minhas publicações e avisos do
  cronômetro no aparelho. O tema (automático, claro ou escuro) fica no menu.
- **Backup:** baixar tudo em JSON ou ZIP portátil com capas e trazer de volta, e importar de outros apps (BibTeX, RIS,
  Anki, Goodreads e StoryGraph), sempre com prévia e só acrescentando.
- **Leve seus dados:** como levar a biblioteca, as anotações, os cartões e o tempo de estudo
  para outros apps (BibTeX, RIS, Markdown, Anki, CSV e .ics).
- **Acesso:** trocar a senha e apagar a conta.

## No celular

Abra o endereço do servidor no navegador e use *Adicionar à tela inicial*: o Cotidia vira um
app com ícone. Sem rede, as páginas já lidas abrem pela cópia, e as respostas da revisão
esperam numa fila até a rede voltar.

## App desktop

Para usar sozinho, sem servidor: baixe o executável em *Releases* (Windows ou Linux; no macOS,
rode a partir do código). O app abre já com você dentro, sem conta nem senha, e guarda tudo no computador. Em
*Configurações* mostra o destino dos backups locais e dá acesso à exportação e importação.
Não há sincronização de banco: para usar outro dispositivo, transfira o JSON (até 5 MB) ou ZIP com capas (até 8 MB) manualmente. A importação acrescenta dados e preserva os registros existentes. O tema e o histórico de rodadas de revisão do Android não são restaurados pelo Django. Antes de atualizar, guarde uma cópia do banco e da mídia.
O espelho opcional de coleções no Obsidian continua disponível. Veja a seção
[App desktop](../README.md#app-desktop-uso-pessoal-sem-instalar-nada) do README.
