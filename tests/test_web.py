"""Fluxo de uso pelas páginas."""

from conftest import DOI_TOMLIN, SENHA
from django.contrib.auth import get_user_model
from django.urls import reverse

from tracker import servicos
from tracker.models import Registro


def test_cadastro_e_login(client, db):
    r = client.post(
        reverse("cadastro"),
        {"username": "sergio", "first_name": "Sérgio", "password1": SENHA},
    )
    assert r.status_code == 302
    assert client.get(reverse("meus_itens")).status_code == 200


def test_adicionar_editar_e_remover(client, logado):
    ana = logado("ana")
    r = client.post(
        reverse("adicionar"),
        {"doi_ou_url": DOI_TOMLIN, "status": "estudando", "visibilidade": "privado",
         "topicos": "GIS, map algebra"},
    )
    reg = Registro.objects.get(usuario=ana)
    assert r.url == reverse("editar_registro", args=[reg.id])

    client.post(
        reverse("editar_registro", args=[reg.id]),
        {"status": "concluido", "avaliacao": "5", "visibilidade": "publico",
         "notas": "operadores focais", "topicos_texto": "gis"},
    )
    reg.refresh_from_db()
    assert (reg.status, reg.avaliacao, reg.visibilidade) == ("concluido", 5, "publico")
    assert [t.nome for t in reg.topicos.all()] == ["gis"]

    pagina = client.get(reverse("meus_itens") + "?status=concluido").content.decode()
    assert "Geographic Information Systems" in pagina

    url = reverse("remover_registro", args=[reg.id])
    client.post(url)  # sem confirmar: só mostra o que se perde
    assert Registro.objects.filter(id=reg.id).exists()
    assert "não tem como desfazer" in client.get(url).content.decode()
    client.post(url, {"confirmar": "1"})
    assert not Registro.objects.filter(id=reg.id).exists()


def test_limpar_avaliacao(client, logado):
    ana = logado("ana")
    client.post(reverse("adicionar"), {"doi_ou_url": DOI_TOMLIN, "status": "estudando",
                                       "visibilidade": "privado"})
    reg = Registro.objects.get(usuario=ana)
    dados = {"status": "estudando", "visibilidade": "privado", "notas": "", "topicos_texto": ""}
    client.post(reverse("editar_registro", args=[reg.id]), {**dados, "avaliacao": "3"})
    client.post(reverse("editar_registro", args=[reg.id]), {**dados, "avaliacao": ""})
    reg.refresh_from_db()
    assert reg.avaliacao is None


def test_seguir_pelo_perfil(client, logado, criar_usuario):
    criar_usuario("ana")
    bia = logado("bia")
    client.post(reverse("seguir", args=["ana"]))
    assert bia.seguindo.count() == 1
    client.post(reverse("seguir", args=["ana"]), {"acao": "deixar"})
    assert bia.seguindo.count() == 0


def test_estado_pausado_e_abandonado_vira_arquivado(client, logado):
    ana = logado("ana")
    client.post(reverse("adicionar"), {"doi_ou_url": DOI_TOMLIN, "status": "estudando",
                                       "visibilidade": "privado"})
    reg = Registro.objects.get(usuario=ana)
    client.post(reverse("editar_registro", args=[reg.id]),
                {"status": "pausado", "avaliacao": "", "visibilidade": "privado",
                 "notas": "", "topicos_texto": ""})
    reg.refresh_from_db()
    assert reg.status == "pausado"
    html = client.get(reverse("meus_itens") + "?status=pausado").content.decode()
    assert "Geographic Information Systems" in html and "Abandonado" not in html
    # "abandonado" (backups antigos) vira pausado + arquivado
    servicos.atualizar_registro(ana, reg.id, status="abandonado")
    reg.refresh_from_db()
    assert (reg.status, reg.arquivado) == ("pausado", True)


def test_titulos_das_paginas_sao_curtos(client, logado):
    import re

    logado("ana")
    for url in ("/meus/", "/colecoes/", "/progresso/", "/conta/", "/conta/exportar/"):
        titulo = re.search(r"<title>(.*?)</title>", client.get(url).content.decode(), re.S)
        assert titulo and len(titulo.group(1)) < 80 and "<" not in titulo.group(1), url


def test_menu_principal_marca_a_pagina_atual_e_conta_fica_no_menu(client, logado):
    logado("ana")
    html = client.get("/colecoes/").content.decode()
    assert 'href="/meus/" aria-current="page"' in html  # Coleções é aba da Biblioteca
    assert 'href="/colecoes/" aria-current="true"' in html
    assert 'class="menu-conta"' in html and "Conta e backup" in html


