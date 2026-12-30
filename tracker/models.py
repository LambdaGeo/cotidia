"""Modelo de dados.

Decisão central: Item é o catálogo, compartilhado por todos; Registro é a relação
pessoal de um usuário com um item (status, notas, avaliação, visibilidade).
O usuário é o User padrão do Django.
"""

import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.dispatch import receiver

Usuario = settings.AUTH_USER_MODEL


class TipoItem(models.TextChoices):
    ARTIGO = "artigo", "Artigo"
    LIVRO = "livro", "Livro"
    CAPITULO = "capitulo", "Capítulo"
    # Tese e dissertação são um tipo só; o grau (Item.grau) separa no BibTeX.
    TESE = "tese", "Tese ou dissertação"
    CURSO = "curso", "Curso"
    VIDEO = "video", "Vídeo"
    PALESTRA = "palestra", "Palestra"
    PODCAST = "podcast", "Podcast"
    DOCUMENTACAO = "documentacao", "Documentação"
    REPOSITORIO = "repositorio", "Repositório/código"
    # Atividade contínua, sem fim nem páginas: app de idiomas, conversa com IA, exercícios.
    PRATICA = "pratica", "Prática"
    OUTRO = "outro", "Outro"


class Status(models.TextChoices):
    # Rótulos neutros (ADR 0054): servem para estudar e para produzir. Os códigos guardados
    # no banco continuam os mesmos.
    QUERO_ESTUDAR = "quero_estudar", "Quero fazer"
    ESTUDANDO = "estudando", "Em andamento"
    PAUSADO = "pausado", "Em espera"  # não confundir com pausar o cronômetro
    CONCLUIDO = "concluido", "Concluído"


class Visibilidade(models.TextChoices):
    PRIVADO = "privado", "Privado"
    PUBLICO = "publico", "Público"


class Autor(models.Model):
    """Autor, instrutor ou palestrante. Compartilhado por todo o catálogo (ADR 0021)."""

    nome = models.CharField(max_length=200, blank=True, help_text="Prenomes, ex.: Gilberto")
    sobrenome = models.CharField(max_length=200, help_text="Ex.: Câmara")
    chave = models.CharField(max_length=420, unique=True, editable=False)
    orcid = models.CharField("ORCID", max_length=19, blank=True)
    criado_por = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="+")
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "autor"
        verbose_name_plural = "autores"
        ordering = ["sobrenome", "nome"]

    def save(self, *args, **kwargs):
        from .normalizacao import chave_autor

        self.chave = chave_autor(self.nome, self.sobrenome)
        super().save(*args, **kwargs)

    @property
    def nome_completo(self) -> str:
        return f"{self.nome} {self.sobrenome}".strip()

    @property
    def nome_citacao(self) -> str:
        """Forma do BibTeX: 'Sobrenome, Nome'."""
        return f"{self.sobrenome}, {self.nome}" if self.nome else self.sobrenome

    def __str__(self) -> str:
        return self.nome_completo


class CategoriaVeiculo(models.TextChoices):
    PERIODICO = "periodico", "Periódico"
    EVENTO = "evento", "Evento"
    EDITORA = "editora", "Editora"
    PLATAFORMA = "plataforma", "Plataforma"
    INSTITUICAO = "instituicao", "Instituição"
    ORGANIZACAO = "organizacao", "Organização"


# Categoria sugerida para "onde" conforme o tipo do item.
CATEGORIA_POR_TIPO = {
    "artigo": CategoriaVeiculo.PERIODICO,
    "livro": CategoriaVeiculo.EDITORA,
    "capitulo": CategoriaVeiculo.EDITORA,
    "tese": CategoriaVeiculo.INSTITUICAO,
    "pratica": CategoriaVeiculo.PLATAFORMA,
    "curso": CategoriaVeiculo.PLATAFORMA,
    "video": CategoriaVeiculo.PLATAFORMA,
    "palestra": CategoriaVeiculo.EVENTO,
    "podcast": CategoriaVeiculo.PLATAFORMA,
    "documentacao": CategoriaVeiculo.ORGANIZACAO,
    "repositorio": CategoriaVeiculo.PLATAFORMA,
    "outro": CategoriaVeiculo.PLATAFORMA,
}

# Como chamar "autores" e "onde" em cada tipo (rótulos da interface).
ROTULOS_POR_TIPO = {
    "artigo": ("Autores", "Periódico ou evento"),
    "livro": ("Autores", "Editora"),
    "capitulo": ("Autores", "Editora"),
    "tese": ("Autor", "Instituição"),
    "curso": ("Instrutores", "Plataforma"),
    "video": ("Autores ou canal", "Plataforma"),
    "palestra": ("Palestrantes", "Evento ou plataforma"),
    "podcast": ("Apresentadores", "Plataforma"),
    "documentacao": ("Autores", "Organização"),
    "repositorio": ("Mantenedores", "Plataforma"),
    "pratica": ("Autores", "Plataforma"),  # autores ficam escondidos na edição (ADR 0108)
    "outro": ("Autores", "Onde"),
}


