import pytest
from conftest import DOI_TOMLIN
from django.urls import reverse

from tracker import colecoes, servicos
from tracker.models import Entrada, Registro, Status, Visibilidade


@pytest.fixture
def ana_com_itens(criar_usuario):
    ana = criar_usuario("ana")
    r1, _ = servicos.adicionar(ana, DOI_TOMLIN, status=Status.CONCLUIDO,
                               visibilidade=Visibilidade.PUBLICO)
    r2, _ = servicos.adicionar(ana, "https://w3.org/owl", titulo="OWL Primer")
    r3, _ = servicos.adicionar(ana, "https://x.org/c", titulo="Curso C",
                               visibilidade=Visibilidade.PUBLICO)
    return ana, [r1, r2, r3]


def test_item_em_varias_colecoes(ana_com_itens):
    ana, (r1, *_) = ana_com_itens
    a = colecoes.criar_colecao(ana, "Web Semântica")
    b = colecoes.criar_colecao(ana, "Artigo DisSModel")
    colecoes.adicionar_a_colecao(ana, a.id, r1.id, "base")
    colecoes.adicionar_a_colecao(ana, b.id, r1.id, "trabalhos relacionados")
    assert set(r1.colecoes.values_list("nome", flat=True)) == {"Web Semântica",
                                                               "Artigo DisSModel"}
    notas = sorted(Entrada.objects.filter(registro=r1).values_list("nota", flat=True))
    assert notas == ["base", "trabalhos relacionados"]


def test_adicionar_duas_vezes_nao_duplica(ana_com_itens):
    ana, (r1, *_) = ana_com_itens
    c = colecoes.criar_colecao(ana, "T")
    colecoes.adicionar_a_colecao(ana, c.id, r1.id)
    colecoes.adicionar_a_colecao(ana, c.id, r1.id)
    assert c.entradas.count() == 1


def test_ordem_e_progresso(ana_com_itens):
    ana, (r1, r2, r3) = ana_com_itens
    c = colecoes.criar_colecao(ana, "T")
    es = [colecoes.adicionar_a_colecao(ana, c.id, r.id) for r in (r1, r2, r3)]
    colecoes.mover_entrada(ana, es[2].id, -1)
    assert [e.registro_id for e in c.entradas.all()] == [r1.id, r3.id, r2.id]
    colecoes.mover_entrada(ana, es[0].id, -1)  # já é o primeiro: nada muda
    assert [e.registro_id for e in c.entradas.all()] == [r1.id, r3.id, r2.id]
    p = colecoes.progresso(c.entradas.all())
    assert (p.concluidos, p.total, p.percentual) == (1, 3, 33)


def test_nao_adiciona_registro_de_outra_pessoa(ana_com_itens, criar_usuario):
    ana, (r1, *_) = ana_com_itens
    bia = criar_usuario("bia")
    c_bia = colecoes.criar_colecao(bia, "Minha")
    with pytest.raises(servicos.NaoEncontrado):
        colecoes.adicionar_a_colecao(bia, c_bia.id, r1.id)
    c_ana = colecoes.criar_colecao(ana, "Da Ana")
    with pytest.raises(servicos.NaoEncontrado):
        colecoes.adicionar_a_colecao(bia, c_ana.id, r1.id)


def test_colecao_privada_e_404_para_outros(client, ana_com_itens, criar_usuario):
    ana, _ = ana_com_itens
    c = colecoes.criar_colecao(ana, "Privada")
    client.force_login(criar_usuario("bia"))
    assert client.get(reverse("colecao", args=[c.id])).status_code == 404
    assert client.get(reverse("bibtex", args=[c.id])).status_code == 404
    assert client.post(reverse("editar_colecao", args=[c.id]), {"nome": "x"}).status_code == 404
    assert client.post(reverse("excluir_colecao", args=[c.id])).status_code == 404