def test_so_itens_publicos_recebem_marca(client, logado):
    from tracker import servicos

    u = logado("ana")
    servicos.adicionar(u, "", titulo="Privado", visibilidade="privado")
    html = client.get("/meus/").content.decode()
    assert "🔒" not in html and "meta publico" not in html
    servicos.adicionar(u, "", titulo="Aberto", visibilidade="publico")
    assert "meta publico" in client.get("/meus/").content.decode()


def test_titulo_na_minha_lista_abre_o_meu_registro(client, logado):
    ana = logado("ana")
    reg, _ = servicos.adicionar(ana, "https://busuu.com", titulo="Busuu")
    pagina = client.get(reverse("meus_itens")).content.decode()
    assert f'href="{reverse("editar_registro", args=[reg.id])}">Busuu</a>' in pagina


def test_arquivar_tira_da_lista_mas_nao_da_colecao(client, logado):
    from tracker import colecoes

    ana = logado("ana")
    reg, _ = servicos.adicionar(ana, "https://busuu.com", titulo="Busuu")
    c = colecoes.criar_colecao(ana, "Inglês")
    colecoes.adicionar_a_colecao(ana, c.id, reg.id)
    client.post(reverse("arquivar_registro", args=[reg.id]), {"acao": "arquivar"})
    lista = client.get(reverse("meus_itens")).content.decode()
    assert ">Busuu</a>" not in lista and "Arquivados (1)" in lista
    assert ">Busuu</a>" in client.get(reverse("meus_itens") + "?arquivados=1").content.decode()
    # continua na coleção, mas escondido até pedir (ADR 0057)
    colecao = client.get(reverse("colecao", args=[c.id])).content.decode()
    assert ">Busuu</a>" not in colecao and "Mostrar 1 arquivado" in colecao
    colecao = client.get(reverse("colecao", args=[c.id]), {"arquivados": "1"}).content.decode()
    assert "Busuu" in colecao and "arquivado" in colecao
    client.post(reverse("arquivar_registro", args=[reg.id]), {"acao": "desarquivar"})
    assert ">Busuu</a>" in client.get(reverse("meus_itens")).content.decode()


def test_inicio_e_a_biblioteca(client, logado):
    from tracker import cartoes, colecoes

    ana = logado("ana")
    html = client.get(reverse("inicio")).content.decode()  # ADR 0041: início é o dia
    assert 'href="/" aria-current="page"' in html
    colecoes.criar_colecao(ana, "Inglês")
    r, _ = servicos.adicionar(ana, "https://x.org", titulo="Livro", status="estudando")
    cartoes.guardar(ana, "break the ice", "quebrar o gelo")
    html = client.get(reverse("inicio")).content.decode()
    assert "1</strong> cartão para revisar hoje" in html and "Começar agora: Livro" in html
    assert "nesta semana" not in html  # conta sem sessão: sem números zerados (rodada 43)
    biblioteca = client.get(reverse("meus_itens")).content.decode()
    assert "<h1>Biblioteca</h1>" in biblioteca and 'href="/colecoes/">Coleções</a>' in biblioteca
    client.logout()
    assert client.get(reverse("inicio")).url == reverse("entrar")


def test_arquivar_item_alheio_e_404(client, logado, criar_usuario):
    bia = criar_usuario("bia")
    reg, _ = servicos.adicionar(bia, "https://x.org", titulo="Dela")
    logado("ana")
    assert client.post(reverse("arquivar_registro", args=[reg.id])).status_code == 404


def test_salvamento_automatico_responde_json(client, logado):
    ana = logado("ana")
    reg, _ = servicos.adicionar(ana, "https://x.org", titulo="X")
    url = reverse("editar_registro", args=[reg.id])
    dados = {"status": "estudando", "visibilidade": "privado", "notas": "anotação",
             "topicos_texto": "", "avaliacao": "", "medida": ""}
    r = client.post(url, dados, HTTP_X_SALVAMENTO="automatico")
    assert r.json() == {"ok": True}
    reg.refresh_from_db()
    assert reg.notas == "anotação"
    r = client.post(url, {**dados, "status": "inexistente"}, HTTP_X_SALVAMENTO="automatico")
    assert r.status_code == 400 and r.json()["ok"] is False
    # sem JavaScript, Salvar continua na página do item
    assert client.post(url, dados).url == url


def test_sem_social_some_o_feed(client, logado, settings):
    settings.RECURSOS = {**settings.RECURSOS, "social": False}
    logado("ana")
    pagina = client.get(reverse("meus_itens")).content.decode()
    assert "<span>Amigos</span>" not in pagina
    assert client.get(reverse("feed")).status_code == 404


