#!/usr/bin/env python3
"""Render high-resolution 5x7 contact sheets for all 35 Point-Cloud and 35 Pixel-Art characters."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PROJ_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJ_ROOT))
sys.path.insert(0, str(PROJ_ROOT / "scripts"))

from pointcloud.renderer import _apply_3d_lighting_to_points, _splat_feathered_orbs
from scene_graph.asset_store import ElementAssetStore


from engine.fonts import resolve_cjk_font
FONT_BOLD = resolve_cjk_font(bold=True, serif=False)
FONT_REG = resolve_cjk_font(bold=False, serif=False)

STYLE_ORDER = [
    ("middle_eastern", "中东风格 · Middle Eastern (7)"),
    ("hebrew", "希伯来风格 · Hebrew (7)"),
    ("european", "欧洲风格 · European (7)"),
    ("east_asian", "东亚风格 · East Asian (7)"),
    ("indian", "印度风格 · Indian (7)"),
]


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def _render_single_pointcloud_tile(
    store: ElementAssetStore,
    char_id: str,
    accent_hex: str,
    tw: int,
    th: int,
) -> Image.Image:
    """Render one 3D point-cloud character with feathered glowing orbs and 3D lighting."""
    elem = store.load_element(char_id)
    xyz = elem["xyz"].copy().astype(np.float32)
    rgb = elem["rgb"].copy().astype(np.float32)

    # Center vertically around midpoint & normalize scale so every character fills frame cleanly
    y_min, y_max = float(xyz[:, 1].min()), float(xyz[:, 1].max())
    y_mid = 0.5 * (y_min + y_max)
    xyz[:, 1] -= y_mid

    # Apply studio 3D lighting
    lights = [
        {"type": "point_light", "pos": [1.3, 1.1, 1.9], "color": "#FFF4D6", "intensity": 1.35, "radius": 5.5},
        {"type": "area_light", "pos": [0.0, 1.8, 0.6], "color": accent_hex, "intensity": 0.50, "size": [3.0, 3.0], "normal": [0.0, -1.0, 0.0]},
    ]
    lit_rgb = _apply_3d_lighting_to_points(xyz, rgb, lights, impact=0.15, fade=1.0)

    # Slight 3/4 view rotation (yaw +18 deg, pitch -6 deg)
    yaw = math.radians(18.0)
    pitch = math.radians(-6.0)
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float32)
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]], dtype=np.float32)
    R = Rx @ Ry
    p = xyz @ R.T

    # Perspective projection
    cam_z = 3.15
    fov = 290.0 * (tw / 220.0)
    z_cam = cam_z - p[:, 2]
    valid = z_cam > 0.4
    p = p[valid]
    lit_rgb = lit_rgb[valid]
    z_cam = z_cam[valid]

    inv_z = fov / z_cam
    px = p[:, 0] * inv_z + tw * 0.5
    py = -p[:, 1] * inv_z + th * 0.52

    in_bounds = (px >= 2) & (px < tw - 2) & (py >= 2) & (py < th - 2)
    px = px[in_bounds]
    py = py[in_bounds]
    lit_rgb = lit_rgb[in_bounds]
    z_cam = z_cam[in_bounds]

    # Subtle depth attenuation
    depth_fade = np.clip(1.22 - (z_cam - 2.3) * 0.28, 0.55, 1.15).astype(np.float32)
    lit_rgb = np.clip(lit_rgb * depth_fade[:, None], 0.0, 1.0)

    # Accumulate feathered glowing orbs onto dark studio backdrop (exact Vibe Engine dual-buffer)
    acc_max = np.zeros((th, tw, 3), dtype=np.float32)
    acc_add = np.zeros((th, tw, 3), dtype=np.float32)
    _splat_feathered_orbs(
        acc_max,
        acc_add,
        px.astype(np.int32),
        py.astype(np.int32),
        lit_rgb.astype(np.float32),
        point_size=2.4,
        feather=1.4,
        glow=0.30,
    )
    bg = np.array([13.0 / 255.0, 18.0 / 255.0, 32.0 / 255.0], dtype=np.float32)[None, None, :]
    out = np.clip(bg + acc_max + np.tanh(acc_add * 0.45) * 0.48, 0.0, 1.0)
    img_u8 = (out * 255.0).astype(np.uint8)
    return Image.fromarray(img_u8, mode="RGB")


def render_pointcloud_sheet(catalog: list[dict], out_path: Path):
    store = ElementAssetStore()
    by_style: dict[str, list[dict]] = {}
    for c in catalog:
        by_style.setdefault(c["style"], []).append(c)

    cell_w, cell_h = 250, 300
    header_h = 74
    row_lbl_h = 34
    pad_x, pad_y = 24, 16
    cols = 7
    rows = len(STYLE_ORDER)

    W = pad_x * 2 + cols * cell_w
    H = header_h + rows * (row_lbl_h + cell_h) + pad_y * 2
    canvas = Image.new("RGB", (W, H), (9, 13, 22))
    draw = ImageDraw.Draw(canvas)

    f_title = load_font(FONT_BOLD, 30)
    f_row = load_font(FONT_BOLD, 19)
    f_name = load_font(FONT_BOLD, 15)
    f_id = load_font(FONT_REG, 11)

    draw.text((pad_x, 18), "Vibe Engine v7.0 · 35套多文化 3D 点云人物库（5风格 × 7款 · 支持随机挑选）", fill=(248, 224, 156), font=f_title)

    for r_idx, (st_key, st_title) in enumerate(STYLE_ORDER):
        y_row_top = header_h + r_idx * (row_lbl_h + cell_h)
        draw.rectangle([pad_x, y_row_top + 4, W - pad_x, y_row_top + row_lbl_h - 4], fill=(22, 30, 48))
        draw.text((pad_x + 12, y_row_top + 6), st_title, fill=(147, 197, 253), font=f_row)

        chars = by_style.get(st_key, [])
        for c_idx, ch in enumerate(chars[:cols]):
            x0 = pad_x + c_idx * cell_w
            y0 = y_row_top + row_lbl_h
            draw.rounded_rectangle([x0 + 6, y0 + 4, x0 + cell_w - 6, y0 + cell_h - 6], radius=10, fill=(13, 18, 32), outline=(42, 56, 86), width=1)

            tile = _render_single_pointcloud_tile(store, ch["id"], ch["palette"]["accent"], cell_w - 20, cell_h - 68)
            canvas.paste(tile, (x0 + 10, y0 + 8))

            draw.text((x0 + 14, y0 + cell_h - 54), ch["name_zh"], fill=(248, 250, 252), font=f_name)
            draw.text((x0 + 14, y0 + cell_h - 32), f"{ch['id']} · {ch['point_cloud']['point_count']} pts", fill=(148, 163, 184), font=f_id)

    canvas.save(out_path)
    print(f"[sheet] Saved point-cloud sheet -> {out_path} ({W}x{H})")


def render_pixel_sheet(catalog: list[dict], out_path: Path):
    by_style: dict[str, list[dict]] = {}
    for c in catalog:
        by_style.setdefault(c["style"], []).append(c)

    cell_w, cell_h = 246, 272
    header_h = 74
    row_lbl_h = 34
    pad_x, pad_y = 24, 16
    cols = 7
    rows = len(STYLE_ORDER)

    W = pad_x * 2 + cols * cell_w
    H = header_h + rows * (row_lbl_h + cell_h) + pad_y * 2
    canvas = Image.new("RGB", (W, H), (14, 17, 26))
    draw = ImageDraw.Draw(canvas)

    f_title = load_font(FONT_BOLD, 30)
    f_row = load_font(FONT_BOLD, 19)
    f_name = load_font(FONT_BOLD, 15)
    f_id = load_font(FONT_REG, 11)

    draw.text((pad_x, 18), "Vibe Engine v7.0 · 35套多文化 2D 像素人物库（32×48 · 4帧动画表 · 支持随机挑选）", fill=(253, 224, 71), font=f_title)

    for r_idx, (st_key, st_title) in enumerate(STYLE_ORDER):
        y_row_top = header_h + r_idx * (row_lbl_h + cell_h)
        draw.rectangle([pad_x, y_row_top + 4, W - pad_x, y_row_top + row_lbl_h - 4], fill=(24, 32, 48))
        draw.text((pad_x + 12, y_row_top + 6), st_title, fill=(134, 239, 172), font=f_row)

        chars = by_style.get(st_key, [])
        for c_idx, ch in enumerate(chars[:cols]):
            x0 = pad_x + c_idx * cell_w
            y0 = y_row_top + row_lbl_h
            draw.rounded_rectangle([x0 + 6, y0 + 4, x0 + cell_w - 6, y0 + cell_h - 6], radius=10, fill=(22, 27, 42), outline=(52, 66, 98), width=1)

            sp_path = PROJ_ROOT / ch["pixel"]["sprite_path"]
            sp = Image.open(sp_path).convert("RGBA")
            sp_big = sp.resize((32 * 4, 48 * 4), resample=Image.NEAREST)
            px = x0 + (cell_w - sp_big.width) // 2
            py = y0 + 14
            canvas.paste(sp_big, (px, py), sp_big)

            draw.text((x0 + 14, y0 + cell_h - 52), ch["name_zh"], fill=(248, 250, 252), font=f_name)
            draw.text((x0 + 14, y0 + cell_h - 30), f"{ch['id']} (32×48)", fill=(148, 163, 184), font=f_id)

    canvas.save(out_path)
    print(f"[sheet] Saved pixel-art sheet -> {out_path} ({W}x{H})")


def main():
    with open(PROJ_ROOT / "assets" / "character_pool.json", "r", encoding="utf-8") as f:
        catalog = json.load(f)["characters"]

    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else (PROJ_ROOT / "out")
    out_dir.mkdir(parents=True, exist_ok=True)
    render_pointcloud_sheet(catalog, out_dir / "character_library_pointcloud_35.png")
    render_pixel_sheet(catalog, out_dir / "character_library_pixel_35.png")


if __name__ == "__main__":
    main()
