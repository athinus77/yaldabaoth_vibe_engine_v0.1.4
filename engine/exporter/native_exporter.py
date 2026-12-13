"""Cross-Platform Windows & Linux Native Exporter (PyWebView Shell + PyInstaller + GitHub Actions CI)."""
from __future__ import annotations

import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

from .web_game_exporter import export_web_game


_NATIVE_LAUNCHER_PY = '''"""Lightweight Cross-Platform Desktop Shell for Vibe Engine v7.0 HTML5 Kernel."""
from __future__ import annotations
import http.server
import socketserver
import threading
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
HTML_FILE = HERE / "game.html"


def main() -> None:
    try:
        import webview  # optional pywebview (WebView2 on Windows, WebKitGTK on Linux)
        webview.create_window("Vibe Engine v7.0", HTML_FILE.as_uri(), width=1280, height=720)
        webview.start()
        return
    except Exception:
        pass

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(HERE), **kwargs)
        def log_message(self, format, *args):
            pass

    with socketserver.TCPServer(("127.0.0.1", 0), QuietHandler) as httpd:
        port = httpd.server_address[1]
        url = f"http://127.0.0.1:{port}/game.html"
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
        print(f"[Vibe Engine] Serving at {url} (Ctrl+C to quit)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
'''

_PYINSTALLER_SPEC = '''# -*- mode: python ; coding: utf-8 -*-
a = Analysis(
    ['native_launcher.py'],
    pathex=[],
    binaries=[],
    datas=[('game.html', '.')],
    hiddenimports=['webview'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='vibe_game',
    debug=False,
    strip=False,
    upx=True,
    console=False,
)
'''

_BUILD_WINDOWS_PS1 = '''$ErrorActionPreference = "Stop"
python -m pip install --upgrade pip pyinstaller pywebview
pyinstaller --noconfirm game.spec
Write-Host "[done] Windows executable generated in dist\\vibe_game.exe"
'''

_BUILD_LINUX_SH = '''#!/usr/bin/env bash
set -euo pipefail
python3 -m pip install --upgrade pip pyinstaller
pyinstaller --noconfirm game.spec
echo "[done] Linux executable generated in dist/vibe_game"
'''

_RUN_LINUX_SH = '''#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
python3 "$HERE/native_launcher.py"
'''

_GH_ACTIONS_YML = '''name: Build Vibe Engine v7 Cross-Platform Release

on:
  workflow_dispatch:
  push:
    branches: [ main ]

jobs:
  build-windows:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Install packager
        run: pip install pyinstaller pywebview
      - name: Build Windows .exe
        run: pyinstaller --noconfirm game.spec
      - uses: actions/upload-artifact@v4
        with:
          name: vibe-game-windows
          path: dist/vibe_game.exe

  build-linux:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Install packager
        run: pip install pyinstaller
      - name: Build Linux ELF
        run: pyinstaller --noconfirm game.spec
      - uses: actions/upload-artifact@v4
        with:
          name: vibe-game-linux
          path: dist/vibe_game
'''


def export_native_bundle(
    game_or_scene_path: str | Path,
    target: str = "all",  # windows | linux | all
    output_dir: str | Path = "out/release_bundle",
    run_pyinstaller: bool = False,
) -> Path:
    """
    Generate self-contained HTML5 kernel + Windows/Linux native build scripts,
    PyInstaller spec, and GitHub Actions dual-platform release workflow.
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # 1. Single-file HTML5 3D WebGL2 kernel
    html_path = out / "game.html"
    export_web_game(game_or_scene_path, html_path, runtime_mode="inline")

    # 2. Native launcher & PyInstaller spec
    (out / "native_launcher.py").write_text(_NATIVE_LAUNCHER_PY, encoding="utf-8")
    (out / "game.spec").write_text(_PYINSTALLER_SPEC, encoding="utf-8")

    t = target.lower().strip()
    if t in ("windows", "all"):
        (out / "build_windows.ps1").write_text(_BUILD_WINDOWS_PS1, encoding="utf-8")
    if t in ("linux", "all"):
        sh = out / "build_linux.sh"
        sh.write_text(_BUILD_LINUX_SH, encoding="utf-8")
        run_sh = out / "run_linux.sh"
        run_sh.write_text(_RUN_LINUX_SH, encoding="utf-8")

    wf_dir = out / ".github" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / "build_release.yml").write_text(_GH_ACTIONS_YML, encoding="utf-8")

    # Optional release archives for cloud distribution
    if t in ("windows", "all"):
        with zipfile.ZipFile(out / "vibe_game_windows_bundle.zip", "w", zipfile.ZIP_DEFLATED) as zf:
            for fn in ("game.html", "native_launcher.py", "game.spec", "build_windows.ps1"):
                zf.write(out / fn, arcname=fn)
    if t in ("linux", "all"):
        with tarfile.open(out / "vibe_game_linux_bundle.tar.gz", "w:gz") as tf:
            for fn in ("game.html", "native_launcher.py", "game.spec", "build_linux.sh", "run_linux.sh"):
                tf.add(out / fn, arcname=fn)

    if run_pyinstaller and shutil.which("pyinstaller"):
        subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "game.spec"], cwd=str(out), check=True)

    return out
