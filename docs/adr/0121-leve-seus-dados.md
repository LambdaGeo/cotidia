# 0121. Biblioteca inteira em BibTeX e RIS e a página "Leve seus dados"

- **Status:** Aceita
- **Data:** 2026-12-19
- **Relacionadas:** 0018 (JSON), 0021 (BibTeX da coleção), 0038 (sessões em CSV e .ics),
  0120 (termo de participação)

## Contexto

O termo da turma (ADR 0120) diz que as contas são apagadas no fim do semestre. Antes disso,
cada pessoa precisa saber como levar o que é seu para outros apps. O Cotidia já exportava
JSON (só ele importa de volta), Markdown das coleções, BibTeX por coleção, cartões para o Anki e sessões em
CSV e .ics. Faltavam a biblioteca inteira num formato de gerenciador de referências e um
lugar que explicasse qual arquivo serve para quê.

## Decisão

1. **BibTeX e RIS da biblioteca:** em Exportar, dois formatos novos que levam todos os itens
   da pessoa, estejam ou não em coleções, menos as práticas (não são obras que se citam). Os
   campos bibliográficos são os do BibTeX da coleção. Os tópicos vão como palavras-chave e o
   status como "cotidia:<status>"; o Zotero lê os dois como etiquetas. As notas não vão: são
   Markdown pessoal e saem no Markdown das coleções e no JSON. O RIS usa um campo por linha e
   termina cada registro em "ER  - ", como o Zotero e o EndNote esperam.
2. **Página "Leve seus dados"** (`/leve-seus-dados/`): biblioteca (BibTeX, RIS), anotações
   (Markdown das coleções e diário do Caderno), cartões (Anki), tempo de estudo (CSV e .ics)
   e o backup completo (JSON), cada um com o botão e onde abrir. Pede login, porque
   quem não entrou não tem dados para levar (escolha de 19/12/2026). Com o termo ligado, mostra a data em que as contas serão apagadas.
3. **Ligações:** Conta e backup e a tela Exportar levam à página. No termo, o trecho "Até
   quando" e o aviso da última semana levam a ela. O texto do termo mudou, então a versão
   subiu para 2. Sem o aceite do termo, a página e os downloads continuam abertos.

## Consequências

- Quem sai da turma leva a biblioteca para o Zotero em dois cliques.
- Itens fora de qualquer coleção não aparecem no .zip de Markdown; a página avisa e aponta o
  JSON e o diário.
- `tests/test_levar_dados.py` cobre os dois formatos, a exclusão das práticas, a biblioteca
  vazia, o download pela tela e a página com e sem o termo.
