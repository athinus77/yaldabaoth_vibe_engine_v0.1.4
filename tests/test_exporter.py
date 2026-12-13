"""Phase 7 tests: Cross-Platform WebGL2 HTML5 & Windows/Linux Native Exporter (Zero-GPU Sandbox)."""
from __future__ import annotations

import builtins
import re
import subprocess
import sys
from pathlib import Path
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.cli import main as cli_main
from engine.exporter.ir_codec import pack_geometry_b64, unpack_geometry_b64


def test_geometry_b64_zlib_roundtrip():
    xyz = np.array([[0.123, -0.456, 1.234], [0.0, 0.5, -0.5]], dtype=np.float32)
    rgb = np.array([[1.0, 0.6, 0.1], [0.2, 0.4, 0.8]], dtype=np.float32)
    packed = pack_geometry_b64(xyz, rgb, scale_unit=0.001)
    xyz2, rgb2 = unpack_geometry_b64(packed)
    np.testing.assert_allclose(xyz2, xyz, atol=0.0015)
    np.testing.assert_allclose(rgb2, rgb, atol=0.005)


def test_web_and_native_export_without_moderngl(monkeypatch, tmp_path: Path):
    """Simulate Gemini Web Linux sandbox where GPU/window libs are unavailable."""
    real_import = builtins.__import__

    def _blocked_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name in ("moderngl", "glfw", "glm", "pybullet", "pygame"):
            raise ImportError(f"Simulated missing GPU/audio library: {name}")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", _blocked_import)

    vgame = ROOT / "demos" / "sacred_temple.vgame.json"
    html_out = tmp_path / "sacred_temple_3d.html"

    rc = cli_main(["export", "--game", str(vgame), "--target", "web", "--output", str(html_out)])
    assert rc == 0 and html_out.exists()
    size_bytes = html_out.stat().st_size
    assert 50_000 < size_bytes < 3 * 1024 * 1024, f"Unexpected HTML size: {size_bytes}"

    content = html_out.read_text(encoding="utf-8")
    assert "http://" not in content and "https://" not in content, "Zero external CDN links allowed"
    assert "__VIBE_GAME_BUNDLE__" in content
    assert "hd_sacred_fire_altar_voxel" in content
    assert "ctrl-select" in content and "dialogue-box" in content and "rayAABB" in content

    # Verify --web-runtime threejs mode also produces zero-CDN valid JS
    three_out = tmp_path / "sacred_three.html"
    rc_three = cli_main(["export", "--game", str(vgame), "--target", "web", "--web-runtime", "threejs", "--output", str(three_out)])
    assert rc_three == 0 and 'data-runtime="threejs-compat"' in three_out.read_text(encoding="utf-8")

    # Verify extracted JS passes `node --check` with 0 syntax errors
    scripts = re.findall(r"<script>(.*?)</script>", content, flags=re.DOTALL)
    assert len(scripts) >= 2
    js_file = tmp_path / "check_bundle.js"
    js_file.write_text("\n".join(scripts), encoding="utf-8")
    proc = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True)
    assert proc.returncode == 0, f"node --check failed: {proc.stderr}"

    # Verify `--target all` produces Windows, Linux, and GitHub Actions CI artifacts
    bundle_dir = tmp_path / "release_bundle"
    rc_all = cli_main(["export", "--game", str(vgame), "--target", "all", "--output", str(bundle_dir)])
    assert rc_all == 0

    for rel in (
        "game.html",
        "native_launcher.py",
        "game.spec",
        "build_windows.ps1",
        "build_linux.sh",
        "run_linux.sh",
        "vibe_game_windows_bundle.zip",
        "vibe_game_linux_bundle.tar.gz",
        ".github/workflows/build_release.yml",
    ):
        assert (bundle_dir / rel).exists(), f"Missing release artifact: {rel}"

    wf = yaml.safe_load((bundle_dir / ".github" / "workflows" / "build_release.yml").read_text(encoding="utf-8"))
    assert "build-windows" in wf["jobs"] and "build-linux" in wf["jobs"]
