"""Páginas públicas, só de leitura, para quem não usa a API nem IA."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

from . import servicos

router = APIRouter(include_in_schema=False)
# Jinja2Templates liga o autoescape para .html: notas viram texto, nunca HTML.
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")

ROTULOS_STATUS = {
    "quero_estudar": "Quero estudar",
    "estudando": "Estudando",
    "concluido": "Concluído",
}


@router.get("/u/{username}", response_class=HTMLResponse)
def pagina_perfil(username: str, request: Request):
    with Session(request.app.state.engine) as s:
        try:
            p = servicos.perfil_publico(s, username)
        except servicos.NaoEncontrado:
            return HTMLResponse("<h1>Perfil não encontrado</h1>", status_code=404)
        grupos = {
            rotulo: [r for r in p.registros if r.registro.status == chave]
            for chave, rotulo in ROTULOS_STATUS.items()
        }
        return templates.TemplateResponse(
            request, "perfil.html", {"perfil": p, "grupos": grupos}
        )
