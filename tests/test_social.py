from conftest import DOI_TOMLIN
from django.urls import reverse

from tracker import servicos
from tracker.models import Registro, Visibilidade


def _mostra_constancia(usuario):
    """A constância começa só para amigos (ADR 0117); estes testes abrem a todos com login,
    como faria a pessoa em Conta."""
    from tracker.models import Perfil

    Perfil.objects.update_or_create(usuario=usuario, defaults={"constancia_para": "todos"})


def test_busca_mostra_so_quem_tem_algo_publico(criar_usuario):
    ana, bia, leo = criar_usuario("ana"), criar_usuario("bia"), criar_usuario("leonardo")
    servicos.adicionar(ana, DOI_TOMLIN, visibilidade=Visibilidade.PUBLICO)
    servicos.adicionar(bia, DOI_TOMLIN)  # só privado
    # sem login: só quem tem algo público, ou o username exato
    assert [p.usuario.username for p in servicos.buscar_pessoas(None)] == ["ana"]
    assert [p.usuario.username for p in servicos.buscar_pessoas(None, "bi")] == []
    assert [p.usuario.username for p in servicos.buscar_pessoas(None, "@bia")] == ["bia"]
    # logado: todo mundo do servidor, para achar amigos sem nada público (revisão de 06/12)
    assert sorted(p.usuario.username for p in servicos.buscar_pessoas(leo)) == ["ana", "bia"]
    assert [p.usuario.username for p in servicos.buscar_pessoas(leo, "bi")] == ["bia"]
    # a própria pessoa não aparece na lista
    assert "ana" not in [p.usuario.username for p in servicos.buscar_pessoas(ana)]


def test_busca_por_nome(criar_usuario):
    ana = criar_usuario("ana")
    ana.first_name, ana.last_name = "Ana", "Lima"
    ana.save()
    servicos.adicionar(ana, DOI_TOMLIN, visibilidade=Visibilidade.PUBLICO)
    assert [p.usuario.username for p in servicos.buscar_pessoas(None, "lima")] == ["ana"]


def test_seguir_pela_pagina_de_pessoas(client, criar_usuario, logado):
    ana = criar_usuario("ana")
    servicos.adicionar(ana, DOI_TOMLIN, visibilidade=Visibilidade.PUBLICO)
    bia = logado("bia")
    html = client.get(reverse("pessoas")).content.decode()
    assert "@ana" in html
    r = client.post(reverse("seguir", args=["ana"]), {"next": reverse("pessoas")})
    assert r.url == reverse("pessoas") and bia.seguindo.count() == 1
    r = client.post(reverse("seguir", args=["ana"]), {"next": "https://malicioso.example/"})
    assert r.url == reverse("perfil", args=["ana"])  # não segue para fora do site


def test_visibilidade_padrao(client, logado):
    ana = logado("ana")
    servicos.atualizar_conta(ana, nome="Ana Lima", bio="GIS", visibilidade_padrao="publico")
    r, _ = servicos.adicionar(ana, DOI_TOMLIN)
    assert r.visibilidade == "publico"
    # quem informa a visibilidade explicitamente continua mandando
    r2, _ = servicos.adicionar(ana, "https://x.org", titulo="X", visibilidade="privado")
    assert r2.visibilidade == "privado"
    # o formulário já vem com a preferência marcada
    html = client.get(reverse("meus_itens")).content.decode()
    assert 'value="publico" selected' in html


def test_conta_e_bio(client, logado):
    ana = logado("ana")
    client.post(reverse("conta"), {"nome": "Ana Lima", "bio": "<b>GIS</b> e ontologias",
                                   "visibilidade_padrao": "publico"})
    ana.refresh_from_db()
    assert ana.get_full_name() == "Ana Lima"
    assert servicos.perfil_de(ana).visibilidade_padrao == "publico"
    html = client.get(reverse("perfil", args=["ana"])).content.decode()
    assert "&lt;b&gt;GIS&lt;/b&gt; e ontologias" in html


def test_quero_estudar_respeita_padrao(client, criar_usuario, logado):
    ana = criar_usuario("ana")
    r, _ = servicos.adicionar(ana, DOI_TOMLIN, visibilidade=Visibilidade.PUBLICO)
    bia = logado("bia")
    servicos.atualizar_conta(bia, nome="Bia", bio="", visibilidade_padrao="publico")
    client.post(reverse("quero_estudar", args=[r.item_id]))
    meu = Registro.objects.get(usuario=bia)
    assert meu.item_id == r.item_id and meu.visibilidade == "publico"


