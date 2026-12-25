"""Limite do tamanho de um arquivo enviado (avaliação de segurança de 25/12/2026).

O Django grava o arquivo inteiro num arquivo temporário antes de a view conferir o tamanho:
um envio de 1 GB para a importação ia todo para o disco e só depois era recusado. Este
handler para de ler assim que o envio passa de AT_ENVIO_MAXIMO_MB (10 MB por padrão) e marca
o pedido, para a view dizer "o arquivo passa de 5 MB" em vez de "escolha um arquivo"."""

from django.conf import settings
from django.core.files.uploadhandler import FileUploadHandler, StopUpload


def limite() -> int:
    return int(getattr(settings, "ENVIO_MAXIMO_MB", 10)) * 1024 * 1024


class LimiteDeEnvio(FileUploadHandler):
    """Fica na frente dos handlers do Django: conta os bytes e corta o envio grande demais."""

    def handle_raw_input(self, input_data, META, content_length, boundary, encoding=None):
        # O tamanho que o navegador anuncia: grande demais, o arquivo é cortado no primeiro
        # pedaço (os campos antes dele, como o token CSRF, já foram lidos).
        self.lidos = limite() + 1 if content_length and content_length > limite() else 0

    def _cortar(self):
        if self.request is not None:
            self.request.envio_grande_demais = True
        # connection_reset: não lê o resto do corpo (ler seria gravar de novo o que se evita).
        raise StopUpload(connection_reset=True)

    def receive_data_chunk(self, raw_data, start):
        self.lidos += len(raw_data)
        if self.lidos > limite():
            self._cortar()
        return raw_data  # o próximo handler guarda o pedaço

    def file_complete(self, file_size):
        return None  # quem guarda o arquivo é o handler seguinte


def grande_demais(request) -> bool:
    return bool(getattr(request, "envio_grande_demais", False))