def test_colecao_publica_esconde_registros_privados(client, ana_com_itens):
    ana, (r1, r2, r3) = ana_com_itens
    c = colecoes.criar_colecao(ana, "Pública", visibilidade="publico")
    for r in (r1, r2, r3):
        colecoes.adicionar_a_colecao(ana, c.id, r.id, nota=f"nota {r.item.titulo}")
    html = client.get(reverse("colecao", args=[c.id])).content.decode()  # visitante anônimo
    assert "Geographic Information Systems" in html and "Curso C" in html
    assert "OWL Primer" not in html
    assert "OWL Primer" not in colecoes.bibtex(c, None)


def test_outra_pessoa_nao_mexe_nas_entradas(client, ana_com_itens, criar_usuario):
    ana, (r1, *_) = ana_com_itens
    c = colecoes.criar_colecao(ana, "Pública", visibilidade="publico")
    e = colecoes.adicionar_a_colecao(ana, c.id, r1.id, "original")
    client.force_login(criar_usuario("bia"))
    for nome in ["editar_entrada", "mover_entrada", "remover_entrada"]:
        assert client.post(reverse(nome, args=[e.id]), {f"e{e.id}-nota": "x"}).status_code == 404
    e.refresh_from_db()
    assert e.nota == "original"


def test_bibtex_do_projeto(ana_com_itens):
    ana, (r1, r2, r3) = ana_com_itens
    c = colecoes.criar_colecao(ana, "Artigo")
    for r in (r1, r2, r3):
        colecoes.adicionar_a_colecao(ana, c.id, r.id)
    Registro.objects.filter(id=r3.id).update(arquivado=True)  # arquivado não entra
    bib = colecoes.bibtex(c, ana)
    assert "@book{tomlin1990geographic," in bib
    assert "doi = {10.5555/tomlin.1990}" in bib
    assert "OWL Primer" in bib and "Curso C" not in bib


def test_fluxo_web(client, ana_com_itens):
    ana, (r1, *_) = ana_com_itens
    client.force_login(ana)
    r = client.post(reverse("colecoes"), {"nome": "Artigo",
                                          "visibilidade": "privado", "descricao": ""})
    c = ana.colecoes.get()
    assert r.url == reverse("colecao", args=[c.id])
    client.post(reverse("registro_para_colecao", args=[r1.id]), {"colecao_id": c.id})
    e = c.entradas.get()
    client.post(reverse("editar_entrada", args=[e.id]),
                {f"e{e.id}-nota": "seção 2"})
    e.refresh_from_db()
    assert e.nota == "seção 2"
    bib = client.get(reverse("bibtex", args=[c.id]))
    assert bib["Content-Disposition"].startswith("attachment")
    client.post(reverse("remover_entrada", args=[e.id]))
    assert c.entradas.count() == 0 and ana.registros.filter(id=r1.id).exists()


def test_bibtex_tese_e_dissertacao(criar_usuario):
    ana = criar_usuario("ana")
    t, _ = servicos.adicionar(ana, "https://x.org/t", titulo="Tese T", tipo="tese")
    d, _ = servicos.adicionar(ana, "https://x.org/d", titulo="Dissertação D", tipo="tese")
    d.item.grau = "mestrado"
    d.item.save()
    c = colecoes.criar_colecao(ana, "Refs")
    for r in (t, d):
        colecoes.adicionar_a_colecao(ana, c.id, r.id)
    bib = colecoes.bibtex(c, ana)
    assert "@phdthesis{" in bib and "@mastersthesis{" in bib


def test_secoes_agrupam_e_ordenam(ana_com_itens):
    ana, (r1, r2, r3) = ana_com_itens
    c = colecoes.criar_colecao(ana, "Web Semântica")
    rdf = colecoes.criar_secao(ana, c.id, "RDF")
    owl = colecoes.criar_secao(ana, c.id, "OWL")
    assert colecoes.criar_secao(ana, c.id, "rdf").id == rdf.id  # mesmo nome: reaproveita
    colecoes.adicionar_a_colecao(ana, c.id, r1.id, secao_id=owl.id)
    colecoes.adicionar_a_colecao(ana, c.id, r2.id, secao_id=rdf.id)
    colecoes.adicionar_a_colecao(ana, c.id, r3.id)  # sem seção
    grupos = colecoes.agrupar(c, colecoes.entradas_visiveis(c, ana), incluir_vazias=True)
    assert [(g.secao.nome if g.secao else None, [e.registro_id for e in g.entradas])
            for g in grupos] == [("RDF", [r2.id]), ("OWL", [r1.id]), (None, [r3.id])]
    assert grupos[1].progresso.concluidos == 1  # r1 está concluído
    colecoes.mover_secao(ana, owl.id, -1)
    assert [s.nome for s in c.secoes.all()] == ["OWL", "RDF"]


