# 0113. Revisão das telas para o beta: conta, telas vazias e acabamento

- **Status:** Aceita
- **Data:** 2026-12-12
- **Relacionadas:** 0042 (nome Cotidia; esta ADR faz o que ela deixou para depois na pasta do espelho), 0041 e 0081 (Início), 0080 (senha com um campo), 0086 (apagar usuário),
  0111 (indicações), 0020 (editor de notas)

## Contexto

O app vai ser aberto a outras pessoas, que chegam sem conhecer a turma nem a área de quem o criou.
Uma revisão das telas contra `docs/ux/criterios-e-principios.md` achou nove pontos. Os que mais
pesam para o beta: não havia como trocar a senha nem apagar a conta pelo app, as boas-vindas
sugeriam assuntos de geoinformática, e as telas de quem acabou de chegar mostravam gráficos e
calendários zerados.

## Decisão

1. **Conta.** Em Minha conta, uma seção Acesso com "Trocar senha" (senha atual e nova, com as
   regras do Django; continua dentro neste aparelho, os outros saem) e "Apagar minha conta…".
   Apagar mostra o que vai embora, oferece exportar antes e pede o usuário e a senha. Quem
   administra o servidor não apaga a própria conta pelo app. Só com o recurso `login`.
2. **Boas-vindas.** Sugestões de assuntos gerais (inglês, programação, concursos, Enem…), o
   título "Boas-vindas", exemplos que incluem apps como o Duolingo e uma caixa "É uma prática,
   sem fim nem páginas", que cria o item como prática.
3. **Telas vazias.** Biblioteca, Progresso e perfil trocam o painel zerado por uma frase que diz
   o que fazer primeiro. No perfil, os números de itens continuam quando existem.
4. **Item.** Avaliação de 1 a 5 estrelas, sem a opção "0" ao lado de "sem nota" (uma nota 0
   antiga continua aparecendo e valendo). Os rótulos perdem os dois-pontos, como já era na tela
   de entrar: todo formulário herda `SemDoisPontos` (`tracker/rotulos.py`).
5. **Editor de notas.** A dica de formatação vira "Como formatar", recolhida, sem a palavra
   Markdown.
6. **Início.** "Indicado para você" desce para depois do Caderno, e os botões da indicação
   ficam secundários: o botão primário do Início é o do estudo. Em Amigos, nada muda.
7. **Cartões.** O texto da tela vazia diz que cada cartão volta em Revisar no dia certo, em vez
   de mandar exportar para o Anki.
8. **Endereço de novo item.** Abrir `/meus/adicionar/` direto leva ao quadro de novo item da
   Biblioteca, em vez do erro 405.
9. **Nome no computador.** O espelho no Obsidian passa a ser a pasta `Cotidia/`, com a marca
   "Gerado pelo Cotidia". Na próxima vez que espelha, o app tira da pasta antiga
   (`Academic Tracker/`) só os arquivos que ele gerou; notas da pessoa ficam, e a pasta some se
   ficar vazia. O nome do banco, da trava e do executável não mudam.

## Consequências

- Quem entra no beta resolve senha e conta sozinho, sem pedir ao administrador.
- Um formulário novo precisa herdar `SemDoisPontos` para seguir o padrão.
- Quem usava o espelho tem os links do Obsidian apontando para a pasta nova a partir da próxima
  sincronização.

## Alternativas consideradas

- **Pedir confirmação por e-mail para apagar a conta:** o app não manda e-mail (a senha se
  recupera pelo link da turma, ADR 0080); usuário e senha bastam.
- **Migração para trocar notas 0 por "sem nota":** mudaria a média de quem deu 0 de propósito.
- **Renomear também o banco e o executável:** quebraria instalações e backups existentes sem
  ganho para quem usa.
