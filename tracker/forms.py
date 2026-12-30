from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import (
    CategoriaVeiculo,
    Colecao,
    Entrada,
    Grau,
    MetaEstudo,
    Registro,
    Status,
    TipoItem,
    Visibilidade,
)
from .rotulos import SemDoisPontos


class CadastroForm(SemDoisPontos, UserCreationForm):
    """Cadastro com um campo de senha só: o botão de mostrar a senha substitui a confirmação
    (ADR 0080). As regras de senha do Django continuam valendo."""

    first_name = forms.CharField(label="Nome", max_length=150,
                                 help_text="Como você aparece para os amigos.")
    password2 = None

    class Meta(UserCreationForm.Meta):
        fields = ["username", "first_name"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].help_text = ("É como seus amigos te encontram (@julia). "
                                             "Letras, números e . _ -")
        self.fields["username"].label = "Usuário"
        self.fields["password1"].label = "Senha"
        self.fields["password1"].help_text = ("Pelo menos 8 caracteres. Evite senhas comuns "
                                              "ou parecidas com o usuário.")

    def validate_password_for_user(self, user, password_field_name=None):
        # sem password2: as regras de senha valem sobre o único campo
        return super().validate_password_for_user(user, password_field_name or "password1")


class AdicionarForm(SemDoisPontos, forms.Form):
    doi_ou_url = forms.CharField(
        label="DOI, ISBN ou link",
        max_length=1000,
        required=False,
        widget=forms.TextInput(
            attrs={"placeholder": "10.1234/abcd, 978-85-… ou https://...", "autofocus": True,
                   "enterkeyhint": "search"}
        ),
    )
    titulo = forms.CharField(
        label="Título",
        max_length=500,
        required=False,
        help_text="Com DOI ou ISBN, vem sozinho. Com outros links, ou sem link, é obrigatório.",
    )
    tipo = forms.ChoiceField(
        label="Tipo", choices=[("", "detectar")] + TipoItem.choices, required=False
    )
    autores = forms.CharField(
        label="Autores", required=False,
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "um por linha: Sobrenome, Nome"}),
        help_text="Com DOI ou ISBN, vêm sozinhos. Um por linha; prefira “Sobrenome, Nome”.",
    )
    # "Eu escrevi" (ADR 0090) vem como status=escrevi: a obra vai para as publicações, sem
    # registro. É uma caixa depois do status, então ganha dele quando marcada.
    status = forms.CharField(widget=forms.Select(choices=Status.choices),
                             initial=Status.QUERO_ESTUDAR)
    visibilidade = forms.ChoiceField(choices=Visibilidade.choices, initial=Visibilidade.PRIVADO)
    topicos = forms.CharField(
        label="Tópicos",
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "separados por vírgula"}),
    )
    # Marca "Produzindo" (ADR 0114): a obra que a pessoa está produzindo, em qualquer tipo.
    producao = forms.BooleanField(label="Estou produzindo", required=False)
    # Atalho Livro, "Acompanhar em": o e-book já nasce medindo em % ou posições do Kindle.
    medida = forms.ChoiceField(required=False, choices=[
        ("", "conforme o tipo"), ("percentual", "porcentagem"), ("posicoes", "posições do Kindle")])

    def clean_status(self):
        status = self.cleaned_data["status"]
        if status not in [*Status.values, "escrevi"]:
            raise forms.ValidationError("status inválido")
        return status

    def clean(self):
        d = super().clean()
        if not (d.get("doi_ou_url", "").strip() or d.get("titulo", "").strip()):
            raise forms.ValidationError("Informe um DOI, um link ou pelo menos o título.")
        return d


# Assuntos gerais, para quem chega de qualquer área (ADR 0113). A pessoa escreve os seus.
SUGESTOES_INTERESSES = [
    "inglês", "outros idiomas", "programação", "matemática", "estatística",
    "ciência de dados", "concursos", "vestibular e Enem", "leitura", "história",
    "escrita acadêmica", "música",
]