class Veiculo(models.Model):
    """Onde algo foi publicado ou está disponível: periódico, evento, editora,
    plataforma (YouTube, Coursera…), instituição ou organização (ADR 0021)."""

    nome = models.CharField(max_length=300)
    categoria = models.CharField(max_length=12, choices=CategoriaVeiculo.choices)
    chave = models.CharField(max_length=300, unique=True, editable=False)
    site = models.URLField(max_length=500, blank=True)
    criado_por = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="+")
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "veículo"
        verbose_name_plural = "veículos"
        ordering = ["nome"]

    def save(self, *args, **kwargs):
        from .normalizacao import chave_texto

        self.chave = chave_texto(self.nome)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.nome


class Grau(models.TextChoices):
    """Só para teses e dissertações: decide phdthesis ou mastersthesis no BibTeX."""

    NAO_INFORMADO = "", "não informado"
    MESTRADO = "mestrado", "Mestrado (dissertação)"
    DOUTORADO = "doutorado", "Doutorado (tese)"


# Ordem inicial dos tipos nas listas; depois, os mais usados por cada pessoa sobem.
ORDEM_TIPOS = ["livro", "artigo", "curso", "pratica", "video", "documentacao", "podcast",
               "palestra", "capitulo", "tese", "repositorio", "outro"]


class Item(models.Model):
    tipo = models.CharField(max_length=15, choices=TipoItem.choices, default=TipoItem.OUTRO)
    grau = models.CharField(max_length=10, choices=Grau.choices, blank=True)
    titulo = models.CharField("título", max_length=500)
    ano = models.PositiveSmallIntegerField(null=True, blank=True)
    doi = models.CharField("DOI", max_length=200, unique=True, null=True, blank=True)
    isbn = models.CharField("ISBN", max_length=13, unique=True, null=True, blank=True,
                            help_text="ISBN-13, sem hífens.")
    # Sugestão para o total de quem registra o item (ADR 0025); cada registro tem o seu.
    paginas_total = models.PositiveIntegerField("número de páginas", null=True, blank=True)
    url = models.URLField("URL", max_length=1000, blank=True)
    onde = models.ForeignKey(Veiculo, on_delete=models.SET_NULL, null=True, blank=True,
                             related_name="itens", verbose_name="onde")
    editora = models.ForeignKey(Veiculo, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="itens_editados")
    titulo_obra = models.CharField(
        "título da obra", max_length=500, blank=True,
        help_text="Para capítulos: o livro (ou os anais) em que o capítulo saiu.",
    )
    volume = models.CharField(max_length=30, blank=True)
    numero = models.CharField("número", max_length=30, blank=True)
    paginas = models.CharField("páginas", max_length=30, blank=True)
    edicao = models.CharField("edição", max_length=30, blank=True)
    # Quem cuida dos dados do item (ADR 0086). Fica vazio se a conta for apagada, e a posse
    # passa adiante quando o dono tira o item da lista dele.
    criado_por = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="itens_criados")
    criado_em = models.DateTimeField(auto_now_add=True)
    # Capa oficial do catálogo (Open Library, pelo ISBN), igual para todos (ADR 0044).
    capa = models.FileField(upload_to="capas/catalogo", blank=True, editable=False)
    # Cor da lombada tirada da capa oficial (ADR 0100); vazia = a cor gerada pelo título.
    cor_capa = models.CharField(max_length=7, blank=True, editable=False)
    # Quando a lista de referências foi buscada no Crossref (ADR 0126); vazio = ainda não.
    referencias_buscadas_em = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = "item"
        verbose_name_plural = "itens"
        ordering = ["titulo"]

    def __str__(self) -> str:
        return self.titulo

    @property
    def lista_autores(self) -> list["Autor"]:
        # .all() aproveita o prefetch_related("autorias__autor") quando ele foi feito.
        return [a.autor for a in sorted(self.autorias.all(), key=lambda a: a.ordem)]

    @property
    def autores(self) -> str:
        """Autores em texto, para exibir: 'Gilberto Câmara, Sérgio Souza Costa'."""
        return ", ".join(a.nome_completo for a in self.lista_autores)


class Autoria(models.Model):
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="autorias")
    autor = models.ForeignKey(Autor, on_delete=models.PROTECT, related_name="autorias")
    ordem = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["ordem"]
        constraints = [
            models.UniqueConstraint(fields=["item", "autor"], name="autor_uma_vez_por_item")
        ]