def test_mover_entrada_fica_na_propria_secao(ana_com_itens):
    ana, (r1, r2, r3) = ana_com_itens
    c = colecoes.criar_colecao(ana, "T")
    s = colecoes.criar_secao(ana, c.id, "Módulo 1")
    e1 = colecoes.adicionar_a_colecao(ana, c.id, r1.id, secao_id=s.id)
    e2 = colecoes.adicionar_a_colecao(ana, c.id, r2.id, secao_id=s.id)
    colecoes.adicionar_a_colecao(ana, c.id, r3.id)
    colecoes.mover_entrada(ana, e2.id, -1)
    assert [e.registro_id for e in s.entradas.order_by("ordem")] == [r2.id, r1.id]
    colecoes.mudar_secao(ana, e1.id, None)
    e1.refresh_from_db()
    assert e1.secao is None


def test_excluir_secao_preserva_itens(ana_com_itens):
    ana, (r1, *_) = ana_com_itens
    c = colecoes.criar_colecao(ana, "T")
    s = colecoes.criar_secao(ana, c.id, "Módulo")
    e = colecoes.adicionar_a_colecao(ana, c.id, r1.id, secao_id=s.id)
    colecoes.excluir_secao(ana, s.id)
    e.refresh_from_db()
    assert e.secao is None and c.entradas.count() == 1


def test_secao_de_outra_colecao_ou_pessoa(ana_com_itens, criar_usuario):
    ana, (r1, *_) = ana_com_itens
    a = colecoes.criar_colecao(ana, "A")
    b = colecoes.criar_colecao(ana, "B")
    s_b = colecoes.criar_secao(ana, b.id, "Só da B")
    with pytest.raises(servicos.NaoEncontrado):
        colecoes.adicionar_a_colecao(ana, a.id, r1.id, secao_id=s_b.id)
    e = colecoes.adicionar_a_colecao(ana, a.id, r1.id)
    with pytest.raises(servicos.NaoEncontrado):
        colecoes.mudar_secao(ana, e.id, s_b.id)
    bia = criar_usuario("bia")
    with pytest.raises(servicos.NaoEncontrado):
        colecoes.renomear_secao(bia, s_b.id, "invadida")
    with pytest.raises(servicos.NaoEncontrado):
        colecoes.criar_secao(bia, a.id, "x")


def test_bibtex_separado_por_secao(ana_com_itens):
    ana, (r1, r2, _) = ana_com_itens
    c = colecoes.criar_colecao(ana, "Artigo")
    intro = colecoes.criar_secao(ana, c.id, "Introdução")
    colecoes.adicionar_a_colecao(ana, c.id, r1.id, secao_id=intro.id)
    colecoes.adicionar_a_colecao(ana, c.id, r2.id)
    bib = colecoes.bibtex(c, ana)
    assert bib.index("OWL Primer") < bib.index("% --- Introdução ---") < bib.index("tomlin")


def test_secoes_pela_web(client, ana_com_itens, criar_usuario):
    ana, (r1, *_) = ana_com_itens
    c = colecoes.criar_colecao(ana, "T", visibilidade="publico")
    client.force_login(ana)
    client.post(reverse("criar_secao", args=[c.id]), {"nome": "RDF"})
    s = c.secoes.get()
    client.post(reverse("adicionar_a_colecao", args=[c.id]),
                {"registro_id": r1.id, "secao_id": s.id})
    assert c.entradas.get().secao == s
    client.post(reverse("editar_secao", args=[s.id]), {"acao": "renomear", "nome": "RDF 1.1"})
    s.refresh_from_db()
    assert s.nome == "RDF 1.1"
    assert "RDF 1.1" in client.get(reverse("colecao", args=[c.id])).content.decode()
    client.force_login(criar_usuario("bia"))
    assert client.post(reverse("editar_secao", args=[s.id]),
                       {"acao": "excluir"}).status_code == 404
    assert client.post(reverse("criar_secao", args=[c.id]), {"nome": "x"}).status_code == 404