class BoasVindasForm(SemDoisPontos, forms.Form):
    doi_ou_url = forms.CharField(
        label="DOI, ISBN ou link", max_length=1000, required=False,
        widget=forms.TextInput(attrs={"placeholder": "10.1234/abcd, 978-85-… ou https://..."}),
    )
    titulo = forms.CharField(
        label="Título", max_length=500, required=False,
        help_text="Com DOI ou ISBN, vem sozinho. Sem link (um livro impresso, uma disciplina), "
        "basta o título.",
    )
    pratica = forms.BooleanField(
        label="É uma prática, sem fim nem páginas", required=False,
        help_text="Um app de idiomas como o Duolingo, conversação, exercícios.",
    )
    interesses = forms.CharField(
        label="Sobre o quê?", max_length=300, required=False,
        widget=forms.TextInput(attrs={"placeholder": "assuntos, separados por vírgula"}),
    )
    dias_por_semana = forms.TypedChoiceField(
        label="Quantos dias por semana você quer estudar?",
        choices=[(i, str(i)) for i in range(1, 8)], coerce=int, initial=4,
    )
    publico = forms.TypedChoiceField(
        label="Seus estudos aparecem no seu perfil?",
        choices=[("nao", "Não, deixo tudo privado"), ("sim", "Sim, por padrão")],
        coerce=lambda v: v == "sim", initial="nao", widget=forms.RadioSelect,
    )


