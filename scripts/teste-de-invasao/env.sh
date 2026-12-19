# Configuração da turma para a cópia de teste. Uso: source scripts/teste-de-invasao/env.sh
# Nada aqui toca um servidor de verdade: banco e mídia ficam em $TI_DIR.
export TI_DIR="${TI_DIR:-/tmp/cotidia-teste-de-invasao}"
mkdir -p "$TI_DIR"
export AT_DEBUG=0
export AT_CHAVE_SECRETA="${AT_CHAVE_SECRETA:-$(python -c 'import secrets; print(secrets.token_urlsafe(48))')}"
export AT_HTTPS=0
export AT_BANCO="$TI_DIR/db.sqlite3"
export AT_MIDIA="$TI_DIR/midia"
export AT_HOSTS=127.0.0.1,localhost
export AT_CADASTRO=0
export AT_VITRINE=0
export AT_TERMO=1
export AT_TERMO_DISCIPLINA="Projeto e desenvolvimento de software"
export AT_TERMO_INICIO=2027-02-02
export AT_TERMO_FIM=2027-03-20
export AT_TERMO_CONTATO=lambdageo@ufma.br
export AT_SESSAO_HORAS=12
export AT_ADMIN_REDES=100.64.0.0/10
export AT_HSTS_SEGUNDOS=3600
export TI_URL="${TI_URL:-http://127.0.0.1:8765}"