def test_tipos_ordenados_pelo_uso(client, logado):
    ana = logado("ana")
    assert [v for v, _ in servicos.tipos_por_uso(ana)][:3] == ["livro", "artigo", "curso"]
    for n in range(2):
        servicos.adicionar(ana, f"https://p.org/{n}", titulo=f"P{n}", tipo="pratica")
    servicos.adicionar(ana, "https://v.org", titulo="V", tipo="video")
    assert [v for v, _ in servicos.tipos_por_uso(ana)][:3] == ["pratica", "video", "livro"]
    html = client.get(reverse("meus_itens")).content.decode()
    trecho = html[html.index('<select name="tipo"'):]
    assert trecho.index('value="pratica"') < trecho.index('value="livro"')
    assert trecho.index('value=""') < trecho.index('value="pratica"')  # "detectar" no topo


def test_atalhos_de_novo_e_ebook_em_porcentagem(client, logado):
    """Curso no lugar de E-book (revisão antes de congelar); o e-book é o "Acompanhar em" do
    atalho Livro."""
    ana = logado("ana")
    assert servicos.atalhos_novo(ana) == ["livro", "curso", "pratica", "artigo"]
    html = client.get(reverse("meus_itens")).content.decode()
    assert 'data-abrir="novo-curso"' in html and 'data-abrir="novo-ebook"' not in html
    assert "Outro item…" in html
    livro = html[html.index('id="novo-livro"'):]
    livro = livro[:livro.index("</form>")]
    assert 'name="medida"' in livro and "porcentagem (e-book)" in livro
    client.post(reverse("adicionar"), {"titulo": "Clean Code (Kindle)", "tipo": "livro",
                                       "status": "quero_estudar", "visibilidade": "privado",
                                       "medida": "percentual"})
    reg = Registro.objects.get(item__titulo="Clean Code (Kindle)")
    assert (reg.medida, reg.total) == ("percentual", 100)
    client.post(reverse("adicionar"), {"titulo": "Django para iniciantes", "tipo": "curso",
                                       "status": "estudando", "visibilidade": "privado"})
    assert Registro.objects.get(item__titulo="Django para iniciantes").item.tipo == "curso"
    servicos.adicionar(ana, "https://g.org", titulo="Gemini", tipo="pratica")
    servicos.adicionar(ana, "https://d.org", titulo="Duolingo", tipo="pratica")
    assert servicos.atalhos_novo(ana)[:3] == ["pratica", "livro", "curso"]


def test_atalho_artigo_aceita_so_o_titulo(client, logado):
    """Artigo ainda sem DOI (um que a pessoa está escrevendo): basta o título."""
    logado("ana")
    html = client.get(reverse("meus_itens")).content.decode()
    campo = html[html.index('id="artigo-doi"'):]
    campo = campo[:campo.index(">")]
    assert "required" not in campo
    assert "DOI ou link (opcional)" in html
    r = client.post(reverse("adicionar"), {"doi_ou_url": "", "titulo": "Meu artigo em escrita",
                                           "tipo": "artigo", "status": "quero_estudar",
                                           "visibilidade": "privado"})
    reg = Registro.objects.get(item__titulo="Meu artigo em escrita")
    assert reg.item.tipo == "artigo" and r.url == reverse("editar_registro", args=[reg.id])
    # sem DOI e sem título continua pedindo um dos dois
    client.post(reverse("adicionar"), {"doi_ou_url": "", "titulo": "", "tipo": "artigo",
                                       "status": "quero_estudar", "visibilidade": "privado"})
    assert Registro.objects.count() == 1


def test_biblioteca_filtra_por_tipo_lembra_o_filtro_e_tem_estante(client, logado):
    ana = logado("ana")
    servicos.adicionar(ana, "https://l.org", titulo="Designing Data", tipo="livro",
                       status="estudando")
    servicos.adicionar(ana, "https://l2.org", titulo="Livro na fila", tipo="livro")
    servicos.adicionar(ana, "https://g.org", titulo="Gemini", tipo="pratica", status="estudando")
    url = reverse("meus_itens")
    html = client.get(url + "?tipo=livro&status=estudando&f=1").content.decode()
    html = html[html.index('aria-label="Filtrar por tipo"'):]  # depois do Continuar
    assert "Designing Data" in html and ">Gemini<" not in html and "Livro na fila" not in html
    assert ">Livros <span>2</span>" in html
    # voltar a Itens reabre no último filtro
    r = client.get(url)
    assert r.status_code == 302 and "tipo=livro" in r.url and "status=estudando" in r.url
    # "Tudo" e "Todos" limpam (e isso também é lembrado)
    client.get(url + "?f=1")
    assert client.get(url).status_code == 200
    estante = client.get(url + "?visao=estante&f=1").content.decode()
    assert 'class="capa"' in estante and "--capa:#" in estante


