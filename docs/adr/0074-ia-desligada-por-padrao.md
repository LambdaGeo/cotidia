# 0074 — Servidor MCP e "Conectar IA" desligados por padrão

- Status: Aceita
- Data: 2026-12-06

## Contexto

A ideia original de "IA" no Cotidia era registrar o uso de IA como forma de estudar (conversar
com o Gemini em inglês, tirar dúvidas) — e isso já é coberto por itens do tipo Prática. O
servidor MCP, que deixa um assistente operar o app, veio depois como recurso técnico.

No uso real (pessoal, no celular, servidor na VPN da UFMA), ele não é usado: exige um cliente
MCP no computador (Claude Code, LM Studio), e os apps de chat no celular não alcançam o
servidor nem aceitam token sem OAuth. Ainda assim, "Conectar IA" aparecia no menu e na Conta.

## Decisão

- Novo recurso `ia`, ligado por `AT_IA=1` e **desligado por padrão**.
- Desligado: o menu da conta e a Conta não mostram "Conectar IA"; `/tokens/` responde 404; o
  `/mcp/` nem é montado no ASGI (tokens antigos deixam de servir para alguma coisa).
- O código do MCP fica, testado (os testes ligam o recurso), para voltar quando houver
  servidor público e OAuth.

Ideias discutidas e adiadas: ferramenta para a IA ler as anotações e sugerir cartões;
"Compartilhar → Cotidia" para pôr nas anotações da sessão o resumo de uma conversa com IA;
um pedido pronto para a IA resumir a conversa no formato das marcas.

## Consequências

- Menos uma opção que não se usa na interface; menos superfície exposta no servidor.
- Quem quiser o MCP liga com uma linha no `.env`.
