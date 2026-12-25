# PyInstaller: gera o app desktop (ADR 0022).
#   pyinstaller desktop/academic-tracker.spec
# Windows e Linux: um executável único. macOS: Academic Tracker.app.
import re
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = [], [], []
for pacote in (
    "django", "config", "tracker", "desktop", "markdown_it", "mdit_py_plugins",
    "nh3", "whitenoise", "uvicorn", "argon2", "httpx", "anyio",
    *(["webview"] if sys.platform in ("win32", "darwin") else []),
):
    try:
        d, b, h = collect_all(pacote)
    except Exception:  # pywebview é opcional (no Linux, abre o navegador)
        continue
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    ["../academic_tracker_desktop.py"],
    pathex=[".."],
    datas=datas,
    binaries=binaries,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "pytest", "IPython"],
)
pyz = PYZ(a.pure)
# A versão vem de tracker/__init__.py, a mesma do pyproject (docs/release.md).
_init = (Path(SPECPATH).parent / "tracker" / "__init__.py").read_text(encoding="utf-8")
versao = re.search(r'__version__ = "([^"]+)"', _init).group(1)
nome = "Academic Tracker" if sys.platform == "darwin" else "academic-tracker"
janela = sys.platform in ("win32", "darwin")  # no Linux, o terminal mostra a porta

if sys.platform == "darwin":
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name=nome, console=False)
    coll = COLLECT(exe, a.binaries, a.datas, name=nome)
    app = BUNDLE(coll, name=f"{nome}.app", bundle_identifier="br.ufma.lambdageo.academictracker",
                 info_plist={"NSHighResolutionCapable": True,
                             "CFBundleShortVersionString": versao, "CFBundleVersion": versao})
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name=nome, console=not janela)
