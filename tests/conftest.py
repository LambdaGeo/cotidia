import pytest
from django.contrib.auth import get_user_model

from tracker import crossref, isbn, oembed
from tracker.models import TipoItem

DOI_TOMLIN = "10.5555/tomlin.1990"
SENHA = "uma-senha-bem-longa-123"


def crossref_falso(doi: str) -> crossref.Metadados | None:
    """Substitui o Crossref nos testes: nada de rede."""
    if doi == DOI_TOMLIN:
        return crossref.Metadados(
            titulo="Geographic Information Systems and Cartographic Modeling",
            autores=[("C. Dana", "Tomlin")],
            ano=1990,
            tipo=TipoItem.LIVRO,
            url=f"https://doi.org/{DOI_TOMLIN}",
        )
    return None


def isbn_falso(codigo: str):
    if codigo == "9788575228050":
        return isbn.Livro("Pense em Python", [("Allen B.", "Downey")], "Novatec", 2016, 312,
                          "https://openlibrary.org/books/OL1M")
    return None


def youtube_falso(url: str):
    if "youtu" in url:
        return oembed.Video("Aula de RDF", "Canal LambdaGeo")
    if oembed.eh_podcast_spotify(url):
        return oembed.Video("Inglês do Zero", "", "podcast")
    return None


@pytest.fixture(autouse=True)
def sem_rede(monkeypatch):
    from tracker import capas

    monkeypatch.setattr(crossref, "buscar_metadados", crossref_falso)
    monkeypatch.setattr(oembed, "buscar_video", youtube_falso)
    monkeypatch.setattr(isbn, "buscar_isbn", isbn_falso)
    monkeypatch.setattr(capas, "baixar_openlibrary", lambda isbn: None)


@pytest.fixture(autouse=True)
def midia_temporaria(settings, tmp_path):
    """Capas enviadas nos testes vão para uma pasta temporária."""
    settings.MEDIA_ROOT = tmp_path / "midia"


@pytest.fixture
def criar_usuario(db):
    def criar(username: str):
        return get_user_model().objects.create_user(
            username=username, password=SENHA, first_name=username.title()
        )

    return criar


@pytest.fixture
def logado(client, criar_usuario):
    """Cria um usuário, faz login no client de teste e devolve o usuário."""

    def entrar(username: str):
        u = criar_usuario(username)
        client.force_login(u)
        return u

    return entrar


@pytest.fixture(autouse=True)
def cache_limpo():
    """O limite de tentativas de login usa o cache; cada teste começa zerado."""
    from django.core.cache import cache

    cache.clear()
    yield
    cache.clear()
