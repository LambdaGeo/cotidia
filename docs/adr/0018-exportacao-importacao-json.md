# 0018. Exportação e importação em JSON versionado, mesclando sem duplicar

- **Status:** Aceita
- **Data:** 2026-11-28
- **Relacionadas:** 0019

## Contexto

É preciso fazer backup, mudar de instalação (do Docker local para um servidor) e desfazer erros. Os três casos pedem exportar tudo o que é da pessoa e reimportar sem perder nada nem duplicar.

## Decisão

- **Formato oficial:** um arquivo JSON com `"formato": "academic-tracker"` e `"versao": 1`, contendo itens registrados (metadados do catálogo), registros, coleções (com seções, ordem, notas e situação), sessões, meta, perfil e quem a pessoa segue (por username). **Fora:** senha, tokens do MCP e dados de outras pessoas.
- **Só mesclar, nunca substituir:** a importação acrescenta o que falta e não altera nem apaga nada do que a pessoa já tem.
- **Identidade ao importar:** item pelo DOI, senão pela URL, senão pelo título entre os itens que a própria pessoa cadastrou (para não grudar num homônimo de outra pessoa); registro, um por item (se já existe, fica como está); coleção pelo nome (recebe só as entradas e seções que faltam); sessão pela combinação data + item + minutos + nota; perfil só preenche campos vazios; meta só se não houver. Importar o mesmo arquivo duas vezes não muda nada.
- **Visibilidade:** por padrão, tudo o que entra é privado. Uma caixa "manter a visibilidade do arquivo", desmarcada, restaura o que era público.
- **Feed:** registros importados mantêm as datas originais, então não aparecem como novidade no feed de quem segue a pessoa.
- **Fluxo:** botão em Conta para exportar; importação com **prévia** ("12 itens novos, 3 atualizados…") antes de confirmar, numa transação única (tudo ou nada).
- **Segurança:** o arquivo é tratado como não confiável: limite de tamanho, validação de cada campo (URL só http/https, tamanhos, estados válidos), nada é executado.

## Consequências

- Backup e migração entre instalações seguros e repetíveis.
- Versões futuras do sistema precisarão continuar lendo `versao: 1`.
- Não há como restaurar um estado anterior exato (apagar o que foi criado depois do backup); quem quiser isso remove os itens à mão antes de importar.
- Itens só com título, importados em outra conta, viram itens novos no catálogo mesmo que exista um homônimo; a mesclagem do admin resolve duplicatas.
- O arquivo pendente fica na sessão entre a prévia e a confirmação (até 5 MB).

## Alternativas consideradas

- **Dump do banco (`dumpdata`):** inclui dados de todos e depende da versão exata do esquema.
- **CSV:** perde a estrutura de coleções e seções; fica como exportação de conveniência.

- **Substituir tudo:** restauraria um backup fiel, mas um arquivo velho apagaria meses de anotações sem volta. Fica para quando fizer falta, com confirmação digitada e backup automático antes.
- **Visibilidade sempre do arquivo:** publicaria de uma vez itens de um arquivo editado à mão ou de outra instalação.
