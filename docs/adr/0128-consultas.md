# 0128. Consultas: a ligação de estudo entre itens

- **Status:** Aceita
- **Data:** 2026-12-23
- **Relacionadas:** 0007 (privado por padrão), 0042 (portabilidade), 0105 (notas privadas),
  0114 (Produzindo), 0119 (visitante sem nomes), 0126 (referências entre itens)

## Contexto

Estudar um item leva a outro. Quem produz um tutorial, um livro ou um artigo vai ler outra
coisa para escrever uma parte; quem lê um livro para e pesquisa a resposta em outro. Essa
relação não é citação (a obra pode nunca citar o que foi consultado) e não é pública: só mostra,
para a própria pessoa, como os documentos se ligam no estudo dela.

As referências (ADR 0126) não servem: são do catálogo, valem para todos e dizem "esta obra cita
aquela". A coleção (ADR 0010) junta itens, mas não diz qual levou a qual, e a primeira conversa
sobre isso mostrou que a pessoa não quer uma coleção para cada obra.

## Decisão

1. **Uma ligação pessoal.** A tabela `Consulta` liga dois registros da mesma pessoa: `de` (o
   item estudado) e `para` (o item consultado), com `usuario` e uma `nota` curta e opcional
   ("resposta sobre monads"). As duas pontas são registros dela, então não há regra de
   visibilidade a cruzar: toda leitura filtra pelo usuário.
2. **Link solto.** Para o que não merece entrar na Biblioteca (uma resposta num fórum, um
   post), a ligação guarda só `url` e `titulo`, sem `para`. Não cria item no catálogo nem
   registro. "Pôr na Biblioteca", no ⋯ da linha, cadastra o link como item ("Quero fazer", com a
   visibilidade padrão dos itens novos) e passa a ligação para ele. Só `http` e `https`.
3. **Na tela.** Na aba Anotações, um bloco **Consultas** no formato de Coleções e Referências:
   "Consultei" (o que partiu deste item) e "Consultado ao estudar" (os itens que levaram a
   este). Cada linha tem o título (link para o item, ou o endereço com ↗) e a nota; no ⋯, a
   nota, "Pôr na Biblioteca" (link solto) e "Desligar". "Ligar uma consulta", recolhido, busca
   pelo título **só na Biblioteca da pessoa** (um GET na própria página, sem JavaScript), com
   "Ligar" em cada resultado e "Guardar só o link" no fim. Nenhum botão primário novo, nada no
   topo do item, na lista da Biblioteca ou no Kanban.
4. **Na obra Produzindo**, o bloco vem antes de Referências, porque ali ele é o material da
   obra. Nos outros itens, depois.
5. **Privacidade.** Nunca aparece na página pública do item, no perfil, no Feed, em Amigos, em
   Quem mais estuda, nas referências, nem nas contagens. Remover um dos registros apaga a
   ligação. A varredura de autorização cobre as rotas novas (`consulta_id`).
6. **Portabilidade.** O backup JSON e "Leve seus dados" levam as consultas (lista
   `consultas`, com `de`, `para` ou o link, e a nota), como levam as coleções: são dados da
   pessoa. A importação recria sem duplicar. No backup só de coleções, vai a consulta que tem
   as duas pontas no arquivo. BibTeX, RIS e Markdown não mudam.

## Consequências

- Uma migração (0060) com uma tabela; nenhum dado existente muda.
- Até 200 consultas por item, para um formulário repetido não encher a página.
- A nota da ligação segue a regra da ADR 0105: só a pessoa vê.
- Testes em `tests/test_consultas.py`: os dois lados, busca só na própria Biblioteca, link
  solto e "Pôr na Biblioteca", endereços recusados, outra pessoa e visitante sem acesso, ordem
  na obra Produzindo, backup que leva e traz.

## Alternativas consideradas

- **A ligação nasce da sessão** ("Consultando para" ao parar o cronômetro): daria horas por
  obra, mas soma um toque ao parar e salvar (meta de 2) e não cobre o link lido de passagem.
  Fica para depois do uso, se fizer falta.
- **Coleção ligada à obra:** só serve para obra em produção, não para um livro que levou a
  outro.
- **Usar as referências com uma marca de "privada":** misturaria dado do catálogo com dado
  pessoal e complicaria as contagens e o "Citado por".

## Para depois, sem decisão

- Ligar uma Dúvida do Caderno ao item que a respondeu.
- Baixar o que foi consultado para uma obra em `.bib`.
