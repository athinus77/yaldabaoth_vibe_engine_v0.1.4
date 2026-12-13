#!/usr/bin/env python3
"""
Extensible Visual Style Plugin Interface (Style SDK v6.3) for Vibe Beat-Sync Engine.

Allows switching the entire engine's visual aesthetic (background, color grading,
HUD typography palette, point-cloud/voxel/wargame defaults, and post-processing)
or adding brand-new visual styles without modifying render_video.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Any, Tuple, List, Optional
import cairo
import math


@dataclass
class StyleProfile:
    """Declarative visual style contract readable by both Python engine and AI tools."""
    style_id: str
    display_name: str
    description: str
    # Canvas & atmosphere
    bg_rgb: Tuple[float, float, float] = (0.035, 0.051, 0.086)       # #090D16
    default_accent: str = "#F59E0B"
    headline_rgba255: Tuple[int, int, int, int] = (248, 250, 252, 255)
    subline_rgba255: Tuple[int, int, int, int] = (203, 213, 225, 240)
    counter_rgba255: Tuple[int, int, int, int] = (148, 163, 184, 255)
    scrim_rgb: Tuple[float, float, float] = (0.035, 0.051, 0.086)
    scrim_alpha: float = 0.88
    star_count: int = 40
    # Mode-specific default rendering parameters
    point_cloud_defaults: Dict[str, Any] = field(default_factory=lambda: {
        "pointSize": 4.0, "feather": 2.0, "glow": 0.4,
    })
    voxel_defaults: Dict[str, Any] = field(default_factory=lambda: {
        "voxelSize": 0.025, "maxVoxels": 18000, "effects": ["sunbeam_shafts", "ember_sparks"],
    })
    wargame_defaults: Dict[str, Any] = field(default_factory=lambda: {
        "mapTheme": "topo_night",
    })
    # Optional post-FX flags: "vignette", "scanlines", "paper_grain", "blueprint_grid"
    post_fx: List[str] = field(default_factory=list)


class BaseStylePlugin:
    """
    Base class for custom visual style plugins.
    Subclass this and register via `register_style(MyCustomStyle())` to add
    any new rendering aesthetic (e.g., ink wash, cyber neon, clay, cel-shaded).
    """
    profile: StyleProfile

    def __init__(self, profile: StyleProfile):
        self.profile = profile

    @property
    def style_id(self) -> str:
        return self.profile.style_id

    def paint_background(
        self,
        ctx: cairo.Context,
        width: int,
        height: int,
        accent_rgb: Tuple[float, float, float],
        impact: float,
        t_sec: float,
    ):
        """Paint the base canvas background and radial ambient aura."""
        br, bg, bb = self.profile.bg_rgb
        ctx.set_source_rgb(br, bg, bb)
        ctx.paint()

        cx, cy = width * 0.5, height * 0.46
        pat = cairo.RadialGradient(cx, cy, 20, cx, cy, width * 0.52)
        pat.add_color_stop_rgba(0.0, accent_rgb[0], accent_rgb[1], accent_rgb[2], 0.14 + impact * 0.18)
        pat.add_color_stop_rgba(1.0, br, bg, bb, 0.0)
        ctx.set_source(pat)
        ctx.paint()

    def apply_post_overlay(
        self,
        ctx: cairo.Context,
        width: int,
        height: int,
        accent_rgb: Tuple[float, float, float],
        impact: float,
        t_sec: float,
    ):
        """Optional style-specific screen-space overlay (drawn after world layer, before HUD)."""
        fx = self.profile.post_fx
        if not fx:
            return
        ctx.save()
        if "scanlines" in fx:
            ctx.set_source_rgba(0.0, 0.0, 0.0, 0.16)
            for y in range(0, height, 4):
                ctx.rectangle(0, y, width, 1.5)
            ctx.fill()
        if "blueprint_grid" in fx:
            ctx.set_source_rgba(0.22, 0.74, 0.97, 0.07)
            ctx.set_line_width(1.0)
            for x in range(0, width, 40):
                ctx.move_to(x, 0); ctx.line_to(x, height)
            for y in range(0, height, 40):
                ctx.move_to(0, y); ctx.line_to(width, y)
            ctx.stroke()
        if "vignette" in fx:
            pat = cairo.RadialGradient(width * 0.5, height * 0.5, height * 0.35, width * 0.5, height * 0.5, width * 0.65)
            pat.add_color_stop_rgba(0.0, 0.0, 0.0, 0.0, 0.0)
            pat.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.42)
            ctx.set_source(pat)
            ctx.paint()
        ctx.restore()

    def enrich_visual_params(self, visual_type: str, cfg: Dict[str, Any]) -> Dict[str, Any]:
        """Inject style defaults into visual_params without overriding explicit scene parameters."""
        out = dict(cfg)
        if visual_type == "point_cloud":
            for k, v in self.profile.point_cloud_defaults.items():
                out.setdefault(k, v)
        elif visual_type == "voxel_3d":
            for k, v in self.profile.voxel_defaults.items():
                out.setdefault(k, v)
        elif visual_type == "wargame_map":
            for k, v in self.profile.wargame_defaults.items():
                out.setdefault(k, v)
        return out
