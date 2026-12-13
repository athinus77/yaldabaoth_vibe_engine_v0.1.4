#!/usr/bin/env python3
"""Render high-resolution contact sheets for all 24 Gnostic/Pleroma/Archon/Sacred assets (Point-Cloud + Pixel)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PROJ_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJ_ROOT / "scripts"))

from scene_graph.asset_store import ElementAssetStore
from scene_graph.render_character_sheets import _render_single_pointcloud_tile, load_font, FONT_BOLD, FONT_REG


GROUPS = [
    ("sacred_elements", "圣典与第二圣殿元素 · Gospel of Judas & Sacred Props (10)", 5),
    ("pleroma_deities", "圆满界太一与诺斯替发光体 · Pleroma Monad & Luminaries (7)", 7),
    ("seven_archons", "七执政官 · The Seven Archons of the Hebdomad (7)", 7),
]


def render_sheets():
    with open(PROJ_ROOT / "assets" / "gnostic_catalog.json", "r", encoding="utf-8") as f:
        catalog = json.load(f)["assets"]

    by_grp: dict[str, list[dict]] = {}
    for a in catalog:
        by_grp.setdefault(a["group"], []).append(a)

    store = ElementAssetStore()
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else (PROJ_ROOT / "out")
    out_dir.mkdir(parents=True, exist_ok=True)

    # Layout: 7 columns wide; sacred_elements takes 2 rows (5+5), pleroma_deities 1 row (7), seven_archons 1 row (7) => 4 rows total!
    row_blocks = [
        ("圣典与第二圣殿元素 · Sacred Elements & Architecture (1–5)", by_grp["sacred_elements"][:5]),
        ("圣典与第二圣殿元素 · Sacred Elements & Cosmology (6–10)", by_grp["sacred_elements"][5:10]),
        ("圆满界太一与诺斯替发光体 · Pleroma Monad & Luminaries (7)", by_grp["pleroma_deities"]),
        ("七执政官 · The Seven Archons of the Hebdomad (7)", by_grp["seven_archons"]),
    ]

    f_title = load_font(FONT_BOLD, 30)
    f_row = load_font(FONT_BOLD, 19)
    f_name = load_font(FONT_BOLD, 15)
    f_id = load_font(FONT_REG, 11)

    # --- 1. 3D Point-Cloud Sheet ---
    cell_w, cell_h = 250, 300
    header_h, row_lbl_h, pad_x, pad_y = 74, 34, 24, 16
    W = pad_x * 2 + 7 * cell_w
    H = header_h + len(row_blocks) * (row_lbl_h + cell_h) + pad_y * 2
    canvas = Image.new("RGB", (W, H), (9, 13, 22))
    draw = ImageDraw.Draw(canvas)
    draw.text((pad_x, 18), "Vibe Engine v7.2 · 新增 24 套 3D 点云资产（圣殿元素 + 圆满界太一与发光体 + 七执政官）", fill=(248, 224, 156), font=f_title)

    for r_idx, (r_title, items) in enumerate(row_blocks):
        y_top = header_h + r_idx * (row_lbl_h + cell_h)
        draw.rectangle([pad_x, y_top + 4, W - pad_x, y_top + row_lbl_h - 4], fill=(22, 30, 48))
        draw.text((pad_x + 12, y_top + 6), r_title, fill=(147, 197, 253), font=f_row)
        for c_idx, item in enumerate(items):
            x0 = pad_x + c_idx * cell_w
            y0 = y_top + row_lbl_h
            draw.rounded_rectangle([x0 + 6, y0 + 4, x0 + cell_w - 6, y0 + cell_h - 6], radius=10, fill=(13, 18, 32), outline=(42, 56, 86), width=1)
            tile = _render_single_pointcloud_tile(store, item["id"], item["palette"]["accent"], cell_w - 20, cell_h - 68)
            canvas.paste(tile, (x0 + 10, y0 + 8))
            draw.text((x0 + 14, y0 + cell_h - 54), item["name_zh"], fill=(248, 250, 252), font=f_name)
            draw.text((x0 + 14, y0 + cell_h - 32), f"{item['id']} · {item['point_cloud']['point_count']} pts", fill=(148, 163, 184), font=f_id)

    pc_out = out_dir / "gnostic_pleroma_pack_pointcloud_24.png"
    canvas.save(pc_out)
    print(f"[sheet] Saved -> {pc_out} ({W}x{H})")

    # --- 2. 2D Pixel-Art Sheet ---
    cell_w, cell_h = 246, 272
    W2 = pad_x * 2 + 7 * cell_w
    H2 = header_h + len(row_blocks) * (row_lbl_h + cell_h) + pad_y * 2
    canvas2 = Image.new("RGB", (W2, H2), (14, 17, 26))
    draw2 = ImageDraw.Draw(canvas2)
    draw2.text((pad_x, 18), "Vibe Engine v7.2 · 新增 24 套 2D 像素资产（40×48 · 4帧动画表）", fill=(253, 224, 71), font=f_title)

    for r_idx, (r_title, items) in enumerate(row_blocks):
        y_top = header_h + r_idx * (row_lbl_h + cell_h)
        draw2.rectangle([pad_x, y_top + 4, W2 - pad_x, y_top + row_lbl_h - 4], fill=(24, 32, 48))
        draw2.text((pad_x + 12, y_top + 6), r_title, fill=(134, 239, 172), font=f_row)
        for c_idx, item in enumerate(items):
            x0 = pad_x + c_idx * cell_w
            y0 = y_top + row_lbl_h
            draw2.rounded_rectangle([x0 + 6, y0 + 4, x0 + cell_w - 6, y0 + cell_h - 6], radius=10, fill=(22, 27, 42), outline=(52, 66, 98), width=1)
            sp = Image.open(PROJ_ROOT / item["pixel"]["sprite_path"]).convert("RGBA")
            sp_big = sp.resize((40 * 4, 48 * 4), resample=Image.NEAREST)
            canvas2.paste(sp_big, (x0 + (cell_w - sp_big.width) // 2, y0 + 14), sp_big)
            draw2.text((x0 + 14, y0 + cell_h - 52), item["name_zh"], fill=(248, 250, 252), font=f_name)
            draw2.text((x0 + 14, y0 + cell_h - 30), f"{item['id']} (40×48)", fill=(148, 163, 184), font=f_id)

    px_out = out_dir / "gnostic_pleroma_pack_pixel_24.png"
    canvas2.save(px_out)
    print(f"[sheet] Saved -> {px_out} ({W2}x{H2})")


if __name__ == "__main__":
    render_sheets()
