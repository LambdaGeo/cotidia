"""Gera o par de chaves VAPID dos avisos do cronômetro (ADR 0093)."""

import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from django.core.management.base import BaseCommand


def _b64(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).decode().rstrip("=")


class Command(BaseCommand):
    help = "Gera as chaves VAPID dos avisos do cronômetro (cole as linhas no .env)."

    def handle(self, **_):
        chave = ec.generate_private_key(ec.SECP256R1())
        privada = chave.private_numbers().private_value.to_bytes(32, "big")
        publica = chave.public_key().public_bytes(serialization.Encoding.X962,
                                                  serialization.PublicFormat.UncompressedPoint)
        self.stdout.write(f"AT_VAPID_PUBLICA={_b64(publica)}")
        self.stdout.write(f"AT_VAPID_PRIVADA={_b64(privada)}")
        self.stdout.write("AT_VAPID_CONTATO=mailto:voce@exemplo.org  # troque pelo seu e-mail")
        self.stderr.write("Guarde a privada como a AT_CHAVE_SECRETA: trocá-la desliga os "
                          "avisos em todos os aparelhos até cada um ativar de novo.")