def test_filtro_por_colecao_na_biblioteca(client, logado, criar_usuario):
    from tracker import colecoes

    ana = logado("ana")
    c = colecoes.criar_colecao(ana, "Inglês")
    g, _ = servicos.adicionar(ana, "https://g.org", titulo="Gemini", tipo="pratica")
    servicos.adicionar(ana, "https://l.org", titulo="Livro de fora", tipo="livro")
    colecoes.adicionar_a_colecao(ana, c.id, g.id)
    html = client.get(reverse("meus_itens") + f"?colecao={c.id}&f=1").content.decode()
    assert ">Gemini<" in html and "Livro de fora" not in html and "Inglês <span" in html
    # coleção de outra pessoa não filtra nada (e não vaza o nome)
    bia = criar_usuario("bia")
    dela = colecoes.criar_colecao(bia, "Segredo")
    html = client.get(reverse("meus_itens") + f"?colecao={dela.id}&f=1").content.decode()
    assert "Segredo" not in html and "Livro de fora" in html


def test_link_do_item_em_botao_com_o_site(client, logado):
    ana = logado("ana")
    reg, _ = servicos.adicionar(ana, "https://www.geographicdata.science/book/",
                                titulo="Geographic Data Science with Python", tipo="livro")
    html = client.get(reverse("editar_registro", args=[reg.id])).content.decode()
    assert "↗ Abrir geographicdata.science" in html and 'target="_blank"' in html


def test_link_de_podcast_do_spotify_vira_podcast(client, logado):
    from tracker import oembed

    ana = logado("ana")
    url = "https://open.spotify.com/show/3RihSOXq9XSPdaX1Ob4IF3?si=abc"
    r, _ = servicos.adicionar(ana, url)
    assert (r.item.titulo, r.item.tipo, r.item.onde.nome) == ("Inglês do Zero", "podcast",
                                                              "Spotify")
    # com título digitado (sem buscar na rede), o tipo vem do endereço
    r2, _ = servicos.adicionar(ana, "https://open.spotify.com/episode/xyz", titulo="Ep. 12")
    assert r2.item.tipo == "podcast"
    assert oembed.tipo_por_url("https://open.spotify.com/intl-pt/show/abc") == "podcast"
    assert oembed.tipo_por_url("https://open.spotify.com/track/abc") is None
    assert oembed.tipo_por_url("https://podcasts.apple.com/br/podcast/x/id1") == "podcast"
    assert oembed.tipo_por_url("https://youtu.be/abc") == "video"


def test_topicos_ja_usados_aparecem_para_escolher(client, logado, criar_usuario):
    from tracker import cartoes

    ana = logado("ana")
    a, _ = servicos.adicionar(ana, "https://a.org", titulo="A")
    b, _ = servicos.adicionar(ana, "https://b.org", titulo="B")
    servicos.atualizar_registro(ana, a.id, topicos=["inglês", "gramática"])
    servicos.atualizar_registro(ana, b.id, topicos=["inglês"])
    cartoes.guardar(ana, "break the ice", "quebrar o gelo", topicos=["vocabulário"])
    bia = criar_usuario("bia")
    c, _ = servicos.adicionar(bia, "https://c.org", titulo="C")
    servicos.atualizar_registro(bia, c.id, topicos=["segredo da bia"])
    assert servicos.topicos_em_uso(ana) == ["inglês", "gramática", "vocabulário"]
    html = client.get(reverse("editar_registro", args=[b.id])).content.decode()
    assert '"gram\\u00e1tica"' in html and "segredo da bia" not in html
    assert '"vocabul\\u00e1rio"' in client.get(reverse("cartoes")).content.decode()
    # contexto: os do próprio item e dos cartões dele vêm antes dos mais usados
    d, _ = servicos.adicionar(ana, "https://d.org", titulo="D")
    cartoes.guardar(ana, "look up", "procurar", registro_id=d.id, topicos=["phrasal verbs"])
    assert servicos.topicos_sugeridos(ana, d.id)[0] == "phrasal verbs"
    # e os de itens da mesma coleção
    from tracker import colecoes
    col = colecoes.criar_colecao(ana, "Inglês")
    colecoes.adicionar_a_colecao(ana, col.id, a.id)
    colecoes.adicionar_a_colecao(ana, col.id, d.id)
    sug = servicos.topicos_sugeridos(ana, d.id)
    assert sug[:3] == ["phrasal verbs", "gramática", "inglês"] and "vocabulário" in sug


def test_titulo_do_programa_vem_da_pagina():
    from tracker import oembed

    pagina = ('<html><head><meta property="og:type" content="music.radio_station">'
              '<meta property="og:title" content="English with Thiago &amp; Friends">'
              '</head></html>')
    assert oembed.titulo_og(pagina) == "English with Thiago & Friends"
    invertido = '<meta content="Outro nome" property="og:title" />'
    assert oembed.titulo_og(invertido) == "Outro nome"
    assert oembed.titulo_og("<html></html>") == ""