class Referencia(models.Model):
    """Uma obra que um item do catálogo cita (ADR 0126). É dado bibliográfico, comum a todos,
    como a lista de autores. `alvo` é o item citado quando ele está no catálogo; sem ele, a
    referência fica como texto e se liga sozinha quando alguém cadastra aquele DOI."""

    class Origem(models.TextChoices):
        CROSSREF = "crossref", "Crossref"
        MANUAL = "manual", "Manual"

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="referencias")
    alvo = models.ForeignKey(Item, on_delete=models.SET_NULL, null=True, blank=True,
                             related_name="citado_por")
    doi = models.CharField("DOI", max_length=200, blank=True, db_index=True)
    texto = models.CharField(max_length=1000, blank=True)
    ordem = models.PositiveIntegerField(default=0)
    origem = models.CharField(max_length=10, choices=Origem.choices, default=Origem.CROSSREF)
    # Quem ligou à mão (só para poder desfazer; nunca aparece na tela, ADR 0126).
    criado_por = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="referencias_ligadas", editable=False)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "referência"
        ordering = ["ordem", "id"]
        constraints = [
            models.CheckConstraint(condition=~models.Q(alvo=models.F("item")),
                                   name="referencia_nao_cita_a_si"),
        ]

    def __str__(self) -> str:
        return f"{self.item_id} → {self.alvo_id or self.doi or self.texto[:40]}"


class Topico(models.Model):
    nome = models.CharField(max_length=80, unique=True)

    class Meta:
        verbose_name = "tópico"
        ordering = ["nome"]

    def __str__(self) -> str:
        return self.nome


UNIDADE_POR_TIPO = {
    TipoItem.LIVRO: "páginas", TipoItem.CAPITULO: "páginas", TipoItem.ARTIGO: "páginas",
    TipoItem.TESE: "páginas",
    TipoItem.CURSO: "aulas",
    TipoItem.VIDEO: "minutos", TipoItem.PALESTRA: "minutos", TipoItem.PODCAST: "minutos",
    TipoItem.DOCUMENTACAO: "seções",
    TipoItem.PRATICA: "seções",  # Duolingo, Busuu: seções e unidades (ADR 0053)
}


class Medida(models.TextChoices):
    """Unidade escolhida pela pessoa; vazio usa a do tipo (ADR 0024/0025)."""

    PADRAO = "", "conforme o tipo"
    PERCENTUAL = "percentual", "porcentagem"
    POSICOES = "posicoes", "posições do Kindle"
    PAGINAS = "paginas", "páginas"
    CAPITULOS = "capitulos", "capítulos"
    AULAS = "aulas", "aulas"
    MINUTOS = "minutos", "minutos"
    SECOES = "secoes", "seções"
    UNIDADES = "unidades", "unidades"


ROTULO_MEDIDA = {
    Medida.PERCENTUAL: "%", Medida.POSICOES: "posições", Medida.PAGINAS: "páginas",
    Medida.CAPITULOS: "capítulos", Medida.AULAS: "aulas", Medida.MINUTOS: "minutos",
    Medida.SECOES: "seções", Medida.UNIDADES: "unidades",
}


class EtapaProducao(models.TextChoices):
    INDEFINIDA = "indefinida", "A definir"
    PLANEJADA = "planejada", "Planejada"
    PRODUZINDO = "produzindo", "Em produção"
    PAUSADA = "pausada", "Em espera"
    CONCLUIDA = "concluida", "Concluída"
    PUBLICADA = "publicada", "Publicada"


