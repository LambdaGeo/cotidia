"""Lançador do Cotidia desktop (ADRs 0022 e 0023).

    python -m desktop            abre o app (janela própria ou navegador)
    python -m desktop --verificar  sobe, confere que responde e sai (usado no CI)

Ordem: configuração → trava → puxar a cópia da pasta sincronizada → Django →
servidor em 127.0.0.1 → tarefas em segundo plano → janela. Ao fechar: envia a cópia,
libera a trava e encerra o servidor."""

from __future__ import annotations

import argparse
import os
import secrets
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

# No executável (PyInstaller), o código fica numa pasta temporária: o Django precisa
# achar config/ e tracker/ ali.
if getattr(sys, "frozen", False):
    sys.path.insert(0, getattr(sys, "_MEIPASS", str(Path(sys.executable).parent)))

import logging  # noqa: E402
import warnings  # noqa: E402

from tracker import desktop  # noqa: E402  (não importa o Django)

# Avisos que só fazem sentido em desenvolvimento.
warnings.filterwarnings("ignore", message="No directory at")
warnings.filterwarnings("ignore", message="StreamingHttpResponse must consume")
logging.getLogger("django.request").setLevel(logging.ERROR)


def porta_livre(preferida: int) -> int:
    for porta in (preferida, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", porta))
            except OSError:
                continue
            return s.getsockname()[1]
    raise RuntimeError("nenhuma porta livre")


def perguntar_trava(outra: desktop.OutraMaquina, com_janela: bool) -> bool:
    """True se a pessoa quer abrir mesmo assim."""
    msg = (f"O Cotidia parece estar aberto em “{outra.maquina}” "
           f"(desde {outra.desde[:16].replace('T', ' ')} UTC).\n\n"
           "Abrir aqui ao mesmo tempo pode gerar versões em conflito. Feche lá primeiro. "
           "Se aquele computador travou ou foi desligado sem fechar o app, "
           "pode abrir mesmo assim.")
    if com_janela:
        try:
            import webview

            resposta = {"abrir": False}

            class Api:
                def abrir(self):
                    resposta["abrir"] = True
                    janela.destroy()

                def sair(self):
                    janela.destroy()

            html = (
                "<body style='font-family:sans-serif;margin:2rem;line-height:1.5'>"
                "<h2>Já está aberto em outro lugar</h2><p style='white-space:pre-line'>"
                + msg.replace("<", "&lt;") +
                "</p><button onclick='pywebview.api.sair()'>Sair</button> "
                "<button onclick='pywebview.api.abrir()'>Abrir mesmo assim</button></body>")
            janela = webview.create_window("Cotidia", html=html, js_api=Api(),
                                           width=560, height=380)
            webview.start()
            return resposta["abrir"]
        except ImportError:
            pass
    print(msg, file=sys.stderr)
    print("Use --forcar para abrir mesmo assim.", file=sys.stderr)
    return False


def preparar_django(local: Path, segredo: str) -> None:
    os.environ.update({
        "AT_MODO": "desktop",
        "AT_DEBUG": "0",
        "AT_HTTPS": "0",
        "AT_HOSTS": "127.0.0.1,localhost",
        "AT_BANCO": str(local / "trabalho.db"),
        "AT_CHAVE_SECRETA": desktop.chave_secreta(local),
        "AT_SEGREDO_JANELA": segredo,
        "DJANGO_SETTINGS_MODULE": "config.settings",
    })
    import django
    from django.core.management import call_command

    django.setup()
    call_command("migrate", interactive=False, verbosity=0)


def _saida_para_arquivo(local: Path) -> None:
    """No executável com janela (Windows, macOS) não há terminal: stdout e stderr são
    None. Manda tudo para um log na pasta local, útil para diagnosticar problemas."""
    if sys.stdout is None or sys.stderr is None:
        log = open(local / "academic-tracker.log", "a", encoding="utf-8", buffering=1)  # noqa: SIM115
        sys.stdout = sys.stdout or log
        sys.stderr = sys.stderr or log


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="academic-tracker")
    p.add_argument("--forcar", action="store_true", help="abrir mesmo com a trava de outra máquina")
    p.add_argument("--sem-janela", action="store_true", help="usar o navegador padrão")
    p.add_argument("--verificar", action="store_true", help="subir, testar e sair (CI)")
    args = p.parse_args(argv)

    local = desktop.pasta_local()
    _saida_para_arquivo(local)
    config = desktop.Config.carregar(local)
    primeira = not (local / "config.json").exists()
    if primeira:
        config.salvar(local)

    try:
        import webview  # noqa: F401
        com_janela = not (args.sem_janela or args.verificar)
    except ImportError:
        com_janela = False

    estado = desktop.Estado(local=local, config=config)
    if config.existe_sincronizada:
        pasta = Path(config.pasta_sincronizada)
        estado.trava = desktop.Trava(pasta)
        outra = estado.trava.adquirir(forcar=args.forcar)
        if outra and not perguntar_trava(outra, com_janela):
            return 2
        if outra:
            estado.trava.adquirir(forcar=True)
        estado.sincronizador = desktop.Sincronizador(local, pasta)
        estado.sincronizador.puxar()
        estado.avisos.extend(estado.sincronizador.avisos)
    elif config.pasta_sincronizada:
        estado.avisos.append(f"A pasta sincronizada {config.pasta_sincronizada} não foi "
                             "encontrada (o Drive está conectado?). Os dados ficam só neste "
                             "computador até ela voltar.")

    porta = porta_livre(config.porta)
    estado.porta = porta
    if porta != config.porta:
        estado.avisos.append(f"A porta {config.porta} estava ocupada; o app está usando a "
                             f"{porta}.")
    segredo = secrets.token_urlsafe(32)
    preparar_django(local, segredo)

    import uvicorn

    from config.asgi import application
    from tracker.acesso_local import CAMINHO_ENTRAR, usuario_local

    usuario = usuario_local()
    desktop.ESTADO = estado
    servidor = uvicorn.Server(uvicorn.Config(
        application, host="127.0.0.1", port=porta, log_level="warning", lifespan="on"))
    fio_servidor = threading.Thread(target=servidor.run, name="servidor", daemon=True)
    fio_servidor.start()
    for _ in range(200):
        if servidor.started:
            break
        time.sleep(0.05)
    tarefas = desktop.Tarefas(estado, usuario.id)
    tarefas.start()

    proximo = "/desktop/configuracoes/?primeira=1" if primeira else "/"
    url = (f"http://127.0.0.1:{porta}{CAMINHO_ENTRAR}?"
           + urllib.parse.urlencode({"s": segredo, "proximo": proximo}))
    fechado = threading.Event()

    def encerrar():
        # Dá tempo de a página "Até logo" chegar antes de parar o servidor.
        threading.Timer(0.8, fechado.set).start()

    estado.encerrar = encerrar
    codigo = 0
    try:
        if args.verificar:
            codigo = verificar(url, porta)
        elif com_janela:
            import webview

            class Api:
                def escolher_pasta(self):
                    escolha = janela.create_file_dialog(webview.FOLDER_DIALOG)
                    return escolha[0] if escolha else ""

            janela = webview.create_window("Cotidia", url, js_api=Api(),
                                           width=1180, height=820, min_size=(420, 500))
            threading.Thread(target=lambda: (fechado.wait(), janela.destroy()),
                             daemon=True).start()
            try:
                webview.start()
            except Exception as erro:  # noqa: BLE001 - sem GTK/Qt/WebView2: usa o navegador
                print(f"janela indisponível ({erro}); abrindo no navegador", file=sys.stderr)
                com_janela = False
        if not com_janela and not args.verificar:
            webbrowser.open(url)
            print(f"Cotidia aberto no navegador (porta {porta}).\n"
                  f"Se o navegador não abriu, acesse:\n  {url}\n"
                  "Para fechar, use “Encerrar” no menu ou Ctrl+C aqui.", flush=True)
            fechado.wait()
    except KeyboardInterrupt:
        pass
    finally:
        tarefas.parar()
        servidor.should_exit = True
        fio_servidor.join(timeout=5)
    return codigo


def verificar(url: str, porta: int) -> int:
    """Entra pela URL da janela e confere páginas e estáticos."""
    import http.cookiejar

    jarra = http.cookiejar.CookieJar()
    abrir = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jarra)).open
    base = f"http://127.0.0.1:{porta}"
    try:
        for caminho in (url, base + "/meus/", base + "/colecoes/", base + "/conta/exportar/",
                        base + "/desktop/configuracoes/", base + "/static/admin/css/base.css",
                        # Os estáticos do próprio app (CSS, fila.js) também precisam vir no pacote.
                        base + "/static/tracker/cotidia.css", base + "/static/tracker/fila.js"):
            with abrir(caminho, timeout=10) as r:
                if r.status != 200:
                    raise RuntimeError(f"{caminho}: {r.status}")
        try:
            # Só http://127.0.0.1, montado aqui.
            urllib.request.urlopen(base + "/meus/", timeout=10)  # noqa: S310  # nosec B310
            raise RuntimeError("acesso sem o segredo deveria ser recusado")
        except urllib.error.HTTPError as e:
            if e.code != 403:
                raise
    except Exception as erro:  # noqa: BLE001
        print(f"verificação falhou: {erro}", file=sys.stderr)
        return 1
    print("verificação ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
