# 0023. Sincronização pessoal por pasta (Google Drive) e espelho no Obsidian

- **Status:** Aceita
- **Data:** 2026-11-28
- **Relacionadas:** 0018, 0019, 0022

## Contexto

No modo desktop, a pessoa quer os mesmos dados em mais de um computador (casa e UFMA) e consultar as trilhas no celular, sem servidor. Os sincronizadores de pasta (Google Drive para computador, Dropbox, iCloud, OneDrive) já resolvem o transporte. Mas um banco SQLite sendo gravado dentro de uma pasta sincronizada pode ser enviado pela metade, e o mesmo banco aberto em duas máquinas gera cópias em conflito ou corrompe.

## Decisão

- **O banco de trabalho fica na pasta local do app; a pasta sincronizada recebe cópias consistentes.** Depois de mudanças (com atraso de alguns segundos) e ao fechar, o app grava uma cópia pela API de backup do SQLite num arquivo temporário e a troca de uma vez (`academic-tracker.db`). O sincronizador nunca vê um arquivo pela metade.
- **Geração em vez de horário.** `estado.json`, na pasta sincronizada, guarda um contador de geração, a máquina e a hora. Cada máquina lembra a geração de onde partiu. Ao abrir, se a pasta tem geração mais nova, o app traz a cópia para a máquina.
- **Conflito não apaga nada.** Se a pasta mudou e a máquina também tem alterações não enviadas (por exemplo, trabalhou offline depois de um travamento), a cópia da pasta vence e o banco local vai para `conflitos/` com a máquina e a data. O app avisa; os dados podem ser recuperados com a importação JSON (0018), que mescla sem duplicar.
- **Trava contra duas máquinas ao mesmo tempo.** `academic-tracker.trava` registra máquina, processo e uma batida renovada a cada minuto. Ao abrir, se outra máquina bateu nos últimos 10 minutos, o app avisa ("aberto no notebook desde 14h") e oferece sair ou abrir mesmo assim. O prazo é longo porque o sincronizador pode demorar a propagar a batida. Ao fechar, a trava é removida.
- **Backup diário** em JSON (0018) em `backups/` dentro da pasta sincronizada, guardando os 30 mais recentes.
- **Espelho no Obsidian (só leitura).** Se a pessoa escolher uma pasta do cofre, o app reescreve as coleções em Markdown (0019) em `Academic Tracker/` dentro dela, mais um `index.md`, poucos segundos depois de cada mudança. Cada arquivo começa com um comentário invisível marcando que foi gerado pelo app; edições feitas no Obsidian são sobrescritas. Só são apagados arquivos que têm essa marca, nunca notas da pessoa. Arquivos iguais não são regravados, para não gerar tráfego de sincronização.
- **Mudanças detectadas por sinais do Django** (salvar e apagar em qualquer modelo do app), que marcam "há o que enviar" e "há o que espelhar"; um laço em segundo plano faz o trabalho.
- **Configuração** numa página do próprio app (Configurações): pasta sincronizada e pasta do Obsidian, ambas opcionais. Escolher uma pasta sincronizada vazia (primeiro computador) começa a sincronizar na hora; uma pasta que já tem banco de outro computador vale ao reabrir o app, porque a cópia precisa ser trazida antes de o Django abrir o banco local. O espelho passa a valer na hora.

## Consequências

- Usar em várias máquinas, uma por vez, com segurança, sem servidor.
- Consulta no celular pelo Obsidian, só leitura.
- Não há edição simultânea em duas máquinas; para isso seria preciso identificar registros por UUID e resolver conflitos campo a campo, ou usar um servidor (opção web).
- Um travamento sem rede pode gerar um conflito; nada se perde, mas a recuperação é manual.

## Alternativas consideradas

- **Banco diretamente na pasta sincronizada:** simples, mas expõe arquivos pela metade ao sincronizador.
- **API do Google Drive:** exigiria credenciais OAuth e prenderia a um provedor; a pasta funciona com qualquer sincronizador.
- **Sincronizar com o Notion pela API:** a ida é viável como exportação futura; os dois sentidos exigiriam resolver conflitos e mapear campos, com pouco ganho.
- **Litestream ou replicação contínua:** pensada para servidores e armazenamento de objetos, não para pastas pessoais.