class Registro(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="registros")
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="registros")
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.QUERO_ESTUDAR)
    avaliacao = models.PositiveSmallIntegerField(
        "avaliação", null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(5)]
    )
    notas = models.TextField(blank=True)
    visibilidade = models.CharField(
        max_length=10, choices=Visibilidade.choices, default=Visibilidade.PRIVADO
    )
    topicos = models.ManyToManyField(Topico, blank=True, related_name="registros")
    # Progresso dentro do item (ADR 0024): unidade conforme o tipo (páginas, aulas…).
    posicao = models.PositiveIntegerField("onde parei", null=True, blank=True)
    total = models.PositiveIntegerField(null=True, blank=True)
    medida = models.CharField(
        "medir em", max_length=12, choices=Medida.choices, blank=True,
        help_text="Porcentagem serve para e-books e cursos que mostram o avanço em %; "
                  "no Kindle, há também posições.",
    )
    iniciado_em = models.DateField("início", null=True, blank=True)
    concluido_em = models.DateField("conclusão", null=True, blank=True)
    # Hábito (práticas): em quantos dias da semana quero praticar; 7 = todo dia.
    meta_semanal = models.PositiveSmallIntegerField(
        "meta do hábito", null=True, blank=True,
        choices=[(n, "todo dia" if n == 7 else f"{n}× por semana") for n in range(1, 8)])
    # Meta de prazo (ADR 0107): terminar até esta data; a página mostra o ritmo necessário.
    terminar_ate = models.DateField("terminar até", null=True, blank=True)
    # Fora da lista de itens (sem mudar o status nem o histórico); continua nas coleções.
    arquivado = models.BooleanField(default=False, db_index=True)
    # Marca "Produzindo" (ADR 0114): a obra que a pessoa está produzindo. Só diferencia; status,
    # tempo, metas e publicações não mudam.
    producao = models.BooleanField("estou produzindo", default=False)
    etapa_producao = models.CharField(
        "etapa de produção", max_length=12, choices=EtapaProducao.choices,
        default=EtapaProducao.INDEFINIDA,
    )
    # Capa privada importada do backup móvel; fica no banco e desaparece com o registro.
    capa_pessoal = models.BinaryField(null=True, blank=True, editable=False)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["usuario", "item"], name="um_registro_por_item"),
            models.CheckConstraint(
                condition=models.Q(avaliacao__isnull=True) | models.Q(avaliacao__lte=5),
                name="avaliacao_ate_5",
            ),
        ]
        ordering = ["-atualizado_em"]

    def __str__(self) -> str:
        return f"{self.usuario} · {self.item}"

    @property
    def selo_producao(self) -> str:
        """O selo da marca "Produzindo" (ADR 0114): "Produzido" depois de concluída."""
        if not self.producao:
            return ""
        return "Produzido" if self.status == Status.CONCLUIDO else "Produzindo"

    @property
    def publico(self) -> bool:
        return self.visibilidade == Visibilidade.PUBLICO

    @property
    def unidade(self) -> str:
        if self.medida:
            return ROTULO_MEDIDA[self.medida]
        i = self.item
        if i.tipo == TipoItem.LIVRO and i.url and not i.isbn and not i.paginas_total \
                and "openlibrary.org" not in i.url and "books.google" not in i.url:
            return "capítulos"  # livro na web (sem ISBN): não há páginas fixas (ADR 0025)
        return UNIDADE_POR_TIPO.get(i.tipo, "partes")

    def quantidade(self, n) -> str:
        """'212 páginas', '40%'."""
        return f"{n}%" if self.medida == Medida.PERCENTUAL else f"{n} {self.unidade}"

    @property
    def capa_pessoal_url(self) -> str:
        from django.urls import reverse

        return reverse("capa_pessoal", args=[self.id]) if self.capa_pessoal else ""

    @property
    def capa_url(self) -> str:
        """A imagem da capa oficial; vazio = capa gerada (ADR 0044, 0100)."""
        from django.urls import reverse

        if self.item.capa:
            versao = self.item.capa.name.rsplit("/", 1)[-1]
            return f"{reverse('capa_item', args=[self.item_id])}?v={versao}"
        return ""

    @property
    def eh_pratica(self) -> bool:
        return self.item.tipo == TipoItem.PRATICA

    @property
    def progresso_texto(self) -> str:
        if self.medida == Medida.PERCENTUAL:
            return f"{self.posicao or 0}%"
        return f"{self.posicao or 0} de {self.total} {self.unidade}"

    @property
    def percentual(self) -> int | None:
        # Sem total não há percentual. Com total e sem posição ("0 de 322 páginas"), é 0%:
        # devolver None aqui virava "width:None%" e a barra aparecia cheia.
        if not self.total:
            return None
        return min(100, round(100 * (self.posicao or 0) / self.total))


class Desafio(models.Model):
    """Desafio da semana em dupla (ADR 0078): os dois estudam `dias` por semana."""

    class Status(models.TextChoices):
        PENDENTE = "pendente", "Pendente"
        ATIVO = "ativo", "Ativo"
        RECUSADO = "recusado", "Recusado"
        ENCERRADO = "encerrado", "Encerrado"

    proponente = models.ForeignKey(Usuario, on_delete=models.CASCADE,
                                   related_name="desafios_propostos")
    convidado = models.ForeignKey(Usuario, on_delete=models.CASCADE,
                                  related_name="desafios_recebidos")
    class Escopo(models.TextChoices):
        TUDO = "tudo", "Qualquer estudo"
        TIPO = "tipo", "Um tipo de item"
        ITEM = "item", "Um item de cada um"

    dias = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(3), MaxValueValidator(7)])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDENTE)
    # O que conta (adendo à ADR 0078): qualquer estudo, ou só as sessões de um item de cada um.
    escopo = models.CharField(max_length=5, choices=Escopo.choices, default=Escopo.TUDO)
    tipo = models.CharField(max_length=20, blank=True)  # com escopo "tipo": livro, curso...
    registro_proponente = models.ForeignKey(Registro, null=True, blank=True,
                                            on_delete=models.SET_NULL, related_name="+")
    registro_convidado = models.ForeignKey(Registro, null=True, blank=True,
                                           on_delete=models.SET_NULL, related_name="+")
    inicio = models.DateField(null=True, blank=True)  # segunda da primeira semana
    criado_em = models.DateTimeField(auto_now_add=True)
    encerrado_em = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.proponente} × {self.convidado}: {self.dias} dias ({self.status})"


