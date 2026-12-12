"""Rótulos dos campos sem os dois-pontos que o Django põe por padrão (ADR 0113).

A tela de entrar já escrevia "Usuário" e "Senha" sem dois-pontos; o resto dos formulários
mostrava "Status:", "Notas:". Todo formulário do app herda de SemDoisPontos primeiro.
"""


class SemDoisPontos:
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)