def test_tabela_tem_coluna_adicionado_e_ordena_por_ela(client, logado):
    from datetime import timedelta

    from django.utils import timezone

    from tracker.models import Registro

    ana = logado("ana")
    velho, _ = servicos.adicionar(ana, "https://a.org", titulo="Antigo")
    novo, _ = servicos.adicionar(ana, "https://b.org", titulo="Recente")
    Registro.objects.filter(id=velho.id).update(criado_em=timezone.now() - timedelta(days=30))
    html = client.get(reverse("meus_itens") + "?f=1&visao=tabela").content.decode()
    assert "Adicionado" in html and "ordem=-adicionado" in html  # datas: recentes primeiro
    url = reverse("meus_itens") + "?f=1&visao=tabela&ordem="
    html = client.get(url + "-adicionado").content.decode()
    assert html.index("Recente") < html.index("Antigo") and 'aria-sort="descending"' in html
    html = client.get(url + "adicionado").content.decode()
    assert html.index("Antigo") < html.index("Recente")


def test_acoes_em_lote_so_nos_proprios_itens(client, logado, criar_usuario):
    from tracker import colecoes
    from tracker.models import Registro, Sessao

    ana = logado("ana")
    a, _ = servicos.adicionar(ana, "https://a.org", titulo="A")
    b, _ = servicos.adicionar(ana, "https://b.org", titulo="B")
    alheio, _ = servicos.adicionar(criar_usuario("bia"), "https://c.org", titulo="C")
    url = reverse("acao_em_lote")
    volta = reverse("meus_itens") + "?visao=estante"
    r = client.post(url, {"r": [a.id, b.id, alheio.id], "acao": "arquivar", "next": volta})
    assert r.url == volta
    assert Registro.objects.filter(id__in=[a.id, b.id], arquivado=True).count() == 2
    assert not Registro.objects.get(id=alheio.id).arquivado  # o de outra pessoa não muda
    client.post(url, {"r": [a.id, b.id], "acao": "status", "valor": "pausado"})
    assert set(Registro.objects.filter(id__in=[a.id, b.id]).values_list("status", flat=True)) \
        == {"pausado"}
    col = colecoes.criar_colecao(ana, "Inglês")
    client.post(url, {"r": [a.id, b.id], "acao": "colecao", "valor": str(col.id)})
    assert col.entradas.count() == 2
    client.post(url, {"r": [a.id, b.id, alheio.id], "acao": "visibilidade", "valor": "publico"})
    vis = Registro.objects.filter(id__in=[a.id, b.id]).values_list("visibilidade", flat=True)
    assert set(vis) == {"publico"}
    assert Registro.objects.get(id=alheio.id).visibilidade == "privado"
    # remover: passa pela confirmação, com o total
    Sessao.objects.create(registro=a, usuario=ana, data="2026-12-01", minutos=30)
    r = client.post(url, {"r": [a.id, b.id], "acao": "remover", "next": volta})
    pagina = client.get(r.url).content.decode()
    assert "Remover 2 itens?" in pagina and "1 sessão" in pagina and "30 min" in pagina
    assert Registro.objects.filter(id__in=[a.id, b.id]).count() == 2
    client.post(r.url, {"r": [a.id, b.id], "confirmar": "1", "next": volta})
    assert not Registro.objects.filter(id__in=[a.id, b.id]).exists()
    assert Registro.objects.filter(id=alheio.id).exists()
    assert client.get(reverse("remover_em_lote") + f"?r={alheio.id}").status_code == 404


def test_progresso_semanas_no_topo_com_filtro(client, logado, criar_usuario):
    from django.utils import timezone

    from tracker import colecoes
    from tracker.models import Sessao

    ana = logado("ana")
    hoje = timezone.localdate()
    livro, _ = servicos.adicionar(ana, "https://l.org", titulo="Um Livro", tipo="livro")
    busuu, _ = servicos.adicionar(ana, "https://busuu.com", titulo="Busuu", tipo="pratica")
    Sessao.objects.create(registro=livro, usuario=ana, data=hoje, minutos=40)
    Sessao.objects.create(registro=busuu, usuario=ana, data=hoje, minutos=15)
    Sessao.objects.create(registro=busuu, usuario=ana, data=hoje, minutos=10)
    col = colecoes.criar_colecao(ana, "Inglês")
    colecoes.adicionar_a_colecao(ana, col.id, busuu.id)
    alheio, _ = servicos.adicionar(criar_usuario("bia"), "https://x.org", titulo="X")
    url = reverse("progresso")

    pagina = client.get(url).content.decode()
    assert "Esta semana" in pagina and "Constância" not in pagina  # fica na aba Ano
    assert "Constância" in client.get(url, {"aba": "ano"}).content.decode()
    assert "1h05" in pagina and "Práticas" in pagina and "Inglês" in pagina
    assert ">3<" in pagina  # sessões da semana

    def esta_semana(ver):
        return client.get(url, {"ver": ver}).context["esta_semana"]

    assert esta_semana("t:pratica").minutos == 25
    assert esta_semana(f"c:{col.id}").sessoes == 2
    assert esta_semana(f"i:{livro.id}").minutos == 40
    # item de outra pessoa ou valor estranho: mostra tudo
    assert esta_semana(f"i:{alheio.id}").minutos == 65
    assert esta_semana("zzz").minutos == 65


