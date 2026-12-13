"""2D Vector MG & v6.3 Wargame Map Bridge (PyCairo -> RGBA Surface)."""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional
import cairo
import numpy as np

from engine.paths import ENGINE_ROOT, SCRIPTS_DIR


from engine.fonts import resolve_cjk_font


def _patch_v6_font_paths() -> None:
    """Ensure scripts/mg_toolkit.py uses valid local fonts when running on Windows."""
    sdir = str(SCRIPTS_DIR)
    if sdir not in sys.path:
        sys.path.insert(0, sdir)
    import mg_toolkit  # type: ignore

    if not Path(mg_toolkit.FONT_SANS_BOLD).exists():
        sans_b = resolve_cjk_font(bold=True, serif=False)
        sans_r = resolve_cjk_font(bold=False, serif=False)
        serif_b = resolve_cjk_font(bold=True, serif=True)
        if sans_b:
            mg_toolkit.FONT_SANS_BOLD = sans_b
        if sans_r:
            mg_toolkit.FONT_SANS_REG = sans_r
        if serif_b:
            mg_toolkit.FONT_SERIF_BOLD = serif_b


def cairo_surface_to_rgba(surf: cairo.ImageSurface) -> np.ndarray:
    """Convert a Cairo ARGB32 (premultiplied BGRA) ImageSurface to straight uint8 RGBA."""
    w, h = surf.get_width(), surf.get_height()
    buf = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape((h, w, 4)).copy()
    rgba = buf[:, :, [2, 1, 0, 3]]
    return rgba


class VectorCanvasPass:
    """Renders v6.3 wargame_map boards and mg_toolkit astrolabe vector overlays to RGBA."""

    def __init__(self) -> None:
        self._cache: Dict[str, np.ndarray] = {}

    def render_wargame_to_rgba(
        self,
        wg_cfg: Dict[str, Any],
        beat_f: float = 4.0,
        impact: float = 0.2,
        width: int = 1280,
        height: int = 720,
        t_sec: float = 1.5,
    ) -> np.ndarray:
        _patch_v6_font_paths()
        from wargame import render_wargame_board  # type: ignore

        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        ctx = cairo.Context(surf)
        st = {
            "beat_idx": max(0, int(beat_f) - 1),
            "beat_f": float(beat_f),
            "impact": float(impact),
            "progress": 0.5,
            "t": float(t_sec),
            "frame": int(t_sec * 24),
            "accent": (0.96, 0.62, 0.04),
            "beats": 8,
            "style_id": "epic_sacred_cosmos",
        }
        render_wargame_board(ctx, wg_cfg, st, ENGINE_ROOT)
        return cairo_surface_to_rgba(surf)

    def render_astrolabe_mg_to_rgba(
        self,
        width: int = 1280,
        height: int = 720,
        t_sec: float = 0.0,
        impact: float = 0.0,
        accent_rgb: tuple[float, float, float] = (0.96, 0.62, 0.04),
    ) -> np.ndarray:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        ctx = cairo.Context(surf)
        cx, cy = width * 0.5, height * 0.5
        for r, spd, alpha, dash in ((260.0, 0.08, 0.25, [8.0, 12.0]), (360.0, -0.05, 0.18, [4.0, 14.0])):
            ctx.save()
            ctx.translate(cx, cy)
            ctx.rotate(t_sec * spd)
            ctx.set_source_rgba(accent_rgb[0], accent_rgb[1], accent_rgb[2], alpha + impact * 0.15)
            ctx.set_line_width(1.5)
            ctx.set_dash(dash)
            ctx.arc(0, 0, r + impact * 6.0, 0, math.tau)
            ctx.stroke()
            ctx.set_dash([])
            for k in range(12):
                a = k * (math.tau / 12.0)
                ctx.move_to(math.cos(a) * (r - 6), math.sin(a) * (r - 6))
                ctx.line_to(math.cos(a) * (r + 6), math.sin(a) * (r + 6))
            ctx.stroke()
            ctx.restore()
        return cairo_surface_to_rgba(surf)