class Indicacao(models.Model):
    """Um amigo indica um item a outro (ADR 0111). Sem texto livre: não há o que moderar.
    Quem indica só fica sabendo se o amigo quis estudar; dispensar não avisa (ADR 0112)."""

    class Estado(models.TextChoices):
        NOVA = "nova", "Nova"
        ACEITA = "aceita", "Quis estudar"
        DISPENSADA = "dispensada", "Dispensada"

    de = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="indicacoes_feitas")
    para = models.ForeignKey(Usuario, on_delete=models.CASCADE,
                             related_name="indicacoes_recebidas")
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="indicacoes")
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.NOVA)
    criada_em = models.DateTimeField(auto_now_add=True)
    respondida_em = models.DateTimeField(null=True, blank=True)
    # Avisos (ADR 0112): o push a quem recebeu, e o retorno a quem indicou quando o amigo
    # quis estudar (nunca quando dispensou). `retorno_visto` é o "Ok" no Início.
    avisada_em = models.DateTimeField(null=True, blank=True)
    retorno_avisado_em = models.DateTimeField(null=True, blank=True)
    retorno_visto = models.BooleanField(default=False)

    class Meta:
        verbose_name = "indicação"
        verbose_name_plural = "indicações"
        ordering = ["-criada_em"]
        constraints = [
            models.UniqueConstraint(fields=["de", "para", "item"], name="indica_uma_vez"),
            models.CheckConstraint(condition=~models.Q(de=models.F("para")),
                                   name="nao_indica_a_si"),
        ]

    def __str__(self):
        return f"{self.de} → {self.para}: {self.item_id} ({self.estado})"


class Seguir(models.Model):
    seguidor = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="seguindo")
    seguido = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="seguidores")
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "quem segue quem"
        verbose_name_plural = "quem segue quem"
        constraints = [
            models.UniqueConstraint(fields=["seguidor", "seguido"], name="seguir_uma_vez"),
            models.CheckConstraint(
                condition=~models.Q(seguidor=models.F("seguido")), name="nao_segue_a_si"
            ),
        ]


class Colecao(models.Model):
    """Agrupa registros do dono, em ordem, com seções opcionais (ADR 0059: sem tipo).
    Um mesmo registro pode estar em várias coleções."""

    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="colecoes")
    nome = models.CharField(max_length=200)
    descricao = models.TextField("descrição", blank=True)
    visibilidade = models.CharField(
        max_length=10, choices=Visibilidade.choices, default=Visibilidade.PRIVADO
    )
    registros = models.ManyToManyField(
        Registro, through="Entrada", related_name="colecoes", blank=True
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "coleção"
        verbose_name_plural = "coleções"
        ordering = ["-atualizado_em"]

    def __str__(self) -> str:
        return self.nome

    @property
    def publica(self) -> bool:
        return self.visibilidade == Visibilidade.PUBLICO


class Secao(models.Model):
    """Subtítulo dentro de uma coleção: um módulo da trilha ou uma seção do artigo."""

    colecao = models.ForeignKey(Colecao, on_delete=models.CASCADE, related_name="secoes")
    nome = models.CharField(max_length=200)
    ordem = models.PositiveIntegerField(default=0)
    # Marco (ADR 0127): a data até a qual a pessoa quer concluir os itens da seção.
    ate = models.DateField("até", null=True, blank=True)

    class Meta:
        verbose_name = "seção"
        verbose_name_plural = "seções"
        ordering = ["ordem", "id"]

    def __str__(self) -> str:
        return self.nome


class Entrada(models.Model):
    """Um registro dentro de uma coleção, com o que só faz sentido naquele contexto."""

    colecao = models.ForeignKey(Colecao, on_delete=models.CASCADE, related_name="entradas")
    secao = models.ForeignKey(
        Secao, on_delete=models.SET_NULL, null=True, blank=True, related_name="entradas",
        verbose_name="seção",
    )
    registro = models.ForeignKey(Registro, on_delete=models.CASCADE, related_name="entradas")
    ordem = models.PositiveIntegerField(default=0)
    nota = models.TextField(
        "nota no contexto", blank=True, help_text="Ex.: usar na seção de trabalhos relacionados."
    )
    adicionada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["colecao", "registro"], name="registro_uma_vez_por_colecao"
            )
        ]
        ordering = ["ordem", "adicionada_em"]