def test_metas_por_tipo_e_colecao(client, logado, criar_usuario):
    from django.utils import timezone

    from tracker import colecoes, portabilidade
    from tracker.models import Colecao, MetaEstudo, MetaRecorte, Sessao

    ana = logado("ana")
    hoje = timezone.localdate()
    livro, _ = servicos.adicionar(ana, "https://l.org", titulo="Um Livro", tipo="livro")
    busuu, _ = servicos.adicionar(ana, "https://busuu.com", titulo="Busuu", tipo="pratica")
    Sessao.objects.create(registro=livro, usuario=ana, data=hoje, minutos=80)
    Sessao.objects.create(registro=busuu, usuario=ana, data=hoje, minutos=15)
    col = colecoes.criar_colecao(ana, "Inglês")
    colecoes.adicionar_a_colecao(ana, col.id, busuu.id)
    url = reverse("progresso")

    client.post(url, {"valor": "3", "unidade": "horas", "recorte": "t:livro"})
    client.post(url, {"valor": "5", "unidade": "dias", "recorte": f"c:{col.id}"})
    client.post(url, {"valor": "4", "unidade": "dias", "recorte": ""})  # a de Tudo
    assert MetaEstudo.objects.get(usuario=ana).valor == 4
    m = MetaRecorte.objects.get(usuario=ana, recorte="t:livro")
    assert (m.tipo, m.valor) == ("minutos", 180)
    # salvar de novo no mesmo recorte troca, não duplica
    client.post(url, {"valor": "2,5", "unidade": "horas", "recorte": "t:livro"})
    assert MetaRecorte.objects.filter(usuario=ana).count() == 2
    assert MetaRecorte.objects.get(usuario=ana, recorte="t:livro").valor == 150

    r = client.get(url)
    linhas = {lin.rotulo: lin for lin in r.context["metas"]}
    assert set(linhas) == {"Geral", "Livros", "Inglês"}
    assert linhas["Livros"].semana.minutos == 80 and not linhas["Livros"].semana.cumprida
    assert linhas["Inglês"].semana.dias == 1
    assert "1h20 de 2h30" in r.content.decode()
    # metas de item não entram na lista: viram a linha "Hábitos"
    busuu.meta_semanal = 7
    busuu.save()
    r = client.get(url)
    assert {lin.rotulo for lin in r.context["metas"]} == {"Geral", "Livros", "Inglês"}
    h = r.context["habitos"]
    assert h.total == 1 and h.cumpridos == 0
    assert "Hábitos" in r.content.decode()
    # com filtro e meta própria, o gráfico mostra o ✓
    assert client.get(url, {"ver": "t:livro"}).context["com_meta"]
    assert not client.get(url, {"ver": "t:pratica"}).context["com_meta"]

    # coleção de outra pessoa não vale; o limite é 5
    alheia = colecoes.criar_colecao(criar_usuario("bia"), "Dela")
    client.post(url, {"valor": "3", "unidade": "dias", "recorte": f"c:{alheia.id}"})
    assert not MetaRecorte.objects.filter(recorte=f"c:{alheia.id}").exists()
    for t in ["artigo", "curso", "video", "podcast"]:
        client.post(url, {"valor": "1", "unidade": "dias", "recorte": f"t:{t}"})
    assert MetaRecorte.objects.filter(usuario=ana).count() == 5

    # vai e volta no arquivo
    dados = portabilidade.exportar(ana)
    assert {"colecao": "Inglês", "tipo": "dias", "valor": 5} in dados["metas_recorte"]
    cris = criar_usuario("cris")
    portabilidade.importar(cris, dados)
    nova = Colecao.objects.get(usuario=cris, nome="Inglês")
    assert MetaRecorte.objects.get(usuario=cris, recorte=f"c:{nova.id}").valor == 5

    # remover
    client.post(reverse("remover_meta_recorte", args=[m.id]))
    assert not MetaRecorte.objects.filter(id=m.id).exists()
    assert client.post(reverse("remover_meta_recorte", args=[m.id])).status_code == 404


