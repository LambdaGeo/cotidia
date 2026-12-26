# Como lançar uma versão

Passo a passo para lançar uma versão do Cotidia com os executáveis do app desktop e, com o
repositório público, o DOI no Zenodo. O exemplo é a 0.7.0, preparada em dezembro de 2026 para
sair em janeiro de 2027.

## Onde fica a versão

A versão fica em `tracker/__init__.py` (`__version__`). O `pyproject.toml` lê dali, o
User-Agent do Crossref também, e o app de macOS, quando gerado à mão, leva a mesma versão no
`Info.plist`.
`CITATION.cff` e `.zenodo.json` repetem o número, e o workflow Desktop confere os três contra a
tag antes de empacotar: se algum não bater, ele para sem gastar minutos.

## Mudar o repositório para lambdageo/cotidia (uma vez, antes da 0.7.0)

O código já aponta para `github.com/lambdageo/cotidia`. No GitHub, quem tem acesso de dono às
duas organizações faz:

1. Em `lambdageo-edu/academic-tracker`, *Settings → General → Danger Zone → Transfer
   ownership*, para a organização `lambdageo`. Issues, histórico, tags e releases vão junto.
2. Já em `lambdageo/academic-tracker`, *Settings → General → Repository name*: `cotidia`.
   O GitHub redireciona os endereços antigos, mas é melhor não contar com isso.
3. Em cada cópia do repositório (o seu computador e o servidor), aponte para o endereço novo:

   ```sh
   git remote set-url origin https://github.com/lambdageo/cotidia.git
   git remote -v    # confira
   git pull
   ```

4. **No servidor, não renomeie a pasta do app.** O Docker Compose dá aos volumes (banco e
   mídia) o nome da pasta: `academic-tracker_dados`. Numa pasta com outro nome, ele cria volumes
   vazios, e o app sobe sem os dados. Se precisar mudar a pasta, ponha
   `COMPOSE_PROJECT_NAME=academic-tracker` no `.env` antes de subir.
5. Os minutos do Actions passam a ser os da organização `lambdageo`.

Banco, backups, pasta de dados do desktop e formato de exportação continuam com os nomes
antigos (`academic_tracker.db`, `academic-tracker-AAAA-MM-DD.json`, `"formato":
"academic-tracker"`), para que as instalações e exportações atuais sigam funcionando (adendo da
ADR 0042).

## Antes da tag

1. **Minutos do CI.** O GitHub Actions da organização precisa ter minutos. Num repositório
   privado, cada minuto de Windows conta como 2; num repositório público, não se paga nada. O
   macOS saiu do workflow em 25/12/2026, porque cada minuto dele conta como 10.
2. **Abertura.** O Zenodo só arquiva repositórios públicos: para ter o DOI nesta versão, faça
   a mudança acima e abra o repositório antes da tag.
3. **Zenodo.** Entre em zenodo.org com a conta do GitHub, vá em *GitHub* e ligue o
   repositório. O Zenodo arquiva a partir da próxima release; o que já existe não entra.
4. **CI verde na main.** Confira que o workflow CI passou no último commit.
5. **Ensaio opcional.** Em *Actions → Desktop → Run workflow*, rode na main. Ele gera e
   verifica os dois executáveis e os guarda por 3 dias como artefatos, sem criar release.
6. **Data.** No `CHANGELOG.md`, troque "ainda não lançada" pela data (`## [0.7.0] - 2027-01-DD`).
   No `CITATION.cff`, ponha `date-released: "2027-01-DD"` logo abaixo de `version`. Faça o
   commit na main.

## A tag

```sh
git checkout main && git pull
git tag -a v0.7.0 -m "Cotidia 0.7.0"
git push origin v0.7.0
```

A tag dispara o workflow Desktop, que:

1. confere que a tag bate com `tracker/__init__.py`, `CITATION.cff` e `.zenodo.json`;
2. empacota e verifica o app em Windows e Linux (abre, entra com o segredo e responde);
3. cria a release `v0.7.0` com a seção 0.7.0 do `CHANGELOG.md` como notas e anexa
   `cotidia-windows.exe` e `cotidia-linux`.

Se a conferência da versão falhar, apague a tag (`git push origin :v0.7.0` e
`git tag -d v0.7.0`), corrija os números, faça o commit e crie a tag de novo.

## Depois da tag

1. Na página da release, confira os dois arquivos e as notas.
2. Baixe o de Windows e abra uma vez (o SmartScreen avisa que o app não é assinado:
   *Mais informações → Executar assim mesmo*).
3. No Zenodo, confira o registro novo e o DOI. O DOI "de conceito" aponta sempre para a última
   versão: é ele que vai no README e no `CITATION.cff` (campo `doi`).
4. Atualize o servidor: `git pull` e `docker compose up -d --build` (as migrações rodam ao
   subir).

## Para a versão seguinte

Suba `__version__` em `tracker/__init__.py` e o número em `CITATION.cff` e `.zenodo.json`
(tire o `date-released` até a data nova), e abra no `CHANGELOG.md` uma seção nova acima da
anterior, com "ainda não lançada".
