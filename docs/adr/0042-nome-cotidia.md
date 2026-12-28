# 0042: O app passa a se chamar Cotidia

- Status: aceito
- Data: 2026-12-03

## Contexto

"Academic Tracker" deixou de descrever o app. Ele não é só acadêmico: o uso principal é inglês, com Duolingo, Busuu e conversação com IA. E não é só um "tracker": é biblioteca, hábito diário, revisão espaçada e diário de leitura. Além disso:

- o nome era o mesmo do TCC que originou a ideia, o que causa confusão quando o app for mostrado;
- na Play Store, "academic tracker" puxa organizadores de tarefas de curso formal (prazos, disciplinas), que é outro nicho, e há um app com esse nome no subtítulo;
- é genérico demais para se destacar entre os muitos "study trackers".

## Alternativas avaliadas

Os nomes foram checados na Play Store, na web e, no caso de Tesselo, no INPI.

| Nome | Por que não |
|---|---|
| Habitus, Folio, Tessera | muitos apps com o mesmo nome |
| Studiary | já é um cronômetro de estudo por matéria |
| Aude (*sapere aude*) | existe a Aude Educação, no Brasil, na mesma área |
| Tesselo | pedido de marca no INPI (nº 945719361, classe 42, out/2026), com logo de quadrados |
| Mosaiq | três apps com esse nome |
| Scholio | vizinho do Scholia, caderno de leitura com destaques e notas |
| Cresco, Crescendo, Gradus, Arbora | ocupados (um deles é app de hábitos) |
| Rizoma | sobreviveu, com ressalva de uma empresa brasileira de agrofloresta |

## Decisão

O nome passa a ser **Cotidia**, do latim *quotidie*, "todo dia". A frase de apoio é **"estudo de todo dia"** (em inglês, *study, every day*).

- **Por que este:** combina com o que o app virou (o Início é "o que fazer hoje", com hábitos e cartões do dia) e com o ícone, a grade de quadrados que parece um calendário de dias. É reconhecível em várias línguas (cotidiano, quotidiano, *quotidian*), e na triagem não apareceu app de estudo com o nome.
- **Na marca do topo**, a palavra fica em duas cores, "Coti" e "dia", seguindo o padrão do logo, de modo que "dia" fica destacado.

## O que muda e o que não muda

- **Muda tudo o que a pessoa vê:**
  - os títulos das páginas, a marca, o manifesto do PWA (nome e atalho) e o nome do servidor MCP;
  - o rodapé do Markdown exportado, o calendário `.ics` (PRODID e nome do calendário) e o "Client" do CSV;
  - os nomes dos arquivos baixados (`cotidia-<usuario>-<data>.json`, `sessoes-cotidia-<data>.csv`);
  - o User-Agent das consultas ao Crossref e ao ISBN;
  - as janelas do modo desktop.
- **Não muda, de propósito:**
  - o repositório, o pacote `tracker`, a imagem Docker e o projeto Python;
  - o identificador do formato de exportação (`"formato": "academic-tracker"`), para que exportações antigas continuem importáveis;
  - os nomes de arquivos internos (banco, backups, trava, pasta de dados do desktop);
  - a pasta `Academic Tracker/` espelhada no Obsidian e o nome do executável desktop. Trocar a pasta deixaria a antiga órfã no cofre; fica para quando o desktop for redistribuído.

## Consequências

- Quem já tem o app instalado no celular continua vendo o nome antigo sob o ícone até o Android atualizar o manifesto, ou até reinstalar.
- Antes de lançar publicamente, falta conferir a marca no INPI (busca por radical `cotid`, classes 9, 41 e 42) e o domínio.

## Adendo: cache do manifesto (2026-12-03)

Depois da troca, o "Instalar app" ainda mostrava "Academic Tracker", porque o manifesto era servido com `max-age=3600`. Agora ele vai com `no-cache`: o navegador pode guardar a cópia, mas confere com o servidor antes de usar. O cache do service worker passou para `cotidia-v1`, e a troca de versão apaga o antigo, que guardava a página "sem conexão" com o nome velho.

## Adendo: repositório lambdageo/cotidia e executável cotidia (2026-12-26)

Com a abertura do código (AGPL-3.0) e a primeira release com executáveis para baixar, o repositório passa para `github.com/lambdageo/cotidia`, e mudam também o projeto Python (`cotidia` no `pyproject.toml`), a imagem Docker (`cotidia`), a receita do PyInstaller (`desktop/cotidia.spec`), os executáveis (`cotidia-windows.exe`, `cotidia-linux`, `Cotidia.app`) e o log do desktop (`cotidia.log`). Continuam como estavam, para não perder instalações nem exportações: o banco, os backups, a trava e a pasta de dados do desktop, o identificador do formato de exportação, o UID das sessões no `.ics` (trocar duplicaria os eventos nos calendários), a pasta espelhada antiga do Obsidian e o identificador do app de macOS. O nome da pasta do app no servidor também fica, porque o Docker Compose dá aos volumes o nome dela.

## Adendo: transferência ao perfil pessoal (2026-12-28)

O Cotidia passa a ser mantido como projeto pessoal de Sérgio Costa em [profsergiocosta/cotidia](https://github.com/profsergiocosta/cotidia). A versão Android offline fica em [profsergiocosta/cotidia-flutter](https://github.com/profsergiocosta/cotidia-flutter). A documentação passa a usar o novo endereço. A mudança de proprietário não altera a licença, o DOI já publicado, as identificações técnicas nem os formatos de dados.