def test_media_semanal_conta_desde_a_primeira_semana_com_estudo():
    from types import SimpleNamespace as S

    from tracker.views import _media_semanal

    assert _media_semanal([S(minutos=0)] * 5) is None
    assert _media_semanal([S(minutos=0), S(minutos=0), S(minutos=60), S(minutos=0)]) == 30


def test_apagar_varias_sessoes(client, logado, criar_usuario):
    from tracker import estudo
    from tracker.models import Sessao

    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://busuu.com", titulo="Busuu", tipo="pratica")
    s1 = estudo.registrar_sessao(ana, r.id, 3)
    s2 = estudo.registrar_sessao(ana, r.id, 8)
    s3 = estudo.registrar_sessao(ana, r.id, 5)
    bia = criar_usuario("bia")
    rb, _ = servicos.adicionar(bia, "https://x.org", titulo="X")
    alheia = estudo.registrar_sessao(bia, rb.id, 10)
    url = reverse("remover_sessoes_em_lote")
    assert f'data-selecionavel="{s1.id}"' in client.get(reverse("sessoes")).content.decode()
    r1 = client.post(url, {"r": [s1.id, s2.id, alheia.id]})
    pagina = r1.content.decode()
    assert "Apagar 2 sessões?" in pagina and "11 min" in pagina
    assert Sessao.objects.count() == 4
    client.post(url, {"r": [s1.id, s2.id, alheia.id], "confirmar": "1"})
    assert set(Sessao.objects.values_list("id", flat=True)) == {s3.id, alheia.id}


def test_topicos_no_topo_do_item(client, logado):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://a.org", titulo="A", tipo="livro")
    url = reverse("editar_registro", args=[r.id])
    assert "+ tópicos" in client.get(url).content.decode()
    client.post(reverse("topicos_do_registro", args=[r.id]), {"topicos_texto": "gis, python"})
    assert {t.nome for t in r.topicos.all()} == {"gis", "python"}
    html = client.get(url).content.decode()
    assert "?topico=gis" in html and 'id="tp_topicos_texto"' in html
    assert 'id="id_topicos_texto"' not in html  # saiu das Anotações
    # salvar as anotações (sem o campo) não apaga os tópicos
    client.post(url, {"status": "estudando", "visibilidade": "privado", "notas": "oi"})
    assert {t.nome for t in r.topicos.all()} == {"gis", "python"}


def test_lancar_sessao_pelo_progresso(client, logado, criar_usuario):
    """O + do Progresso lança uma sessão feita, escolhendo o item (ADR 0064)."""
    from datetime import timedelta

    from django.utils import timezone

    from tracker.models import Sessao

    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://busuu.com", titulo="Busuu", tipo="pratica")
    feito, _ = servicos.adicionar(ana, "https://f.org", titulo="Feito")
    feito.status = "concluido"
    feito.save()
    bia = criar_usuario("bia")
    rb, _ = servicos.adicionar(bia, "https://x.org", titulo="Alheio")
    url = reverse("lancar_sessao_geral")
    assert url in client.get(reverse("progresso")).content.decode()
    pagina = client.get(url).content.decode()
    assert "Busuu" in pagina and "Feito" not in pagina and "Alheio" not in pagina
    ontem = timezone.localdate() - timedelta(days=1)
    resp = client.post(url, {"registro": r.id, "minutos": 30, "data": ontem.isoformat(),
                             "nota": "unidade 3"})
    assert resp.status_code == 302
    s = Sessao.objects.get()
    assert (s.registro_id, s.minutos, s.data, s.nota) == (r.id, 30, ontem, "unidade 3")
    # Item de outra pessoa, minutos inválidos e dia futuro não lançam nada.
    amanha = (timezone.localdate() + timedelta(days=1)).isoformat()
    for dados in ({"registro": rb.id, "minutos": 10}, {"registro": r.id, "minutos": 0},
                  {"registro": r.id, "minutos": 10, "data": amanha}):
        assert client.post(url, dados).status_code == 200
    assert Sessao.objects.count() == 1


def test_mais_contextual_em_cada_aba(client, logado):
    """Cada aba tem o seu + (ADR 0064)."""
    from tracker import colecoes

    ana = logado("ana")
    c = colecoes.criar_colecao(ana, "Inglês")
    casos = {
        reverse("inicio"): f'{reverse("meus_itens")}#novo',
        reverse("cartoes"): 'href="#novo-cartao"',
        reverse("caderno"): f'{reverse("cartoes")}#novo-cartao',
        reverse("sessoes"): reverse("lancar_sessao_geral"),
        reverse("colecao", args=[c.id]): 'class="fab so-com-js" href="#novo"',
    }
    for pagina, alvo in casos.items():
        html = client.get(pagina).content.decode()
        assert 'class="fab' in html and alvo in html, pagina


