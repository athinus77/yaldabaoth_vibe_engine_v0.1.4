#!/usr/bin/env python3
"""
Windows Standalone Interactive .EXE Builder Kit Generator.

Produces a self-contained folder (or ZIP) containing:
  - viewer_app.py: Native desktop 3D inspector launcher (uses pywebview for a
    frameless native Windows window if installed, with automatic zero-dependency
    fallback to a local loopback server + Edge/Chrome --app desktop window).
  - model_viewer.html: Embedded 100% offline interactive WebGL 3D model.
  - build_windows_exe.bat: One-click Windows PyInstaller packager that outputs
    a single standalone `<slug>_3d_viewer.exe` (--onefile --noconsole).
  - README_WINDOWS_EXE.txt: Clear instructions in Simplified Chinese.

Note: Native Windows PE (.exe) compilation must run on Windows (or with
PyInstaller/MinGW-w64); this generator never fakes an .exe by renaming scripts.
"""
from pathlib import Path
import shutil


_VIEWER_APP_PY = r'''#!/usr/bin/env python3
"""
Standalone Desktop 3D Model Inspector Launcher (Windows / macOS / Linux).
Designed to be packaged into a single-file Windows .EXE via PyInstaller.
"""
import http.server
import os
import shutil
import socketserver
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path


def _resource_path(filename: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / filename


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def _start_local_server(directory: Path):
    handler = lambda *a, **kw: _QuietHandler(*a, directory=str(directory), **kw)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def main():
    html_file = _resource_path("model_viewer.html")
    if not html_file.exists():
        raise FileNotFoundError(f"Embedded viewer not found: {html_file}")

    # Prefer native frameless desktop window via pywebview if available
    try:
        import webview  # type: ignore
        webview.create_window(
            "__WINDOW_TITLE__",
            html_file.as_uri(),
            width=1280,
            height=800,
            background_color="#070912",
        )
        webview.start()
        return
    except Exception:
        pass

    # Zero-dependency fallback: launch Edge/Chrome in standalone desktop --app mode
    httpd, port = _start_local_server(html_file.parent)
    url = f"http://127.0.0.1:{port}/{html_file.name}"

    app_browsers = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        shutil.which("msedge") or "",
        shutil.which("chrome") or "",
        shutil.which("google-chrome") or "",
    ]
    launched = False
    for exe in app_browsers:
        if exe and os.path.exists(exe):
            proc = subprocess.Popen([exe, f"--app={url}", "--window-size=1280,800"])
            launched = True
            try:
                proc.wait()
            except KeyboardInterrupt:
                pass
            break

    if not launched:
        webbrowser.open(url)
        try:
            input("3D 检视器已在浏览器打开，按回车键退出...")
        except EOFError:
            pass
    httpd.shutdown()


if __name__ == "__main__":
    main()
'''


_BUILD_BAT = r'''@echo off
chcp 65001 >nul
echo ============================================================
echo   Vibe 3D 交互检视器 — Windows 独立 .EXE 一键打包工具
echo ============================================================
echo.
where python >nul 2>nul
if errorlevel 1 (
    echo [错误] 未检测到 Python，请先安装 Python 3.10+ 并勾选 Add to PATH。
    pause
    exit /b 1
)

echo [1/3] 检查并安装 PyInstaller 与原生窗口组件 pywebview...
python -m pip install --upgrade pyinstaller pywebview

echo.
echo [2/3] 正在打包独立单文件可执行程序 __EXE_NAME__.exe ...
python -m PyInstaller --noconfirm --onefile --windowed ^
    --name "__EXE_NAME__" ^
    --add-data "model_viewer.html;." ^
    viewer_app.py

echo.
if exist "dist\__EXE_NAME__.exe" (
    echo [3/3] 打包成功！输出路径：dist\__EXE_NAME__.exe
    echo 双击即可直接启动 3D 交互检视窗口，无需浏览器或联网。
) else (
    echo [失败] 打包过程出现错误，请检查上方日志。
)
pause
'''


_README_TXT = """============================================================
  __WINDOW_TITLE__ — Windows 独立 .EXE 打包说明
============================================================

本目录包含可直接打包为 Windows 单文件可执行程序（.exe）的完整工程：
  1. viewer_app.py        — 桌面原生窗口启动器（优先使用 pywebview 原生无边框窗口，
                            未安装时自动回退至 Edge/Chrome 独立桌面应用窗口模式）
  2. model_viewer.html    — 已内嵌完整 3D 模型数据的离线 WebGL 交互检视器
  3. build_windows_exe.bat — Windows 一键打包脚本（自动调用 PyInstaller 生成单文件 .exe）

使用方法（在 Windows 电脑上）：
  步骤 1：双击运行 `build_windows_exe.bat`
  步骤 2：等待约 20~40 秒，即可在 `dist\\__EXE_NAME__.exe` 获得独立可运行的 .exe 文件。

也可以不打包直接运行：
  在当前目录执行 `python viewer_app.py` 即可弹出 3D 检视窗口。
"""


def export_windows_exe_kit(
    html_viewer_path: str,
    out_dir: str,
    exe_name: str = "vibe_3d_viewer",
    window_title: str = "Vibe 3D 交互检视器",
) -> dict:
    """
    Create a self-contained Windows .EXE build kit around an exported interactive HTML viewer.
    """
    kit_dir = Path(out_dir)
    kit_dir.mkdir(parents=True, exist_ok=True)

    src_html = Path(html_viewer_path)
    dst_html = kit_dir / "model_viewer.html"
    shutil.copy2(src_html, dst_html)

    app_py = kit_dir / "viewer_app.py"
    app_py.write_text(_VIEWER_APP_PY.replace("__WINDOW_TITLE__", window_title), encoding="utf-8")

    bat = kit_dir / "build_windows_exe.bat"
    bat.write_text(_BUILD_BAT.replace("__EXE_NAME__", exe_name), encoding="utf-8")

    readme = kit_dir / "README_WINDOWS_EXE.txt"
    readme.write_text(
        _README_TXT.replace("__WINDOW_TITLE__", window_title).replace("__EXE_NAME__", exe_name),
        encoding="utf-8",
    )

    return {
        "kit_dir": str(kit_dir),
        "exe_name": f"{exe_name}.exe",
        "files": [dst_html.name, app_py.name, bat.name, readme.name],
    }