class Consulta(models.Model):
    """Ligação de estudo (ADR 0128): estudando `de`, a pessoa foi consultar `para` (um item da
    própria Biblioteca) ou um link solto (`url` e `titulo`). É só dela: nunca aparece para
    outras pessoas, ao contrário das referências do catálogo (ADR 0126)."""

    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="consultas")
    de = models.ForeignKey(Registro, on_delete=models.CASCADE, related_name="consultas_feitas")
    para = models.ForeignKey(Registro, on_delete=models.CASCADE, null=True, blank=True,
                             related_name="consultas_recebidas")
    url = models.URLField("endereço", max_length=1000, blank=True)
    titulo = models.CharField("título", max_length=300, blank=True)
    nota = models.CharField(max_length=300, blank=True)
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["de", "para"], condition=models.Q(para__isnull=False),
                                    name="consulta_uma_vez_por_par"),
            models.CheckConstraint(condition=models.Q(para__isnull=False) | ~models.Q(url=""),
                                   name="consulta_com_item_ou_link"),
        ]
        ordering = ["criada_em", "id"]

    @property
    def link_solto(self) -> bool:
        return self.para_id is None

    def __str__(self) -> str:
        return f"{self.de} → {self.para or self.titulo or self.url}"


class Sessao(models.Model):
    """Um bloco de estudo num item. É a base da ofensiva e do dashboard."""

    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="sessoes")
    registro = models.ForeignKey(Registro, on_delete=models.CASCADE, related_name="sessoes")
    data = models.DateField()
    minutos = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(720)]
    )
    nota = models.CharField(max_length=2000, blank=True)
    posicao = models.PositiveIntegerField("onde parei", null=True, blank=True)
    # Hora em que começou (sessões do cronômetro). Lançadas à mão ficam sem: a exportação
    # para time trackers põe um horário nominal (ver exportar_sessoes).
    inicio = models.DateTimeField(null=True, blank=True)
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "sessão"
        verbose_name_plural = "sessões"
        ordering = ["-data", "-criada_em"]
        indexes = [models.Index(fields=["usuario", "data"])]


class Cronometro(models.Model):
    """Sessão em andamento. No máximo uma por usuário."""

    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE, related_name="cronometro")
    registro = models.ForeignKey(Registro, on_delete=models.CASCADE)
    # Anotações feitas durante a sessão; viram a nota da sessão ao parar.
    nota = models.CharField(max_length=2000, blank=True)
    # Modo foco (Pomodoro): meta de minutos contados; cada "mais um bloco" soma 25.
    foco_minutos = models.PositiveSmallIntegerField(null=True, blank=True)
    # Ao retomar depois de uma pausa, `inicio` avança o tempo que ficou pausado; assim o
    # tempo estudado é sempre (agora ou pausado_em) - inicio.
    inicio = models.DateTimeField()
    pausado_em = models.DateTimeField(null=True, blank=True)
    # Avisos por push já enviados nesta sessão (chaves separadas por espaço, ADR 0093).
    avisos_enviados = models.CharField(max_length=255, blank=True, default="")

    @property
    def pausado(self) -> bool:
        return self.pausado_em is not None

    @property
    def minutos(self) -> int:
        return self.segundos() // 60

    @property
    def foco_restante(self) -> int | None:
        """Segundos que faltam no bloco de foco (0 = bloco concluído); None fora do foco."""
        if not self.foco_minutos:
            return None
        return max(self.foco_minutos * 60 - self.segundos(), 0)

    @property
    def foco_bloco(self) -> int:
        return max(1, round((self.foco_minutos or 0) / 25))

    @property
    def esquecido_ao_parar(self) -> bool:
        return not self.foco_minutos and self.segundos() >= 2 * 3600

    @property
    def esquecido(self) -> bool:
        """Rodando (sem pausa) há mais de 2 h fora do modo foco: talvez tenha esquecido."""
        return not self.pausado and not self.foco_minutos and self.segundos() >= 2 * 3600

    def segundos(self, agora=None) -> int:
        from django.utils import timezone

        fim = self.pausado_em or agora or timezone.now()
        return max(int((fim - self.inicio).total_seconds()), 0)


class Assinatura(models.Model):
    """Um aparelho que aceitou receber avisos do cronômetro por Web Push (ADR 0093)."""

    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="assinaturas")
    endpoint = models.URLField(max_length=1000, unique=True)
    p256dh = models.CharField(max_length=200)
    auth = models.CharField(max_length=100)
    aparelho = models.CharField(max_length=80, blank=True)  # ex.: "Android · Chrome"
    criada_em = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.usuario} · {self.aparelho or 'aparelho'}"


class TipoMeta(models.TextChoices):
    DIAS = "dias", "dias de estudo por semana"
    MINUTOS = "minutos", "minutos de estudo por semana"


class MetaEstudo(models.Model):
    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE, related_name="meta")
    tipo = models.CharField(max_length=10, choices=TipoMeta.choices, default=TipoMeta.DIAS)
    valor = models.PositiveIntegerField(
        default=4, validators=[MinValueValidator(1), MaxValueValidator(10080)]
    )

    class Meta:
        verbose_name = "meta de estudo"
        verbose_name_plural = "metas de estudo"