class RegistroForm(SemDoisPontos, forms.ModelForm):
    avaliacao = forms.TypedChoiceField(
        label="Avaliação",
        # De 1 a 5 estrelas (ADR 0113): a opção "0" ao lado de "sem nota" confundia. Uma
        # nota 0 antiga continua aparecendo e valendo; veja __init__.
        choices=[("", "sem nota")] + [(i, "★" * i) for i in range(1, 6)],
        coerce=int,
        empty_value=None,
        required=False,
    )
    topicos_texto = forms.CharField(
        label="Tópicos",
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "separados por vírgula"}),
    )

    class Meta:
        model = Registro
        # Progresso (medida, onde estou, total) e meta do hábito têm formulários próprios
        # na aba Estudo; este formulário não os toca.
        fields = ["status", "avaliacao", "visibilidade", "notas", "iniciado_em", "concluido_em",
                  "terminar_ate", "producao"]
        widgets = {
            "notas": forms.Textarea(attrs={"rows": 4}),
            "iniciado_em": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "concluido_em": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "terminar_ate": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }
        # Prazo do item (ADR 0107, em Detalhes pela ADR 0129): a data que a pessoa quer.
        labels = {"producao": "Estou produzindo", "terminar_ate": "Quero terminar até",
                  "notas": "Notas do item"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and self.instance.avaliacao == 0:
            self.fields["avaliacao"].choices = [("", "sem nota"), (0, "0")] + [
                (i, "★" * i) for i in range(1, 6)
            ]
        if self.instance.pk:
            self.fields["topicos_texto"].initial = ", ".join(
                t.nome for t in self.instance.topicos.all()
            )


class TopicosForm(SemDoisPontos, forms.Form):
    """Só os tópicos, no topo da página do item (ADR 0056)."""
    topicos_texto = forms.CharField(
        label="Tópicos", required=False,
        widget=forms.TextInput(attrs={"placeholder": "separados por vírgula"}))

    def __init__(self, *args, registro=None, **kwargs):
        kwargs.setdefault("auto_id", "tp_%s")
        super().__init__(*args, **kwargs)
        if registro is not None:
            self.fields["topicos_texto"].initial = ", ".join(
                t.nome for t in registro.topicos.all())


class ColecaoForm(SemDoisPontos, forms.ModelForm):
    class Meta:
        model = Colecao
        fields = ["nome", "visibilidade", "descricao"]
        widgets = {"descricao": forms.Textarea(attrs={"rows": 3})}
        help_texts = {
            "visibilidade": "Numa coleção pública, os outros só veem os itens que você "
            "registrou como públicos.",
        }


class EntradaForm(SemDoisPontos, forms.ModelForm):
    class Meta:
        model = Entrada
        fields = ["secao", "nota"]
        widgets = {"nota": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Só as seções desta coleção podem ser escolhidas.
        self.fields["secao"].queryset = self.instance.colecao.secoes.all()
        self.fields["secao"].empty_label = "sem seção"


class SessaoForm(SemDoisPontos, forms.Form):
    minutos = forms.IntegerField(min_value=1, max_value=720,
                                 widget=forms.NumberInput(attrs={"placeholder": "min"}))
    data = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    nota = forms.CharField(
        required=False,
        max_length=500,
        widget=forms.TextInput(attrs={"placeholder": "o que estudou (opcional)"}),
    )
    posicao = forms.IntegerField(required=False, min_value=0)


class MetaAnualForm(SemDoisPontos, forms.Form):
    ano = forms.IntegerField(min_value=2000, max_value=2100)
    quantidade = forms.IntegerField(min_value=1, max_value=1000)
    tipo = forms.ChoiceField(choices=[("", "itens de qualquer tipo")] + list(TipoItem.choices),
                             required=False)


class MetaForm(SemDoisPontos, forms.ModelForm):
    class Meta:
        model = MetaEstudo
        fields = ["valor", "tipo"]
        labels = {"valor": "Meta", "tipo": ""}


class ItemForm(SemDoisPontos, forms.Form):
    """Dados do item no catálogo (ADR 0021). Autores e "onde" são escolhidos das
    tabelas compartilhadas; um nome novo cria o registro."""

    titulo = forms.CharField(label="Título", max_length=500)
    tipo = forms.ChoiceField(choices=TipoItem.choices)
    grau = forms.ChoiceField(choices=Grau.choices, required=False,
                             help_text="Define tese (phdthesis) ou dissertação (mastersthesis) "
                                       "no BibTeX.")
    autores = forms.CharField(
        label="Autores", required=False,
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "um por linha: Sobrenome, Nome"}),
        help_text="Um por linha. Prefira “Sobrenome, Nome” (ex.: Câmara, Gilberto).",
    )
    ano = forms.IntegerField(required=False, min_value=1000, max_value=2100)
    onde = forms.CharField(label="Onde", max_length=300, required=False)
    onde_categoria = forms.ChoiceField(label="Categoria", choices=CategoriaVeiculo.choices,
                                       required=False)
    editora = forms.CharField(max_length=300, required=False)
    titulo_obra = forms.CharField(label="Livro ou anais", max_length=500, required=False)
    volume = forms.CharField(max_length=30, required=False)
    numero = forms.CharField(label="Número", max_length=30, required=False)
    paginas = forms.CharField(label="Páginas", max_length=30, required=False,
                              widget=forms.TextInput(attrs={"placeholder": "ex.: 101-120"}))
    edicao = forms.CharField(label="Edição", max_length=30, required=False)
    isbn = forms.CharField(label="ISBN", max_length=20, required=False)
    paginas_total = forms.IntegerField(label="Número de páginas", required=False, min_value=1,
                                       max_value=100_000,
                                       help_text="Sugere o total para quem registrar o livro.")
    doi = forms.CharField(
        label="DOI", max_length=200, required=False,
        widget=forms.TextInput(attrs={"placeholder": "10.1234/abcd ou https://doi.org/…"}),
        help_text="Para a obra que ganhou DOI depois de cadastrada, como um artigo que você "
                  "terminou e publicou.",
    )
    url = forms.URLField(label="URL", max_length=1000, required=False, assume_scheme="https")



