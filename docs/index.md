# Cotidia

*Estudo de todo dia.* Um diário e um hábito de estudo pessoal, com parte social opcional.

Você guarda o que está estudando (livros, artigos, cursos e práticas como Duolingo ou
conversação), estuda com o cronômetro, anota enquanto lê e revisa o que aprendeu em cartões. O
Início mostra o que fazer hoje. Tudo funciona com a biblioteca toda privada.

O Cotidia roda de três jeitos:

- **Servidor web** (Django, com SQLite ou PostgreSQL), para você ou para uma turma;
- **App instalável no celular**, a partir do servidor;
- **App desktop** para Windows e Linux, sem servidor nem conta.

A [versão Android offline em Flutter](https://github.com/profsergiocosta/cotidia-flutter) é mantida em um repositório separado.

## Por onde começar

- [Instalação](instalacao.md): Docker, app desktop, celular e servidor.
- [Guia de uso](guia-de-uso.md): as telas principais, para quem abre o app pela primeira vez.
- [Configuração](configuracao.md): todas as variáveis `AT_` do `.env`.
- [Arquitetura](arquitetura.md) e [decisões de arquitetura (ADRs)](adr/README.md): como o
  sistema é feito e por quê.
- [Como contribuir](contribuir.md).

## Licença

Software livre sob a [GNU AGPL-3.0 ou posterior](https://github.com/profsergiocosta/cotidia/blob/main/LICENSE).
Projeto pessoal de [Sérgio Costa](https://github.com/profsergiocosta). Para citar, veja o
[`CITATION.cff`](https://github.com/profsergiocosta/cotidia/blob/main/CITATION.cff).
