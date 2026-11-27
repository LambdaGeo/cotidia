"""Modelo de dados.

Decisão central: Item é o catálogo, compartilhado por todos; Registro é a relação
pessoal de um usuário com um item (status, notas, avaliação, visibilidade).
O usuário é o User padrão do Django.
"""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

Usuario = settings.AUTH_USER_MODEL


class TipoItem(models.TextChoices):
    ARTIGO = "artigo", "Artigo"
    LIVRO = "livro", "Livro"
    CURSO = "curso", "Curso"
    VIDEO = "video", "Vídeo"
    OUTRO = "outro", "Outro"


class Status(models.TextChoices):
    QUERO_ESTUDAR = "quero_estudar", "Quero estudar"
    ESTUDANDO = "estudando", "Estudando"
    CONCLUIDO = "concluido", "Concluído"


class Visibilidade(models.TextChoices):
    PRIVADO = "privado", "Privado"
    PUBLICO = "publico", "Público"


class Item(models.Model):
    tipo = models.CharField(max_length=10, choices=TipoItem.choices, default=TipoItem.OUTRO)
    titulo = models.CharField("título", max_length=500)
    autores = models.CharField(max_length=1000, blank=True)
    ano = models.PositiveSmallIntegerField(null=True, blank=True)
    doi = models.CharField("DOI", max_length=200, unique=True, null=True, blank=True)
    url = models.URLField("URL", max_length=1000, blank=True)
    criado_por = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="itens_criados")
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "item"
        verbose_name_plural = "itens"
        ordering = ["titulo"]

    def __str__(self) -> str:
        return self.titulo


class Topico(models.Model):
    nome = models.CharField(max_length=80, unique=True)

    class Meta:
        verbose_name = "tópico"
        ordering = ["nome"]

    def __str__(self) -> str:
        return self.nome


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
    def publico(self) -> bool:
        return self.visibilidade == Visibilidade.PUBLICO


class Seguir(models.Model):
    seguidor = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="seguindo")
    seguido = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="seguidores")
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["seguidor", "seguido"], name="seguir_uma_vez"),
            models.CheckConstraint(
                condition=~models.Q(seguidor=models.F("seguido")), name="nao_segue_a_si"
            ),
        ]


class TokenPessoal(models.Model):
    """Token para o servidor MCP. Guardamos só o hash; o valor aparece uma vez."""

    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="tokens")
    nome = models.CharField(max_length=80)
    token_hash = models.CharField(max_length=64, unique=True)
    revogado = models.BooleanField(default=False)
    criado_em = models.DateTimeField(auto_now_add=True)
    usado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "token pessoal"
        verbose_name_plural = "tokens pessoais"
        ordering = ["-criado_em"]