class MetaRecorte(models.Model):
    """Meta da semana de um recorte (ADR 0047): um tipo ("t:livro") ou uma coleção ("c:3").

    A meta "Geral" continua em MetaEstudo; a de um item, em Registro.meta_semanal."""

    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="metas_recorte")
    recorte = models.CharField(max_length=40)
    tipo = models.CharField(max_length=10, choices=TipoMeta.choices, default=TipoMeta.DIAS)
    valor = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(10080)])
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "meta de um recorte"
        verbose_name_plural = "metas de recortes"
        ordering = ["criado_em", "id"]
        constraints = [models.UniqueConstraint(fields=["usuario", "recorte"],
                                               name="meta_recorte_unica")]

    def __str__(self):
        return f"{self.usuario} · {self.recorte}: {self.valor} {self.tipo}"


class Anotacao(models.Model):
    """Nota pessoal, independente de uma sessão de estudo."""

    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="anotacoes")
    id_portatil = models.CharField(max_length=100, default=uuid.uuid4, editable=False)
    titulo = models.CharField("título", max_length=200, blank=True)
    texto = models.TextField(blank=True, max_length=50_000)
    registro = models.ForeignKey(Registro, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="anotacoes")
    colecao = models.ForeignKey(Colecao, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="anotacoes")
    topicos = models.ManyToManyField(Topico, blank=True, related_name="anotacoes")
    fixada = models.BooleanField(default=False)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "anotação"
        verbose_name_plural = "anotações"
        ordering = ["-fixada", "-atualizado_em", "-id"]
        constraints = [models.UniqueConstraint(fields=["usuario", "id_portatil"],
                                               name="anotacao_id_portatil_unico")]

    def __str__(self) -> str:
        return self.titulo or "Sem título"


class Cartao(models.Model):
    """O que se aprendeu: uma pergunta, um termo, uma expressão, um trecho (ADR 0027).
    Rótulos neutros na tela, para qualquer estudo (ADR 0115)."""

    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="cartoes")
    registro = models.ForeignKey(Registro, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="cartoes", verbose_name="de onde veio")
    colecao = models.ForeignKey(Colecao, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="cartoes", verbose_name="coleção")
    # Várias linhas e Markdown leve na frente, no verso e no exemplo (ADR 0079).
    # Na tela: Frente, Resposta e Contexto (ADR 0115); os nomes das colunas ficam.
    frente = models.CharField(max_length=1000,
                              help_text="A pergunta, o termo, a expressão ou o trecho.")
    verso = models.TextField("resposta", blank=True,
                             help_text="Resposta, definição, tradução ou comentário.")
    exemplo = models.TextField("contexto", blank=True,
                               help_text="Um exemplo, uma frase de uso, uma explicação ou a fonte.")
    referencia = models.CharField("referência", max_length=100, blank=True,
                                  help_text="Página, minuto, lição…")
    chave = models.CharField(max_length=500, editable=False)
    topicos = models.ManyToManyField(Topico, blank=True, related_name="cartoes")
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    revisado_em = models.DateTimeField(null=True, blank=True, editable=False,
                                       help_text="Última vez que apareceu numa revisão.")
    caixa = models.PositiveSmallIntegerField(default=0, editable=False,
                                             help_text="Caixa de Leitner: acertos seguidos.")
    proxima_revisao = models.DateField(null=True, blank=True, editable=False,
                                       help_text="Vazio: nunca revisado.")

    class Meta:
        verbose_name = "cartão"
        verbose_name_plural = "cartões"
        ordering = ["-criado_em"]
        constraints = [models.UniqueConstraint(fields=["usuario", "chave"],
                                               name="um_cartao_por_frente")]

    def __str__(self) -> str:
        return self.frente

    def save(self, *args, **kwargs):
        self.chave = " ".join(self.frente.lower().split())[:500]
        super().save(*args, **kwargs)


class MetaAnual(models.Model):
    """"12 livros em 2027", "20 itens de qualquer tipo": conta conclusões no ano (ADR 0024)."""

    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="metas_anuais")
    ano = models.PositiveSmallIntegerField(validators=[MinValueValidator(2000),
                                                       MaxValueValidator(2100)])
    tipo = models.CharField(max_length=15, choices=TipoItem.choices, blank=True,
                            help_text="Vazio: qualquer tipo.")
    quantidade = models.PositiveIntegerField(validators=[MinValueValidator(1),
                                                         MaxValueValidator(1000)])

    class Meta:
        verbose_name = "meta anual"
        verbose_name_plural = "metas anuais"
        ordering = ["-ano", "tipo"]
        constraints = [models.UniqueConstraint(fields=["usuario", "ano", "tipo"],
                                               name="uma_meta_por_ano_e_tipo")]


