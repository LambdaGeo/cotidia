import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import create_engine

from academic_tracker.config import Config
from academic_tracker.crossref import Metadados
from academic_tracker.main import criar_app
from academic_tracker.models import TipoItem

DOI_TOMLIN = "10.5555/tomlin.1990"


def crossref_falso(doi: str) -> Metadados | None:
    """Substitui o Crossref nos testes: nada de rede."""
    if doi == DOI_TOMLIN:
        return Metadados(
            titulo="Geographic Information Systems and Cartographic Modeling",
            autores="C. Dana Tomlin",
            ano=1990,
            tipo=TipoItem.LIVRO,
            url="https://doi.org/10.5555/tomlin.1990",
        )
    return None


@pytest.fixture
def app():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    config = Config(
        database_url="sqlite://",
        chave_secreta="segredo-de-teste-com-pelo-menos-32-bytes",
        minutos_token=5,
        hosts_permitidos=("testserver",),
    )
    return criar_app(config=config, engine=engine, buscar_metadados=crossref_falso)


@pytest.fixture
def client(app):
    with TestClient(app) as c:  # "with" roda o ciclo de vida (necessário para o MCP)
        yield c


@pytest.fixture
def novo_usuario(client):
    """Cria um usuário e devolve os cabeçalhos de autenticação dele."""

    def criar(username: str) -> dict[str, str]:
        r = client.post(
            "/api/auth/cadastro",
            json={"username": username, "nome": username.title(), "senha": "senha-forte-123"},
        )
        assert r.status_code == 201, r.text
        r = client.post(
            "/api/auth/login", json={"username": username, "senha": "senha-forte-123"}
        )
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    return criar
