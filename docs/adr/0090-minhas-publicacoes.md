# 0090. Minhas publicações: a pessoa se liga a um autor, sem status de leitura

- Status: Aceita
- Data: 2026-12-09

## Contexto e problema

Professores e pesquisadores querem guardar no Cotidia os artigos e livros que escreveram. Hoje
a única forma de pôr um item na conta é o registro, que sempre tem status ("Quero fazer",
"Em andamento", "Concluído") e tempo de estudo. Cadastrar o próprio livro como "Concluído" é
estranho, e o livro passaria a contar nas metas anuais, na Biblioteca e na constância.

Não se trata de acompanhar a escrita como tarefa: isso continua fora do Cotidia (o critério é
consumir conteúdo, não produzir; ver o Taskflow).

## Opções consideradas

1. **Papel "autor" no registro.** Aproveita coleções e exportações, mas o registro foi feito
   para estudo: Biblioteca, estatísticas, metas anuais, ofensiva e cronômetro teriam que
   ignorar esses registros um por um.
2. **Ligar a pessoa a um autor do catálogo (escolhida).** As publicações são os itens com
   autoria desse autor. Nenhum registro é criado.
3. **Importar pelo ORCID.** Traz tudo de uma vez, mas depende do ORCID em dia. Fica como
   complemento da opção 2.

## Decisão

1. **"Sou eu".** `Perfil.autor` liga a pessoa a um `Autor` (um para um: um autor só pode ser
   de uma pessoa). A página do autor mostra "É você? Sou eu" para quem ainda não está ligado a
   nenhum autor, se o autor está livre; para o dono, "Este é você" e "Não sou eu"; para os
   outros, "No Cotidia: Nome", com link para o perfil. Em Conta, um cartão "Minhas
   publicações" mostra a ligação e permite desfazê-la.
2. **"Eu escrevi" no "+ Novo".** Caixa nos formulários de Livro, Artigo e "Outro item…" (não
   aparece dentro de uma coleção, porque coleção guarda registros). Ela é enviada como
   `status=escrevi` depois do status, então ganha dele quando marcada. O item é cadastrado (ou
   reaproveitado, pelo DOI ou ISBN) sem registro, e a pessoa é ligada a ele como autora.
3. **Sem perguntar quando não há dúvida** (`publicacoes.assumir_sem_perguntar`): o seu autor já
   está na obra; a obra não tem autores (entra o nome da conta); ou você ainda não tem autor e
   só um dos autores tem o seu sobrenome e a sua inicial. Senão, a página **"Qual destes é
   você?"** lista os autores da obra, com a sugestão marcada.
4. **Outra grafia do seu nome** ("Costa, S." quando você é "Costa, Sérgio Souza"): escolhê-la
   troca, só nesta obra, a autoria pela do seu autor. Mudar os autores de uma obra é editar o
   catálogo, então isso e "Não estou na lista" só valem para quem pode editar o item (ADR
   0086) ou acabou de cadastrá-lo e é o único com ele. Escolher seu nome na lista, sem mudar a
   obra, qualquer um pode.
5. **Onde aparecem.** No perfil, uma seção "Publicações" logo abaixo da bio e dos interesses,
   do ano mais recente para o mais antigo, sem status nem progresso. Na página do autor, como
   qualquer item do catálogo. Na página do item, "Você é autor desta obra" ou o link "Sou autor
   desta obra". Ser autor não impede registrar a obra para reler.
6. **Visibilidade.** Obras de um autor ligado a uma pessoa são publicações: entram em
   `catalogo.itens_visiveis` para todos, mesmo que só existam em registros privados. É a pessoa
   que, ao dizer "Sou eu", torna públicas as próprias obras. Os registros privados continuam sem
   aparecer em contagem nenhuma.
7. **Posse.** Quem cadastrou a obra continua podendo editá-la sem tê-la na lista, desde que
   seja autor dela (`responsavel_pelo_item`).
8. **Mesclagem de autores no admin.** A ligação passa da grafia apagada para o destino, se ele
   estiver livre.

## Consequências

- Positivas: as próprias obras ficam no Cotidia sem fingir leitura; Biblioteca, metas e
  constância não mudam. Se um aluno cadastrar um artigo do professor, ele aparece sozinho nas
  publicações do professor.
- Negativas: qualquer pessoa pode dizer "Sou eu" de um autor livre. Numa turma o risco é baixo;
  "Não sou eu" e a mesclagem no admin resolvem um engano. Se virar problema, dá para exigir que
  o ORCID bata.
- As obras sem registro não entram em coleções nem no backup em JSON, que guardam registros. A
  ligação com o autor também não vai no backup.
- Próximo passo possível: "Importar do ORCID" na seção de publicações, com o `crossref.py` que
  já existe preenchendo os dados de cada DOI.

## Adendo de 24/12/2026: autoria à vista na tela do registro

**Problema.** Um artigo entrou pelo DOI com o nome da pessoa entre os autores, mas não foi
para as publicações: só "Eu escrevi" no "+ Novo" liga a autoria sozinho. O "Sou autor desta
obra" existia, mas só na página do item, que da tela do registro se abre por "Quem mais
estuda". Quem estava olhando o próprio artigo não achou onde marcar.

**Decisão.** Os dois, na tela do registro (não vale para Prática, que não tem autores):

1. **Linha em Detalhes.** "Sou um dos autores", com a ajuda "A obra entra nas suas
   publicações. O status e o tempo de estudo não mudam.", abre o "Qual destes é você?" e volta
   para o registro. Quando a obra já está nas publicações, a linha diz "Você é um dos autores"
   e liga ao perfil.
2. **Aviso "É você?".** Logo abaixo dos autores, quando um deles tem o seu nome (mesma regra
   de `_parece_comigo`: sobrenome e inicial), está livre e a obra ainda não está nas suas
   publicações. "Sou eu" confirma num toque, pelo mesmo caminho do item 4 desta ADR; se você já
   tem um autor, o aviso só aparece quando pode trocar a grafia nesta obra. "Não sou eu" esconde
   o aviso daquela obra até a próxima entrada na conta (fica na sessão, sem tabela nova).

O registro não muda: a obra pode estar nas publicações e continuar como leitura ou como obra
"Produzindo" (ADR 0114), que seguem separadas.