def test_perfil_com_avatar_constancia_e_conexoes(client, criar_usuario, logado):
    """Perfil para motivar (ADR 0070): avatar desenhado, números de constância, listas de
    quem segue e é seguido; a constância some para os outros se a pessoa esconder."""
    from tracker import estudo
    from tracker.models import Perfil

    ana = criar_usuario("ana")
    _mostra_constancia(ana)
    r, _ = servicos.adicionar(ana, "https://duolingo.com", titulo="Duolingo", tipo="pratica")
    estudo.registrar_sessao(ana, r.id, 30)
    bia = logado("bia")
    servicos.seguir(bia, "ana")
    html = client.get(reverse("perfil", args=["ana"])).content.decode()
    assert "<h2>Constância</h2>" in html and "de estudo em" in html and "✓ Seguindo" in html
    assert reverse("seguidores", args=["ana"]) in html and reverse("seguindo", args=["ana"]) in html
    assert "Duolingo" not in html  # item privado não aparece
    seg = client.get(reverse("seguidores", args=["ana"])).content.decode()
    assert "@bia" in seg
    assert "Não segue ninguém" in client.get(reverse("seguindo", args=["ana"])).content.decode()
    # avatar: escolhido na conta da Bia, aparece no cabeçalho
    client.post(reverse("conta"), {"nome": "Bia", "visibilidade_padrao": "privado",
                                   "avatar": "raposa", "cor_avatar": "verde",
                                   "constancia_para": "todos"})
    p = Perfil.objects.get(usuario=bia)
    assert (p.avatar, p.cor_avatar, p.constancia_para) == ("raposa", "verde", "todos")
    assert "avatar-svg" in client.get(reverse("inicio")).content.decode()
    client.post(reverse("conta"), {"nome": "Bia", "visibilidade_padrao": "privado",
                                   "avatar": "<script>", "cor_avatar": "verde"})
    assert Perfil.objects.get(usuario=bia).avatar == "raposa"  # inválido não grava
    # Ana esconde a constância: some para a Bia
    Perfil.objects.filter(usuario=ana).update(constancia_para="ninguem")
    assert "<h2>Constância</h2>" not in client.get(reverse("perfil", args=["ana"])).content.decode()



def test_aba_amigos_mostra_a_semana_de_quem_sigo(client, criar_usuario, logado):
    """Aba Amigos (ADR 0071): você primeiro, depois quem estudou mais recentemente;
    quem escondeu a constância aparece sem números."""
    from datetime import timedelta

    from django.utils import timezone

    from tracker import estudo
    from tracker.models import Perfil

    hoje = timezone.localdate()
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    criar_usuario("caio")
    for u, dias in ((bia, 3), (ana, 0)):
        r, _ = servicos.adicionar(u, "https://x.org", titulo="X", tipo="pratica")
        estudo.registrar_sessao(u, r.id, 20, hoje - timedelta(days=dias))
    eu = logado("eu")
    for nome in ("bia", "ana", "caio"):
        servicos.seguir(eu, nome)
    for u in (ana, bia):
        _mostra_constancia(u)
    linhas = estudo.amigos(eu, hoje)
    assert [a.usuario.username for a in linhas] == ["eu", "ana", "bia", "caio"]
    assert linhas[1].quando == "estudou hoje" and linhas[1].semana[hoje.weekday()]
    assert linhas[3].quando == "ainda sem estudo"
    Perfil.objects.update_or_create(usuario=bia, defaults={"constancia_para": "ninguem"})
    html = client.get(reverse("feed")).content.decode()
    assert "Esta semana" in html and "Estudou hoje" in html and "Constância oculta" in html
    assert "há 3 dias" not in html
    assert client.get("/feed/").status_code == 302  # endereço antigo


def test_amigos_oferece_seguir_de_volta(client, criar_usuario, logado):
    """Quem segue você e você ainda não segue aparece em Amigos com "Seguir de volta"."""
    eu = logado("eu")
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    servicos.seguir(ana, "eu")
    servicos.seguir(bia, "eu")
    servicos.seguir(eu, "bia")
    html = client.get(reverse("feed")).content.decode()
    assert "Seguem você" in html and "Seguir de volta" in html and "@ana<" in html
    assert html.count("Seguir de volta") == 1  # a Bia eu já sigo
    assert "2 pessoas seguem você" in html


