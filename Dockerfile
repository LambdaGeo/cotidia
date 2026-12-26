# Cotidia: Django numa única imagem. O banco SQLite fica em /data (volume); com
# compose.postgres.yaml, o banco é um PostgreSQL ao lado e /data guarda mídia e backups.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    AT_BANCO=/data/academic_tracker.db \
    AT_DEBUG=0

WORKDIR /app

# Dependências primeiro: mudar só o código não reinstala tudo.
# O secret "ca" é opcional: serve para redes com proxy que intercepta HTTPS
# (docker build --secret id=ca,src=certificado.crt). Sem ele, nada muda.
# pg_dump para o backup diário quando o banco é PostgreSQL (ADR 0095). A versão do
# cliente precisa ser igual ou maior que a do servidor em compose.postgres.yaml.
RUN apt-get update \
    && apt-get install -y --no-install-recommends postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# As versões vêm de requirements.txt, fixadas e com hash (gerado do pyproject.toml; ver
# README). O projeto entra depois, sem puxar dependência nenhuma além das fixadas.
COPY requirements.txt pyproject.toml README.md ./
# A versão do pacote vem de tracker/__init__.py (pyproject.toml); só esse arquivo entra aqui.
COPY tracker/__init__.py /tmp/tracker_init.py
RUN --mount=type=secret,id=ca \
    if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi \
    && pip install --require-hashes -r requirements.txt \
    && mkdir config tracker desktop \
    && touch config/__init__.py desktop/__init__.py \
    && cp /tmp/tracker_init.py tracker/__init__.py \
    && pip install --no-deps . && rm -rf config tracker desktop build *.egg-info /tmp/tracker_init.py

COPY manage.py ./
COPY config config
COPY tracker tracker
COPY docker/entrada.sh /entrada.sh

# Arquivos estáticos (admin etc.) gerados na imagem; o WhiteNoise os serve.
RUN AT_DEBUG=1 AT_ESTATICOS_COM_HASH=1 python manage.py collectstatic --noinput -v0

# Sem root dentro do container.
RUN useradd --create-home --uid 1000 app && mkdir /data && chown app:app /data \
    && chmod +x /entrada.sh
USER app

VOLUME /data
EXPOSE 8000

# O cabeçalho diz que a conexão é HTTPS, como faria o proxy: assim a checagem passa também
# com AT_REDIRECIONAR_HTTPS=1, que mandaria o http para https.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request as u; u.urlopen(u.Request('http://127.0.0.1:8000/entrar/', headers={'X-Forwarded-Proto': 'https'}), timeout=4)"

ENTRYPOINT ["/entrada.sh"]
CMD ["uvicorn", "config.asgi:application", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