def test_criar_item_direto_na_colecao(client, logado):
    ana = logado("ana")
    c = colecoes.criar_colecao(ana, "Inglês")
    s = colecoes.criar_secao(ana, c.id, "Podcasts")
    r = client.post(reverse("adicionar"), {
        "doi_ou_url": "", "titulo": "6 Minute English", "tipo": "", "status": "estudando",
        "visibilidade": "privado", "colecao_id": c.id, "secao_id": s.id})
    entrada = c.entradas.get()
    assert entrada.registro.item.titulo == "6 Minute English"
    assert entrada.secao == s
    assert r.url == reverse("colecao", args=[c.id]) + f"#entrada-{entrada.id}"
    pagina = client.get(reverse("colecao", args=[c.id])).content.decode()
    assert "Novo item nesta coleção" in pagina


def test_criar_item_em_colecao_alheia_e_404(client, logado, criar_usuario):
    bia = criar_usuario("bia")
    c = colecoes.criar_colecao(bia, "Dela")
    logado("ana")
    r = client.post(reverse("adicionar"), {
        "titulo": "X", "status": "estudando", "visibilidade": "privado", "colecao_id": c.id})
    assert r.status_code == 404
    assert not c.entradas.exists()
    assert not Registro.objects.filter(item__titulo="X").exists()


def test_pratica_nao_conta_no_progresso_e_colecao_mostra_atividade(client, logado):
    from tracker import estudo

    ana = logado("ana")
    c = colecoes.criar_colecao(ana, "Inglês")
    pratica, _ = servicos.adicionar(ana, "https://gemini.google.com", titulo="Gemini",
                                    tipo="pratica", status="estudando")
    livro, _ = servicos.adicionar(ana, "https://x.org/l", titulo="Grammar in Use",
                                  status="concluido")
    for r in (pratica, livro):
        colecoes.adicionar_a_colecao(ana, c.id, r.id)
    estudo.registrar_sessao(ana, pratica.id, 25)
    p = colecoes.progresso(c.entradas.all())
    assert (p.concluidos, p.total) == (1, 1)
    pagina = client.get(reverse("colecoes")).content.decode()
    assert "25 min</strong> nesta semana, última sessão hoje" in pagina
    item = client.get(reverse("editar_registro", args=[pratica.id])).content.decode()
    assert "Datas e prazo" in item and "Etapas: <strong>nenhuma</strong>" in item
    assert "Progresso: <strong>sem medida</strong>" not in item


def test_topicos_pela_colecao(client, logado):
    ana = logado("ana")
    c = colecoes.criar_colecao(ana, "Escritas")
    r, _ = servicos.adicionar(ana, "https://a.org", titulo="Artigo LUCC", tipo="pratica")
    e = colecoes.adicionar_a_colecao(ana, c.id, r.id)
    url = reverse("colecao", args=[c.id])
    html = client.get(url).content.decode()
    assert f'id="tp{e.id}_topicos_texto"' in html
    resp = client.post(reverse("topicos_do_registro", args=[r.id]),
                       {"topicos_texto": "lucc, dissmodel", "next": f"{url}#entrada-{e.id}"})
    assert resp.url == f"{url}#entrada-{e.id}"
    assert "?topico=lucc" in client.get(url).content.decode()


def test_arquivados_escondidos_na_colecao(client, logado):
    ana = logado("ana")
    c = colecoes.criar_colecao(ana, "Modelagem")
    a, _ = servicos.adicionar(ana, "https://a.org", titulo="Ativo", tipo="artigo")
    b, _ = servicos.adicionar(ana, "https://b.org", titulo="Guardado", tipo="artigo")
    for r in (a, b):
        colecoes.adicionar_a_colecao(ana, c.id, r.id)
    servicos.atualizar_registro(ana, b.id, status="concluido")
    Registro.objects.filter(id=b.id).update(arquivado=True)
    url = reverse("colecao", args=[c.id])
    html = client.get(url).content.decode()
    assert "Ativo" in html and "Guardado" not in html and "Mostrar 1 arquivado" in html
    p = colecoes.progresso(c.entradas.all())
    assert (p.concluidos, p.total) == (0, 1)
    assert "Guardado" in client.get(url, {"arquivados": "1"}).content.decode()


