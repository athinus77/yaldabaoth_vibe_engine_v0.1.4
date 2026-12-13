"""Phase 2 tests: Dual Render Backends (GPU + Software), Greedy Meshing, Loaders, and Showcase."""
from __future__ import annotations

import builtins
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from demos.demo_01_render_showcase import run_showcase
from engine.compat import V6AssetAdapter
from engine.render.backend import create_render_backend
from engine.render.mesh_pass import create_cube, load_obj
from engine.render.voxel_pass import greedy_mesh_voxels


def test_gpu_and_software_backends_render_showcase(tmp_path: Path):
    gpu_png = tmp_path / "showcase_gpu.png"
    sw_png = tmp_path / "showcase_sw.png"

    rgba_gpu = run_showcase(backend_mode="gpu", headless=True, output_png=gpu_png)
    rgba_sw = run_showcase(backend_mode="software", headless=True, output_png=sw_png)

    assert gpu_png.exists() and sw_png.exists()
    assert rgba_gpu.shape == (720, 1280, 4)
    assert rgba_sw.shape == (720, 1280, 4)
    assert float(rgba_gpu[:, :, :3].mean()) > 8.0, "GPU render must not be all-black"
    assert float(rgba_sw[:, :, :3].mean()) > 8.0, "Software render must not be all-black"
    assert int(rgba_gpu[:, :, :3].std()) > 10
    assert int(rgba_sw[:, :, :3].std()) > 10


def test_auto_backend_falls_back_when_moderngl_missing(monkeypatch):
    """Simulate a cloud sandbox where moderngl & glfw cannot be imported."""
    real_import = builtins.__import__

    def _blocked_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name in ("moderngl", "glfw", "glm"):
            raise ImportError(f"Simulated missing GPU library: {name}")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", _blocked_import)
    backend = create_render_backend(backend="auto", width=320, height=180, headless=True)
    assert backend.backend_name == "software"
    backend.begin_frame()
    bgra = backend.end_frame_to_bgra()
    assert bgra.shape == (180, 320, 4)
    backend.release()


def test_greedy_meshing_and_obj_loader(tmp_path: Path):
    # 4x4x4 solid voxel block = 64 voxels (384 naive quads) -> greedy meshing = 6 quads!
    cells = {(x, y, z): np.array([0.9, 0.7, 0.3], dtype=np.float32) for x in range(4) for y in range(4) for z in range(4)}
    gm = greedy_mesh_voxels(cells, voxel_size=0.05, origin=np.array([0.0, 0.0, 0.0], dtype=np.float32))
    assert gm["quad_count"] == 6
    assert len(gm["indices"]) == 36

    # Minimal .obj file load test
    obj_path = tmp_path / "tri.obj"
    obj_path.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nvn 0 0 1\nf 1//1 2//1 3//1\n", encoding="utf-8")
    v, n, uv, idx = load_obj(obj_path)
    assert len(v) == 3 and len(idx) == 3
    verts, _, _, cidx = create_cube()
    assert len(verts) == 24 and len(cidx) == 36
