"""Dados inventados. Rodar com: python manage.py shell < scripts/teste-de-invasao/semear.py

Ana tem de tudo um pouco, privado e marcado com SEGREDO; Bob faz o papel do colega curioso."""
import datetime as dt
import json
import os
import tempfile

from django.contrib.auth import get_user_model

from tracker import colecoes, termo
from tracker.models import AceiteTermo, Cartao, Item, MetaRecorte, Registro, Sessao

U = get_user_model()
SENHA = "Senha-de-teste-forte-123"
U.objects.create_superuser("chefe", "", SENHA)
ana = U.objects.create_user("ana", password=SENHA, first_name="Ana")
bob = U.objects.create_user("bob", password=SENHA, first_name="Bob")
for u in (ana, bob):
    AceiteTermo.objects.create(usuario=u, versao=termo.versao_atual())
it = Item.objects.create(titulo="Livro privado da Ana", tipo="livro")
rp = Registro.objects.create(usuario=ana, item=it, notas="SEGREDO-NOTA-PRIVADA",
                             visibilidade="privado")
it2 = Item.objects.create(titulo="Livro público da Ana", tipo="livro")
rpub = Registro.objects.create(usuario=ana, item=it2, notas="SEGREDO-NOTA-DO-PUBLICO",
                               visibilidade="publico")
cpriv = colecoes.criar_colecao(ana, "SEGREDO-COLECAO-PRIVADA")
colecoes.adicionar_a_colecao(ana, cpriv.id, rp.id)
cpub = colecoes.criar_colecao(ana, "Coleção pública da Ana", visibilidade="publico")
colecoes.adicionar_a_colecao(ana, cpub.id, rpub.id)
colecoes.adicionar_a_colecao(ana, cpub.id, rp.id)
Sessao.objects.create(usuario=ana, registro=rp, data=dt.date.today(), minutos=40,
                      nota="SEGREDO-SESSAO")
Cartao.objects.create(usuario=ana, registro=rp, frente="SEGREDO-CARTAO", verso="x")
MetaRecorte.objects.create(usuario=ana, recorte="tipo:livro", valor=3)
itb = Item.objects.create(titulo="Livro do Bob", tipo="livro")
Registro.objects.create(usuario=bob, item=itb, visibilidade="privado")
pasta = os.environ.get("TI_DIR", os.path.join(tempfile.gettempdir(), "cotidia-teste-de-invasao"))
destino = os.path.join(pasta, "ids.json")
with open(destino, "w") as f:
    json.dump({"rp": rp.id, "rpub": rpub.id, "it": it.id, "it2": it2.id, "cpriv": cpriv.id,
               "cpub": cpub.id, "ana": ana.id, "bob": bob.id}, f)
print("dados inventados prontos:", destino)