def test_prateleira_sem_colecao_e_filtro(client, logado):
    """ADR 0085: itens fora de coleções aparecem numa prateleira e num filtro; práticas não."""
    from tracker import colecoes as col
    from tracker import servicos

    ana = logado("ana")
    livro, _ = servicos.adicionar(ana, "", titulo="Livro solto", tipo="livro")
    servicos.adicionar(ana, "", titulo="Duolingo", tipo="pratica")
    dentro, _ = servicos.adicionar(ana, "", titulo="Livro guardado", tipo="livro")
    c = col.criar_colecao(ana, "Leituras")
    col.adicionar_a_colecao(ana, c.id, dentro.id)

    pagina = client.get("/colecoes/").content.decode()
    assert "Sem coleção" in pagina and "Livro solto" in pagina
    assert pagina.count("Duolingo") == 0
    assert "colecao=nenhuma" in pagina and "selecionar=1" in pagina

    lista = client.get("/meus/?colecao=nenhuma&visao=cards").content.decode()
    assert "Livro solto" in lista and "Livro guardado" not in lista and "Duolingo" not in lista
    assert livro.id in [r.id for r in servicos.meus_registros(ana, colecao_id=servicos.SEM_COLECAO)]


def test_colecao_vazia_convida_a_adicionar(client, logado):
    from tracker import colecoes as col

    ana = logado("ana")
    col.criar_colecao(ana, "Vazia")
    pagina = client.get("/colecoes/").content.decode()
    assert "Coleção vazia" in pagina


def test_muitas_colecoes_viram_lista_compacta(client, logado):
    """ADR 0085: a partir de 8 coleções, linhas com lombadas e barra dividida."""
    from tracker import colecoes as col
    from tracker import servicos

    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "", titulo="Livro", tipo="livro", status="concluido")
    for i in range(7):
        col.criar_colecao(ana, f"C{i}")
    assert 'class="linha-colecao"' not in client.get("/colecoes/").content.decode()
    c = col.criar_colecao(ana, "Oitava")
    col.adicionar_a_colecao(ana, c.id, r.id)
    pagina = client.get("/colecoes/").content.decode()
    assert pagina.count('class="linha-colecao"') == 8 and 'class="faixa-capas"' not in pagina
    assert "1 de 1 concluído" in pagina and 'aria-label="100% concluídos"' in pagina


# --- Resumo da coleção pública para quem não é dono (teste de invasão, 19/12/2026) -----


@pytest.mark.parametrize("como", ["colega", "visitante"])
def test_colecao_publica_nao_conta_privados_nem_minutos(client, criar_usuario, como):
    import datetime as dt

    from tracker.models import Sessao

    ana = criar_usuario("ana")
    pub, _ = servicos.adicionar(ana, "https://x.org/p", titulo="Público",
                                visibilidade=Visibilidade.PUBLICO)
    priv, _ = servicos.adicionar(ana, "https://x.org/s", titulo="Privado")
    c = colecoes.criar_colecao(ana, "Pública", visibilidade=Visibilidade.PUBLICO)
    for r in (pub, priv):
        colecoes.adicionar_a_colecao(ana, c.id, r.id)
    Sessao.objects.create(usuario=ana, registro=priv, data=dt.date.today(), minutos=40)
    if como == "colega":
        client.force_login(criar_usuario("bob"))
    html = client.get(reverse("colecao", args=[c.id])).content.decode()
    assert "1 item" in html and "2 itens" not in html
    assert "nesta semana" not in html
    client.force_login(ana)  # a dona continua vendo tudo
    html = client.get(reverse("colecao", args=[c.id])).content.decode()
    assert "2 itens" in html and "nesta semana" in html
