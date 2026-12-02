# 0040: Sem o status "Abandonado"

- Status: aceito
- Data: 2026-12-02

## Contexto

O status "Abandonado" misturava duas situações que o app já cobre melhor:

- **Nunca comecei e desisti:** não há histórico, então o caminho é **remover da lista**.
- **Comecei e larguei:** o que importa é o que foi feito (sessões, notas, cartões). Desde o ADR 0029, **arquivar** tira o item da frente sem mudar o status nem apagar nada.

Arquivar é ortogonal ao status. Um livro Concluído e arquivado continua dizendo "li" e conta nas metas do ano.

## Decisão

- Os status passam a ser quatro: **Quero estudar · Estudando · Pausado · Concluído**. O Kanban fica com quatro colunas.
- A migração 0026 converte cada registro Abandonado em **Pausado + Arquivado**.
- `atualizar_registro(status="abandonado")` (MCP ou clientes antigos) e a importação de arquivos antigos fazem a mesma conversão.

## Consequências

- O fluxo e o Kanban ficam menores.
- "Larguei" deixa de ser um rótulo à parte: o item fica pausado e arquivado, e pode voltar quando for desarquivado.