def test_perfil_mostra_numeros_de_itens_sem_titulos_privados(client, criar_usuario, logado):
    """Em andamento (por tipo) e concluídos no ano; privados contam só como número
    (análise de 06/12). "Quero fazer" não aparece."""
    from django.utils import timezone

    from tracker.models import Status

    ana = criar_usuario("ana")
    for t in ("L1", "L2"):
        servicos.adicionar(ana, "", titulo=t, tipo="livro", status=Status.ESTUDANDO)
    servicos.adicionar(ana, "", titulo="Duo", tipo="pratica", status=Status.ESTUDANDO)
    servicos.adicionar(ana, "", titulo="Fila", tipo="livro")  # quero fazer
    feito, _ = servicos.adicionar(ana, "", titulo="Segredo concluído", tipo="livro")
    servicos.atualizar_registro(ana, feito.id, status=Status.CONCLUIDO)
    feito.refresh_from_db()
    assert feito.concluido_em.year == timezone.localdate().year
    _mostra_constancia(ana)
    logado("bia")
    html = client.get(reverse("perfil", args=["ana"])).content.decode()
    assert "Em andamento: 2 livros e 1 prática." in html
    assert "<strong class=\"num\">3</strong>em andamento" in html
    assert "<strong class=\"num\">1</strong>concluído" in html
    assert "Segredo concluído" not in html and "Quero fazer" not in html
    assert 'href="#status-concluido"' not in html  # nenhum concluído público para mostrar


def test_pagina_do_amigo_mostra_semana_habitos_e_progresso(client, criar_usuario, logado):
    """ADR 0076: semana com meta, hábitos públicos e o que está estudando, nessa ordem;
    sem minutos por item; nada disso se a pessoa esconde a constância."""
    from tracker import estudo
    from tracker.models import Perfil

    ana = criar_usuario("ana")
    duo, _ = servicos.adicionar(ana, "", titulo="Duolingo", tipo="pratica",
                                visibilidade="publico")
    servicos.atualizar_registro(ana, duo.id, meta_semanal=5)
    livro, _ = servicos.adicionar(ana, "", titulo="Livro Z", tipo="livro", visibilidade="publico",
                                  status="estudando")
    servicos.atualizar_registro(ana, livro.id, total=200, posicao=50, medida="paginas")
    estudo.registrar_sessao(ana, duo.id, 15)
    _mostra_constancia(ana)
    logado("bia")
    html = client.get(reverse("perfil", args=["ana"])).content.decode()
    i_semana, i_hab, i_est = (html.index("Esta semana"), html.index("<h2>Hábitos</h2>"),
                              html.index("Estudando agora (1)"))
    assert i_semana < html.index("<h2>Constância</h2>") < i_hab < i_est
    assert "1 de 5 nesta semana" in html and "da meta" in html
    assert "50 de 200" in html  # progresso do livro
    assert "Pessoas</a>" not in html.split("menu-conta")[1].split("</details>")[0]
    Perfil.objects.filter(usuario=ana).update(constancia_para="ninguem")
    html = client.get(reverse("perfil", args=["ana"])).content.decode()
    assert "Esta semana" not in html and "<h2>Hábitos</h2>" not in html


def test_minutos_so_entre_amigos_mutuos_que_compartilham(client, criar_usuario, logado):
    """ADR 0077: minutos de hoje e comparação da semana exigem que os dois liguem a opção e
    se sigam nos dois sentidos; desligado por padrão."""
    from tracker import estudo
    from tracker.models import Perfil

    ana = criar_usuario("ana")
    _mostra_constancia(ana)
    r, _ = servicos.adicionar(ana, "", titulo="Livro A", tipo="livro")
    estudo.registrar_sessao(ana, r.id, 35)
    bia = logado("bia")
    rb, _ = servicos.adicionar(bia, "", titulo="Livro B", tipo="livro")
    estudo.registrar_sessao(bia, rb.id, 20)
    servicos.seguir(bia, "ana")

    def ana_na_lista():
        return next(a for a in estudo.amigos(bia) if a.usuario == ana)

    assert ana_na_lista().minutos_hoje is None  # padrão: desligado
    assert estudo.amigos(bia)[0].minutos_hoje == 20  # os meus, sempre
    Perfil.objects.filter(usuario__in=[ana, bia]).update(compartilhar_minutos=True)
    assert ana_na_lista().minutos_hoje is None  # ainda não é mútuo
    servicos.seguir(ana, "bia")
    assert ana_na_lista().minutos_hoje == 35
    assert "Estudou hoje, 35 min" in client.get(reverse("feed")).content.decode()
    html = client.get(reverse("perfil", args=["ana"])).content.decode()
    assert 'class="comparacao"' in html and "você 20 min" in html and "<em>20</em>" in html
    # Você sempre primeiro (ADR 0091), e os dois nomes levam ao perfil
    legenda = html.split('class="legenda-comparacao"')[1].split("</div>")[0]
    meu = f'href="{reverse("perfil", args=["bia"])}">Você</a>'
    dele = f'href="{reverse("perfil", args=["ana"])}">'
    assert meu in legenda and dele in legenda and legenda.index(meu) < legenda.index(dele)
    # escala (ADR 0092): sem dia fora da curva, linear a partir do zero
    from tracker.estudo import Comparacao
    c = Comparacao(letras="STQQSSD", dele=[0, 0, 10, 0, 0, 0, 0],
                   meus=[6, 20, 3, 0, 0, 0, 0], hoje=2)
    assert c.escala == 20 and not any(b.cortada for _, m, d, _ in c.barras for b in (m, d))
    # um dia com mais de 3× o segundo: a escala segue o segundo e a barra maior é cortada
    c.meus[1] = 140
    assert c.escala == 15
    _, m, d, _ = c.barras[1]
    assert m.cortada and m.altura == 100 and m.minutos == 140 and not d.minutos
    _, m, d, _ = c.barras[2]
    assert d.altura == 67 and m.altura == 20 and not d.cortada
    assert 'class="meu tem" style="height:' in html  # dia com estudo tem altura mínima
    # sem reciprocidade de quem olha: quem não compartilha não vê os dos outros
    Perfil.objects.filter(usuario=bia).update(compartilhar_minutos=False)
    assert ana_na_lista().minutos_hoje is None
    assert 'class="comparacao"' not in client.get(reverse("perfil", args=["ana"])).content.decode()
    # constância oculta vence: nada de minutos
    Perfil.objects.filter(usuario=bia).update(compartilhar_minutos=True)
    Perfil.objects.filter(usuario=ana).update(constancia_para="ninguem")
    assert estudo.comparacao(bia, ana) is None