class ContaForm(SemDoisPontos, forms.Form):
    nome = forms.CharField(max_length=300)
    interesses = forms.CharField(
        max_length=300, required=False,
        help_text="Assuntos de estudo, separados por vírgula. Aparecem no seu perfil.",
    )
    bio = forms.CharField(
        max_length=300, required=False, widget=forms.Textarea(attrs={"rows": 2}),
        help_text="Aparece no seu perfil público. Ex.: área de pesquisa, instituição.",
    )
    # Avatar e constância (ADR 0070); só aparecem com o social ligado.
    avatar = forms.CharField(max_length=20, required=False)
    cor_avatar = forms.CharField(max_length=20, required=False)
    constancia_para = forms.ChoiceField(
        label="Quem vê minha constância e meus números no perfil", required=False,
        choices=[("ninguem", "Só eu"),
                 ("amigos", "Amigos"),
                 ("todos", "Todos com login")],
        help_text="Semanas seguidas, horas no ano, calendário e quantos itens em andamento e "
        "concluídos. Amigos são quem você segue e segue você de volta; para aceitar alguém, "
        "siga a pessoa de volta. Itens privados "
        "contam só como número; anotações e cartões nunca aparecem.")
    compartilhar_minutos = forms.BooleanField(
        label="Comparar minutos com amigos", required=False,
        help_text="Quem você segue e segue você de volta, e também liga esta opção, vê "
        "quanto você estudou hoje e na semana, e vocês se comparam no perfil. Só o total "
        "do dia: minutos de cada item, anotações e cartões nunca aparecem.")
    visibilidade_padrao = forms.ChoiceField(
        label="Visibilidade dos novos itens",
        choices=Visibilidade.choices,
        help_text="Vale para o que você adicionar daqui em diante. Itens já cadastrados "
        "não mudam; dá para ajustar item a item.",
    )


class CartaoForm(SemDoisPontos, forms.Form):
    frente = forms.CharField(
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 2,
                                     "placeholder": "ex.: o que é fotossíntese?"}),
        help_text="A pergunta, o termo, a expressão ou o trecho. Aceita **negrito**, "
        "*itálico* e listas, como a resposta e o contexto.")
    verso = forms.CharField(
        label="Resposta", required=False,
        widget=forms.Textarea(attrs={
            "rows": 2, "placeholder": "ex.: a planta transforma luz em energia química"}))
    exemplo = forms.CharField(
        label="Contexto", required=False,
        help_text="Opcional: um exemplo, uma frase de uso, uma explicação ou a fonte.",
        widget=forms.Textarea(attrs={
            "rows": 2, "placeholder": "ex.: acontece nos cloroplastos das folhas"}))
    registro = forms.TypedChoiceField(label="De onde veio", required=False, coerce=int,
                                      empty_value=None)
    colecao = forms.TypedChoiceField(label="Coleção (opcional)", required=False, coerce=int,
                                     empty_value=None)
    referencia = forms.CharField(label="Referência", max_length=100, required=False,
                                 widget=forms.TextInput(attrs={"placeholder": "página, lição…"}))
    topicos_texto = forms.CharField(label="Tópicos", required=False,
                                    widget=forms.TextInput(attrs={"placeholder": "ex.: inglês"}))

    def __init__(self, *args, usuario=None, **kwargs):
        # ids próprios: na página do item, este formulário convive com o do registro
        kwargs.setdefault("auto_id", "cartao_%s")
        super().__init__(*args, **kwargs)
        opcoes = [("", "—")]
        if usuario is not None:
            from .revisao import registro_da_revisao

            # A "Revisão de cartões" (ADR 0131) não é fonte de cartão.
            revisao = registro_da_revisao(usuario)
            opcoes += [(r.id, r.item.titulo[:80]) for r in
                       usuario.registros.select_related("item").order_by("item__titulo")
                       if revisao is None or r.id != revisao.id]
        self.fields["registro"].choices = opcoes
        self.fields["colecao"].choices = [("", "—")] + (
            list(usuario.colecoes.order_by("nome", "id").values_list("id", "nome"))
            if usuario is not None else [])
