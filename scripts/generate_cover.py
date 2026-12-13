#!/usr/bin/env python3
"""
亚达巴多-vibe引擎v0.1.3 (Yaldabaoth-Vibe Engine v0.1) — Zero-API Local 16:9 Cover Generator.
Allows ANY AI (including text-only APIs like DeepSeek, Qwen, Kimi, GLM in OpenCode)
to render a high-resolution 1280x720 3D point-cloud + typographic video cover locally.

Usage:
    python scripts/generate_cover.py \
        --title "犹大福音" \
        --subtitle "隐秘的启示 · 圆满界与七执政官" \
        --elements pleroma_monad_one,archon_yaldabaoth \
        --out out/cover.png
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ENGINE_ROOT = Path(__file__).resolve().parents[1]
if str(ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(ENGINE_ROOT))
if str(ENGINE_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ENGINE_ROOT / "scripts"))

from engine.fonts import load_cjk_font
from pointcloud.renderer import _apply_3d_lighting_to_points, _splat_feathered_orbs
from scene_graph.asset_store import ElementAssetStore

PALETTES = {
    "sacred_gold": ((8, 10, 22), (24, 18, 42), (248, 214, 128), (190, 210, 245)),
    "crimson_noir": ((14, 6, 10), (42, 10, 18), (245, 190, 120), (225, 175, 175)),
    "azure_cosmos": ((6, 14, 28), (14, 34, 64), (160, 232, 255), (210, 225, 245)),
    "emerald_ancient": ((6, 18, 16), (14, 42, 34), (170, 245, 200), (205, 235, 220)),
}


def _make_background(w: int, h: int, top_rgb: Tuple[int, int, int], bot_rgb: Tuple[int, int, int]) -> np.ndarray:
    y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    radial = np.clip(1.0 - 0.55 * (x * x + ((y - 0.45) * 1.4) ** 2), 0.15, 1.15)
    bg = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        grad = top_rgb[c] * (1.0 - y) + bot_rgb[c] * y
        bg[:, :, c] = np.clip(grad * radial, 0, 255)
    return bg


def _render_element_layer(
    store: ElementAssetStore,
    element_names: List[str],
    w: int,
    h: int,
    yaw_deg: float = 18.0,
) -> Tuple[np.ndarray, np.ndarray]:
    rgb_buf = np.zeros((h, w, 3), dtype=np.float32)
    alpha_buf = np.zeros((h, w), dtype=np.float32)

    valid = [n.strip() for n in element_names if n.strip() and store.exists(n.strip())]
    if not valid:
        return rgb_buf, alpha_buf

    count = len(valid)
    yaw = math.radians(yaw_deg)
    cy, sy = math.cos(yaw), math.sin(yaw)

    for idx, name in enumerate(valid):
        el = store.load(name)
        pts = el.points.astype(np.float32).copy()
        cols = el.colors.astype(np.float32).copy()
        sizes = el.sizes.astype(np.float32).copy()

        # Normalize to unit height
        mins = pts.min(axis=0)
        maxs = pts.max(axis=0)
        center = 0.5 * (mins + maxs)
        span = max(float(np.max(maxs - mins)), 1e-3)
        pts = (pts - center) / span

        # Rotate around Y
        rx = pts[:, 0] * cy + pts[:, 2] * sy
        rz = -pts[:, 0] * sy + pts[:, 2] * cy
        pts[:, 0], pts[:, 2] = rx, rz

        # Spread horizontally if multiple elements
        x_offset = 0.0 if count == 1 else (idx - 0.5 * (count - 1)) * 0.78
        pts[:, 0] += x_offset
        pts[:, 2] += 2.35

        lit_cols = _apply_3d_lighting_to_points(
            pts,
            cols,
            light_pos=np.array([1.2, 1.5, 0.2], dtype=np.float32),
            ambient=0.45,
        )

        focal = min(w, h) * 1.18
        z_safe = np.maximum(pts[:, 2], 0.4)
        px = w * 0.5 + (pts[:, 0] / z_safe) * focal
        py = h * 0.48 - (pts[:, 1] / z_safe) * focal
        radii = np.clip(sizes * (2.6 / z_safe), 1.4, 5.2)

        order = np.argsort(-z_safe)
        _splat_feathered_orbs(
            rgb_buf,
            alpha_buf,
            px[order],
            py[order],
            lit_cols[order],
            radii[order],
            alpha_scale=0.92,
        )

    return rgb_buf, alpha_buf


def generate_cover(
    title: str,
    subtitle: str,
    elements: List[str],
    out_path: Path,
    palette_name: str = "sacred_gold",
    badge: str = "",
) -> Path:
    w, h = 1280, 720
    top_rgb, bot_rgb, title_rgb, sub_rgb = PALETTES.get(palette_name, PALETTES["sacred_gold"])
    bg = _make_background(w, h, top_rgb, bot_rgb)

    store = ElementAssetStore()
    el_rgb, el_a = _render_element_layer(store, elements, w, h)
    a3 = np.clip(el_a, 0.0, 1.0)[:, :, None]
    comp = np.clip(bg * (1.0 - a3) + el_rgb * a3, 0, 255).astype(np.uint8)

    img = Image.fromarray(comp, mode="RGB").convert("RGBA")

    # Subtle bottom vignette for crisp title readability
    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(int(h * 0.52), h):
        t = max(0.0, (y - h * 0.52) / (h * 0.48))
        alpha = int(min(215, 225 * (t ** 1.35)))
        gd.line([(0, y), (w, y)], fill=(4, 5, 12, alpha))
    img = Image.alpha_composite(img, grad)

    # Typography layer
    txt_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(txt_layer)

    f_title = load_cjk_font(76, bold=True, serif=True)
    f_sub = load_cjk_font(30, bold=False, serif=False)
    f_badge = load_cjk_font(22, bold=True, serif=False)

    if badge:
        bbox = draw.textbbox((0, 0), badge, font=f_badge)
        bw, bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
        bx, by = 52, 42
        draw.rounded_rectangle(
            [bx - 16, by - 8, bx + bw + 16, by + bh + 12],
            radius=10,
            fill=(15, 18, 32, 185),
            outline=(*title_rgb, 180),
            width=2,
        )
        draw.text((bx, by), badge, font=f_badge, fill=(*title_rgb, 245))

    # Centered title & subtitle near bottom third
    tb = draw.textbbox((0, 0), title, font=f_title)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    tx = (w - tw) // 2
    ty = h - 185

    # Soft glow shadow
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.text((tx, ty + 4), title, font=f_title, fill=(0, 0, 0, 210))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=6))
    img = Image.alpha_composite(img, shadow)

    draw.text((tx, ty), title, font=f_title, fill=(*title_rgb, 255))

    if subtitle:
        sb = draw.textbbox((0, 0), subtitle, font=f_sub)
        sw = sb[2] - sb[0]
        draw.text(((w - sw) // 2, ty + th + 24), subtitle, font=f_sub, fill=(*sub_rgb, 235))

    final = Image.alpha_composite(img, txt_layer).convert("RGB")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    final.save(out_path, format="PNG")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a local 16:9 point-cloud video cover PNG (zero external APIs)")
    parser.add_argument("--title", required=True, help="Main video title")
    parser.add_argument("--subtitle", default="", help="Subtitle or tagline")
    parser.add_argument("--elements", default="pleroma_monad_one", help="Comma-separated 3D element IDs from assets/elements/")
    parser.add_argument("--palette", default="sacred_gold", choices=sorted(PALETTES.keys()), help="Color palette preset")
    parser.add_argument("--badge", default="", help="Optional top-left badge text")
    parser.add_argument("--out", default=str(ENGINE_ROOT / "out" / "cover.png"), help="Output PNG path")
    args = parser.parse_args()

    el_list = [e.strip() for e in args.elements.split(",") if e.strip()]
    out = generate_cover(
        title=args.title,
        subtitle=args.subtitle,
        elements=el_list,
        out_path=Path(args.out),
        palette_name=args.palette,
        badge=args.badge,
    )
    print(f"[cover] generated {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