def test_perfil_pessoas_e_conexoes_pedem_login(client, criar_usuario):
    """ADR 0117: quem não entrou não vê perfil, busca de pessoas nem listas de seguidores;
    a constância de conta nova começa só para amigos."""
    from tracker.models import Perfil

    ana = criar_usuario("ana")
    reg, _ = servicos.adicionar(ana, DOI_TOMLIN, visibilidade=Visibilidade.PUBLICO)
    for url in (reverse("perfil", args=["ana"]), reverse("pessoas"),
                reverse("seguidores", args=["ana"]), reverse("seguindo", args=["ana"])):
        r = client.get(url)
        assert r.status_code == 302 and r.url.startswith(reverse("entrar")), url
    assert servicos.perfil_de(ana).constancia_para == "amigos"
    assert Perfil._meta.get_field("constancia_para").default == "amigos"
    # a página do item segue aberta, sem o link de Pessoas no menu de visitante
    item = client.get(reverse("item", args=[reg.item_id]))
    assert item.status_code == 200 and 'href="/pessoas/"' not in item.content.decode()


def test_constancia_so_para_amigos(client, criar_usuario, logado):
    """ADR 0117: com "amigos", só quem a pessoa segue de volta vê a constância; seguir de
    volta vale como aceitar. Opção inválida não grava."""
    from tracker import estudo
    from tracker.models import Perfil

    ana = criar_usuario("ana")
    r, _ = servicos.adicionar(ana, "", titulo="Livro A", tipo="livro")
    estudo.registrar_sessao(ana, r.id, 30)
    bia = logado("bia")
    servicos.seguir(bia, "ana")

    def bia_ve():
        return "<h2>Constância</h2>" in client.get(
            reverse("perfil", args=["ana"])).content.decode()

    def ana_oculta_na_aba():
        return next(a for a in estudo.amigos(bia) if a.usuario == ana).oculto

    assert not bia_ve() and ana_oculta_na_aba()  # padrão amigos, Ana não segue a Bia
    servicos.seguir(ana, "bia")  # Ana aceita seguindo de volta
    assert bia_ve() and not ana_oculta_na_aba()
    assert servicos.ve_constancia(bia, ana) and not servicos.ve_constancia(
        criar_usuario("caio"), ana)
    Perfil.objects.filter(usuario=ana).update(constancia_para="ninguem")
    assert not bia_ve() and ana_oculta_na_aba()
    servicos.deixar_de_seguir(ana, "bia")
    Perfil.objects.filter(usuario=ana).update(constancia_para="todos")
    assert bia_ve() and not ana_oculta_na_aba()
    # a própria Ana vê sempre, com o aviso de quem mais vê
    client.force_login(ana)
    html = client.get(reverse("perfil", args=["ana"])).content.decode()
    assert "<h2>Constância</h2>" in html and "Todos com login veem esta parte" in html
    client.post(reverse("conta"), {"nome": "Ana", "visibilidade_padrao": "privado",
                                   "constancia_para": "qualquer"})
    assert Perfil.objects.get(usuario=ana).constancia_para == "todos"
