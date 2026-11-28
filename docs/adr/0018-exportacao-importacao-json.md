# 0018. Exportação e importação em JSON versionado, mesclando sem duplicar

- **Status:** Proposta
- **Data:** 2026-11-28
- **Relacionadas:** 0019

## Contexto

É preciso fazer backup, mudar de instalação (do Docker local para um servidor) e desfazer erros. Os três casos pedem exportar tudo o que é da pessoa e reimportar sem perder nada nem duplicar.

## Decisão

- **Formato oficial:** um arquivo JSON com `"formato": "academic-tracker"` e `"versao": 1`, contendo itens registrados (metadados do catálogo), registros, coleções (com seções, ordem, notas e situação), sessões, meta, perfil e quem a pessoa segue (por username). **Fora:** senha, tokens do MCP e dados de outras pessoas.
- **Identidade ao importar:** item pelo DOI, senão pela URL, senão pelo título entre os itens que a própria pessoa cadastrou; registro, um por item (atualiza); coleção pelo nome (junta entradas); sessão pela combinação data + item + minutos + nota. Importar o mesmo arquivo duas vezes não muda nada.
- **Fluxo:** botão em Conta para exportar; importação com **prévia** ("12 itens novos, 3 atualizados…") antes de confirmar, numa transação única (tudo ou nada).
- **Segurança:** o arquivo é tratado como não confiável: limite de tamanho, validação de cada campo (URL só http/https, tamanhos, estados válidos), nada é executado.

## Consequências

- Backup e migração entre instalações seguros e repetíveis.
- Versões futuras do sistema precisarão continuar lendo `versao: 1`.

## Alternativas consideradas

- **Dump do banco (`dumpdata`):** inclui dados de todos e depende da versão exata do esquema.
- **CSV:** perde a estrutura de coleções e seções; fica como exportação de conveniência.

**Em aberto:** oferecer também "substituir tudo" (destrutivo, exigiria confirmação digitando o username)? A visibilidade vem do arquivo ou tudo entra como privado?