def test_acoes_do_estudo_no_menu_do_item(client, logado):
    """Lançar sessão e sessões moram no ⋯ do item (análise de 06/12); a meta do hábito saiu
    de lá e fica à vista na aba (ADR 0107). Lançar pela página geral aceita "parei em"."""
    from tracker import estudo
    from tracker.models import Sessao

    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://l.org", titulo="Livro L", tipo="livro")
    servicos.atualizar_registro(ana, r.id, total=300)
    estudo.registrar_sessao(ana, r.id, 20)
    html = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert f'{reverse("lancar_sessao_geral")}?item={r.id}' in html
    assert f'{reverse("sessoes")}?item={r.id}' in html and 'href="#meta-habito"' not in html
    assert "Meta: <strong>nenhuma</strong>" in html and "Prazo: <strong>nenhum</strong>" in html
    assert "<summary>Lançar uma sessão feita</summary>" not in html
    client.post(reverse("lancar_sessao_geral"), {"registro": r.id, "minutos": 15, "posicao": 40})
    assert Sessao.objects.filter(registro=r, minutos=15, posicao=40).exists()


def test_visibilidade_a_vista_e_no_menu(client, logado, settings):
    """ADR 0075: a visibilidade fica em Detalhes (aba Estudo), no menu ⋯ e no topo."""
    settings.RECURSOS = {**settings.RECURSOS, "social": True}
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "", titulo="Livro X", tipo="livro")
    url = reverse("editar_registro", args=[r.id])
    html = client.get(url).content.decode()
    assert 'id="detalhes"' in html and "Tornar público" in html and "Privado</a>" in html
    assert 'form="form-registro"' in html  # campos de Detalhes entram no mesmo salvamento
    client.post(reverse("visibilidade_registro", args=[r.id]), {"visibilidade": "publico"})
    r.refresh_from_db()
    assert r.publico
    assert "Tornar privado" in client.get(url).content.decode()
    # o salvamento do form (inclusive os campos de Detalhes) continua funcionando
    client.post(url, {"status": "concluido", "visibilidade": "privado", "notas": "ok"})
    r.refresh_from_db()
    assert r.status == "concluido" and not r.publico and r.notas == "ok"
    # valor inválido e item de outra pessoa não mudam nada
    client.post(reverse("visibilidade_registro", args=[r.id]), {"visibilidade": "x"})
    logado("bia")
    assert client.post(reverse("visibilidade_registro", args=[r.id]),
                       {"visibilidade": "publico"}).status_code == 404


def test_dados_do_item_volta_para_onde_veio(client, logado):
    """O ← de Dados do item segue o next; sem ele, vai para o meu item, não a página pública."""
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "", titulo="Livro Y", tipo="livro")
    meu = reverse("editar_registro", args=[r.id])
    url = reverse("editar_item", args=[r.item.id])
    assert f'href="{meu}">← Livro Y' in client.get(url).content.decode()
    assert 'href="/meus/">← Livro Y' in client.get(url + "?next=/meus/").content.decode()
    externo = client.get(url + "?next=https://exemplo.com/").content.decode()
    assert f'href="{meu}">← Livro Y' in externo  # next de outro site é ignorado


def test_telas_de_acesso_com_marca_e_uma_senha_so(client, db):
    """ADR 0080: entrar e criar conta com a frase do app; cadastro com um campo de senha só,
    as regras do Django valem; o topo não mostra os links de visitante."""
    entrar = client.get(reverse("entrar")).content.decode()
    assert "Anote, acompanhe, estude junto." in entrar and 'nav class="visitante"' not in entrar
    cadastro = client.get(reverse("cadastro")).content.decode()
    assert 'name="password1"' in cadastro and 'name="password2"' not in cadastro
    assert 'autocomplete="new-password"' in cadastro
    fraca = client.post(reverse("cadastro"), {"username": "rui", "first_name": "Rui",
                                              "password1": "12345678"})
    assert fraca.status_code == 200 and not get_user_model().objects.filter(username="rui").exists()


def test_selecionar_vira_cancelar_no_mesmo_lugar(client, logado):
    """ADR 0089: botão de texto "Selecionar"; no modo, "Selecionar todos" e "Cancelar" em cima."""
    ana = logado("ana")
    servicos.adicionar(ana, "https://a.org", titulo="A")
    html = client.get(reverse("meus_itens") + "?f=1&visao=cards").content.decode()
    assert "☑" not in html and "data-entrar-selecao>Selecionar</button>" in html
    assert 'class="cabecalho-selecao' in html and "data-sair-selecao>Cancelar</button>" in html
    assert "Selecionar todos" in html
    barra = html[html.index('id="barra-lote"'):]
    barra = barra[:barra.index("</form>")]
    assert "data-sair-selecao" not in barra  # o ✕ saiu da barra de baixo