class Perfil(models.Model):
    """Preferências e apresentação do usuário (o User do Django guarda login e nome)."""

    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE, related_name="perfil")
    bio = models.CharField(
        max_length=300, blank=True, help_text="Aparece no seu perfil público."
    )
    visibilidade_padrao = models.CharField(
        "visibilidade dos novos itens",
        max_length=10,
        choices=Visibilidade.choices,
        default=Visibilidade.PRIVADO,
        help_text="Vale para o que você adicionar daqui em diante. Dá para mudar item a item.",
    )
    interesses = models.CharField(
        max_length=300, blank=True, help_text="Assuntos de estudo, separados por vírgula."
    )
    # Visão escolhida por página: {"meus": "tabela", "colecao:12": "cards", ...}
    visoes = models.JSONField(default=dict, blank=True)
    ocultar_proximos_passos = models.BooleanField(default=False)
    # Social para motivar (ADR 0070): avatar desenhado pelo app, nunca foto.
    avatar = models.CharField(max_length=20, blank=True)
    cor_avatar = models.CharField(max_length=20, blank=True)
    # Quem vê a constância (ADR 0117). "Amigos" é quem você segue e te segue de volta:
    # seguir de volta vale como aceitar. Contas novas começam em amigos.
    class ConstanciaPara(models.TextChoices):
        NINGUEM = "ninguem", "Só eu"
        AMIGOS = "amigos", "Amigos"
        TODOS = "todos", "Todos com login"

    constancia_para = models.CharField(
        "quem vê minha constância", max_length=10, choices=ConstanciaPara.choices,
        default=ConstanciaPara.AMIGOS,
        help_text="Quem vê ofensiva, horas e calendário no seu perfil.")
    # Competição leve (ADR 0077): minutos de hoje e da semana, só entre amigos mútuos que
    # também compartilham. Desligado por padrão.
    compartilhar_minutos = models.BooleanField("compartilhar meus minutos", default=False)
    # Minhas publicações (ADR 0090): o autor do catálogo que é esta pessoa. Um autor só pode
    # ser de uma pessoa; apagar o autor (mesclagem no admin) só desfaz a ligação.
    autor = models.OneToOneField(Autor, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="perfil")
    # Nome privado usado nas sugestões de produção, independente da autoria pública.
    nome_autor_producao = models.CharField(max_length=200, blank=True, default="")
    # Que avisos por push a pessoa quer (ADR 0112). Valem para todos os aparelhos dela.
    avisar_cronometro = models.BooleanField("avisos do cronômetro", default=True)
    avisar_indicacoes = models.BooleanField("avisos de indicações", default=True)
    # Revisão de cartões como hábito (ADR 0131): a prática "Revisão de cartões" em que o tempo
    # das rodadas vira sessão. Criada na primeira revisão; apagar o item só desfaz a ligação.
    registro_revisao = models.ForeignKey(Registro, on_delete=models.SET_NULL, null=True,
                                         blank=True, related_name="+", editable=False)

    class Meta:
        verbose_name = "perfil"
        # Papel de moderação (ADR 0096). Fica no Perfil porque é sobre o que as pessoas
        # publicam; a fila de denúncias ainda não existe.
        permissions = [("moderar_conteudo", "Pode moderar o conteúdo público")]


@receiver(models.signals.post_save, sender=Item)
def _ligar_referencias_ao_item(sender, instance, **kwargs):
    """Um item com DOI completa as referências que já o citavam só como texto (ADR 0126)."""
    if instance.doi:
        Referencia.objects.filter(doi=instance.doi, alvo__isnull=True).exclude(
            item=instance).update(alvo=instance)


@receiver(models.signals.post_delete, sender=Item)
def _apagar_capa_do_item(sender, instance, **kwargs):
    if instance.capa:
        instance.capa.storage.delete(instance.capa.name)


class AceiteTermo(models.Model):
    """Registro de que a pessoa aceitou o termo de participação (ADR 0120).

    Um registro por versão aceita: guarda o histórico se o texto mudar. Vai junto com a conta."""

    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="aceites_termo")
    versao = models.CharField(max_length=40)
    aceito_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "aceite do termo"
        verbose_name_plural = "aceites do termo"
        ordering = ["-aceito_em"]
        constraints = [
            models.UniqueConstraint(fields=["usuario", "versao"], name="um_aceite_por_versao"),
        ]

    def __str__(self):
        return f"{self.usuario} · versão {self.versao}"


class EnvioRevisao(models.Model):
    """Um envio de tempo da revisão que já foi contado (ADR 0133).

    A fila do navegador manda cada tempo com um identificador; se o mesmo envio chegar duas
    vezes (a rede caiu antes da resposta, duas abas esvaziando a fila), conta uma vez só.
    Guarda só o identificador e a data; envios com mais de 30 dias são apagados."""

    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="+")
    chave = models.CharField(max_length=64)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "envio da revisão"
        verbose_name_plural = "envios da revisão"
        constraints = [
            models.UniqueConstraint(fields=["usuario", "chave"], name="envio_revisao_unico"),
        ]

    def __str__(self):
        return f"{self.usuario} · {self.chave}"
