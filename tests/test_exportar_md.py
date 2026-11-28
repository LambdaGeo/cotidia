"""Coleções em Markdown (ADR 0019)."""

import io
import zipfile

from django.urls import reverse

from tracker import colecoes, exportar_md, servicos


def _trilha(usuario):
    c = colecoes.criar_colecao(usuario, "Web Semântica: do RDF ao SPARQL", "trilha",
                               descricao="Para a **disciplina**.", visibilidade="publico")
    s = colecoes.criar_secao(usuario, c.id, "Fundamentos")
    r1, _ = servicos.adicionar(usuario, "https://www.w3.org/TR/rdf11-primer/",
                               titulo="RDF 1.1 [Primer]", tipo="documentacao",
                               autores=["Schreiber, Guus"],
                               visibilidade="publico")
    servicos.atualizar_registro(usuario, r1.id, status="concluido",
                                notas="Ler a seção 3.\nRevisar.")
    r2, _ = servicos.adicionar(usuario, "", titulo="Leitura privada", visibilidade="privado")
    colecoes.adicionar_a_colecao(usuario, c.id, r1.id, "Comece por aqui", secao_id=s.id)
    colecoes.adicionar_a_colecao(usuario, c.id, r2.id)
    return c


def test_trilha_vira_checklist_com_notas(criar_usuario):
    ana = criar_usuario("ana")
    md = exportar_md.colecao_markdown(_trilha(ana), ana)
    assert md.startswith("# Web Semântica: do RDF ao SPARQL\n\nPara a **disciplina**.")
    assert "*Trilha · 1 de 2 concluídos (50%)*" in md
    assert "## Fundamentos" in md
    assert ("- [x] **[RDF 1.1 \\[Primer\\]](https://www.w3.org/TR/rdf11-primer/)** — "
            "Guus Schreiber") in md
    assert "  Comece por aqui" in md and "  Ler a seção 3.\n  Revisar." in md
    assert "- [ ] **Leitura privada**" in md


def test_visitante_ve_so_itens_publicos_sem_notas_pessoais(criar_usuario):
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    md = exportar_md.colecao_markdown(_trilha(ana), bia)
    assert "Leitura privada" not in md and "Ler a seção 3" not in md
    assert "Comece por aqui" in md  # a nota da coleção faz parte da coleção pública


def test_projeto_mostra_situacao_e_descartados_no_fim(criar_usuario):
    ana = criar_usuario("ana")
    c = colecoes.criar_colecao(ana, "Artigo DisSModel", "projeto")
    r1, _ = servicos.adicionar(ana, "", titulo="Usado")
    r2, _ = servicos.adicionar(ana, "", titulo="Descartado")
    e1 = colecoes.adicionar_a_colecao(ana, c.id, r1.id)
    e2 = colecoes.adicionar_a_colecao(ana, c.id, r2.id)
    colecoes.atualizar_entrada(ana, e1.id, situacao="em_uso")
    colecoes.atualizar_entrada(ana, e2.id, situacao="descartada")
    md = exportar_md.colecao_markdown(c, ana)
    assert "- **Usado** · Em uso" in md
    assert md.index("## Descartados") < md.index("**Descartado**")


def test_nomes_de_arquivo_seguros_e_unicos():
    usados = set()
    assert exportar_md.nome_de_arquivo("Web: RDF/SPARQL #1", usados) == "Web RDF SPARQL 1.md"
    assert exportar_md.nome_de_arquivo("Web RDF SPARQL 1", usados) == "Web RDF SPARQL 1 2.md"
    assert exportar_md.nome_de_arquivo("../..", set()) == "colecao.md"


def test_varias_colecoes_viram_zip_com_indice(client, logado):
    ana = logado("ana")
    a = _trilha(ana)
    b = colecoes.criar_colecao(ana, "Projeto X", "projeto")
    params = f"?escopo=colecoes&formato=md&colecao={a.id}&colecao={b.id}"
    r = client.get(reverse("exportar") + params)
    assert r["Content-Type"] == "application/zip"
    z = zipfile.ZipFile(io.BytesIO(r.content))
    assert sorted(z.namelist()) == ["Projeto X.md", "Web Semântica do RDF ao SPARQL.md", "index.md"]
    assert "[Projeto X](Projeto%20X.md)" in z.read("index.md").decode()


def test_uma_colecao_baixa_md_e_link_na_pagina(client, logado, criar_usuario):
    ana = logado("ana")
    c = _trilha(ana)
    r = client.get(reverse("exportar") + f"?escopo=colecoes&formato=md&colecao={c.id}")
    assert r["Content-Type"].startswith("text/markdown")
    assert "filename*=utf-8''Web%20Sem%C3%A2ntica%20do%20RDF%20ao%20SPARQL.md" in (
        r["Content-Disposition"])
    client.force_login(criar_usuario("bia"))
    r = client.get(reverse("markdown_colecao", args=[c.id]))
    assert r.status_code == 200 and "Leitura privada" not in r.content.decode()
