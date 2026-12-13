#!/usr/bin/env python3
"""
Seed all 7 reusable asset groups from 通用神话与宇宙原型素材包 into 亚达巴多-vibe引擎v0.1.2:
  1. mirror_water_plane        (3D q16_u8 point-cloud + 2D pixel sprite)
  2. winged_balance_guardian           (3D q16_u8 point-cloud + 2D pixel sprite)
  3. radiant_solar_sovereign               (3D q16_u8 point-cloud + 2D pixel sprite)
  4. abyssal_crimson_serpent         (3D q16_u8 base) + celestial_golden_serpent (zero-.npz save_variant!)
  5. Seven Virtue Deity Archetype Variants (7 zero-.npz save_variant reusing luminary_base_deity!)
     - deity_ember_courage, deity_emerald_justice, deity_sapphire_insight,
       deity_cyan_wisdom, deity_violet_truth, deity_azure_sovereign, deity_obsidian_vitality
  6. golden_sacred_tree & ruby_forbidden_berry (3D q16_u8 + 2D pixel sprites)
  7. radiant_chimera_beast & layered_cosmos_spire (3D q16_u8 + 2D pixel sprites)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw

PROJ_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJ_ROOT))
sys.path.insert(0, str(PROJ_ROOT / "scripts"))

from scene_graph.asset_store import ElementAssetStore


def _rgb(hex_s: str) -> np.ndarray:
    h = hex_s.lstrip("#")
    return np.array([int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0], dtype=np.float32)


def _sphere_shell(rng, n: int, center, radius, col, size=1.35, thickness=0.08):
    u = rng.uniform(0.0, 2.0 * math.pi, n).astype(np.float32)
    cos_t = rng.uniform(-1.0, 1.0, n).astype(np.float32)
    sin_t = np.sqrt(np.maximum(0.0, 1.0 - cos_t * cos_t))
    r = radius * (1.0 - thickness * rng.random(n, dtype=np.float32))
    x = center[0] + r * sin_t * np.cos(u)
    y = center[1] + r * cos_t
    z = center[2] + r * sin_t * np.sin(u)
    xyz = np.stack([x, y, z], axis=1)
    rgb = np.clip(np.tile(col, (n, 1)) * rng.uniform(0.85, 1.15, (n, 1)).astype(np.float32), 0, 1)
    sz = np.full(n, size, dtype=np.float32)
    return xyz, rgb, sz


def _cylinder(rng, n: int, y0: float, y1: float, r0: float, r1: float, col, cx=0.0, cz=0.0, size=1.3):
    t = rng.random(n, dtype=np.float32)
    ang = rng.uniform(0.0, 2.0 * math.pi, n).astype(np.float32)
    r = r0 * (1.0 - t) + r1 * t
    x = cx + r * np.cos(ang)
    y = y0 + (y1 - y0) * t
    z = cz + r * np.sin(ang)
    xyz = np.stack([x, y, z], axis=1)
    rgb = np.clip(np.tile(col, (n, 1)) * rng.uniform(0.84, 1.12, (n, 1)).astype(np.float32), 0, 1)
    sz = np.full(n, size, dtype=np.float32)
    return xyz, rgb, sz


def _ring(n: int, y: float, r: float, col, tilt_x=0.0, size=1.45):
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False, dtype=np.float32)
    x = r * np.cos(ang)
    z0 = r * np.sin(ang)
    ct, st = math.cos(tilt_x), math.sin(tilt_x)
    y_out = y + z0 * st
    z_out = z0 * ct
    xyz = np.stack([x, y_out, z_out], axis=1)
    rgb = np.tile(col, (n, 1)).astype(np.float32)
    sz = np.full(n, size, dtype=np.float32)
    return xyz, rgb, sz


def _merge(parts):
    return (
        np.concatenate([p[0] for p in parts], axis=0).astype(np.float32),
        np.concatenate([p[1] for p in parts], axis=0).astype(np.float32),
        np.concatenate([p[2] for p in parts], axis=0).astype(np.float32),
    )


def build_mirror_water_plane():
    rng = np.random.default_rng(101)
    n = 3400
    r = np.sqrt(rng.random(n, dtype=np.float32)) * 2.4
    ang = rng.uniform(0.0, 2.0 * math.pi, n).astype(np.float32)
    x = r * np.cos(ang)
    z = r * np.sin(ang)
    y = 0.03 * np.sin(r * 7.5) * np.exp(-0.45 * r)
    xyz = np.stack([x, y, z], axis=1)
    c_in = _rgb("#B8F2FF")
    c_out = _rgb("#1F5A8A")
    t = np.clip(r / 2.4, 0, 1)[:, None]
    rgb = np.clip(c_in[None, :] * (1.0 - t) + c_out[None, :] * t, 0, 1)
    sz = (1.6 - 0.5 * t[:, 0]).astype(np.float32)
    # Concentric luminous mirror rings
    r1 = _ring(240, 0.02, 0.55, _rgb("#FFE9A8"), size=1.5)
    r2 = _ring(300, 0.01, 1.25, _rgb("#8BE8FF"), size=1.35)
    return _merge([(xyz, rgb, sz), r1, r2])


def build_winged_balance_guardian():
    rng = np.random.default_rng(202)
    parts = [
        _cylinder(rng, 1100, 0.0, 1.45, 0.34, 0.16, _rgb("#F6E4B8"), size=1.35),
        _sphere_shell(rng, 420, (0.0, 1.62, 0.0), 0.18, _rgb("#FFF4D2"), size=1.4),
        # Ostrich feather of truth atop crown
        _cylinder(rng, 260, 1.78, 2.28, 0.05, 0.02, _rgb("#FFE47A"), size=1.45),
    ]
    # Twin radiant symmetrical wings
    for side in (-1.0, 1.0):
        n_w = 950
        u = rng.random(n_w, dtype=np.float32)
        v = rng.random(n_w, dtype=np.float32)
        wx = side * (0.20 + u * 1.45)
        wy = 1.25 + 0.55 * np.sin(u * math.pi * 0.85) - v * (0.45 + 0.35 * u)
        wz = -0.14 - 0.18 * u * u + rng.normal(0, 0.025, n_w).astype(np.float32)
        wxyz = np.stack([wx, wy, wz], axis=1)
        wcol = np.clip(_rgb("#FFE494")[None, :] * (0.75 + 0.35 * (1.0 - v))[:, None], 0, 1)
        parts.append((wxyz, wcol, np.full(n_w, 1.35, dtype=np.float32)))
    # Cosmic balance scale beam & twin pans
    bx = np.linspace(-0.85, 0.85, 180, dtype=np.float32)
    bxyz = np.stack([bx, np.full_like(bx, 1.05), np.full_like(bx, 0.32)], axis=1)
    parts.append((bxyz, np.tile(_rgb("#9CEBFF"), (180, 1)), np.full(180, 1.4, dtype=np.float32)))
    for side in (-0.82, 0.82):
        parts.append(_ring(110, 0.72, 0.22, _rgb("#FFE48A"), size=1.45))
        # move pan to x=side, z=0.32
        px, pc, ps = parts[-1]
        px[:, 0] += side
        px[:, 2] += 0.32
    return _merge(parts)


def build_radiant_solar_sovereign():
    rng = np.random.default_rng(303)
    parts = [
        _cylinder(rng, 1200, 0.0, 1.55, 0.38, 0.22, _rgb("#F7C95E"), size=1.4),
        _sphere_shell(rng, 450, (0.0, 1.72, 0.0), 0.20, _rgb("#FFF2B8"), size=1.45),
        # Radiant Solar Disc behind head
        _sphere_shell(rng, 850, (0.0, 1.92, -0.18), 0.56, _rgb("#FFD84D"), size=1.6, thickness=0.22),
        _ring(320, 1.92, 0.82, _rgb("#FFF4C2"), tilt_x=math.radians(82), size=1.55),
        _ring(360, 1.10, 1.05, _rgb("#FFB833"), tilt_x=math.radians(16), size=1.45),
    ]
    # 12 solar rays radiating outward
    for k in range(12):
        ang = k * (2.0 * math.pi / 12.0)
        s = np.linspace(0.62, 1.38, 45, dtype=np.float32)
        rx = s * math.cos(ang)
        ry = 1.92 + s * math.sin(ang)
        rz = np.full_like(s, -0.18)
        parts.append((np.stack([rx, ry, rz], axis=1), np.tile(_rgb("#FFE680"), (45, 1)), np.full(45, 1.45, dtype=np.float32)))
    return _merge(parts)


def build_abyssal_crimson_serpent():
    rng = np.random.default_rng(404)
    n = 3600
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    # Coiling cosmic serpent rising toward an aggressive hooded head
    turns = 2.6
    ang = t * turns * 2.0 * math.pi
    rad = 0.85 * (1.0 - 0.55 * t) + 0.14 * np.sin(t * 14.0)
    cx = rad * np.cos(ang)
    cy = t * 2.05
    cz = rad * np.sin(ang)
    # Tube thickness with intentional fractured gap ("flawed")
    tube_r = (0.16 * (1.0 - 0.35 * t) + 0.08 * np.exp(-((t - 0.88) / 0.06) ** 2))
    phi = rng.uniform(0.0, 2.0 * math.pi, n).astype(np.float32)
    x = cx + tube_r * np.cos(phi)
    y = cy + tube_r * np.sin(phi) * 0.75
    z = cz + tube_r * np.sin(phi) * 0.75
    xyz = np.stack([x, y, z], axis=1)

    c_dark = _rgb("#2A101A")
    c_crim = _rgb("#D92638")
    c_gold = _rgb("#FFBA42")
    mix = np.clip(0.25 + 0.65 * np.sin(t * 24.0) ** 2, 0, 1)[:, None]
    rgb = c_dark[None, :] * (1.0 - mix) + c_crim[None, :] * mix
    # Stolen golden light burning inside chest/belly (t in 0.45..0.68)
    stolen_mask = (t > 0.45) & (t < 0.68)
    rgb[stolen_mask] = 0.45 * rgb[stolen_mask] + 0.55 * c_gold[None, :]
    sz = np.full(n, 1.42, dtype=np.float32)

    # Glowing fierce eyes at head
    head_pos = (float(cx[-1]), float(cy[-1]) + 0.06, float(cz[-1]) + 0.12)
    e1 = _sphere_shell(rng, 120, (head_pos[0] - 0.09, head_pos[1], head_pos[2]), 0.055, _rgb("#FF5533"), size=1.8)
    e2 = _sphere_shell(rng, 120, (head_pos[0] + 0.09, head_pos[1], head_pos[2]), 0.055, _rgb("#FF5533"), size=1.8)
    return _merge([(xyz, np.clip(rgb, 0, 1), sz), e1, e2])


def build_golden_sacred_tree():
    rng = np.random.default_rng(505)
    parts = [
        _cylinder(rng, 900, 0.0, 1.25, 0.22, 0.10, _rgb("#9C6F3E"), size=1.35),
        _sphere_shell(rng, 1600, (0.0, 1.65, 0.0), 0.82, _rgb("#45C486"), size=1.45, thickness=0.38),
        _ring(220, 0.04, 0.88, _rgb("#E8C468"), size=1.35),
    ]
    # Luminous amber immortal fruits hanging in canopy
    for k in range(10):
        a = k * (2.0 * math.pi / 10.0)
        fx, fy, fz = 0.58 * math.cos(a), 1.42 + 0.35 * math.sin(k * 2.1), 0.58 * math.sin(a)
        parts.append(_sphere_shell(rng, 70, (fx, fy, fz), 0.09, _rgb("#FFC94D"), size=1.7))
    return _merge(parts)


def build_ruby_forbidden_berry():
    rng = np.random.default_rng(606)
    parts = [
        # Vivid ruby-red berry core
        _sphere_shell(rng, 1300, (0.0, 0.42, 0.0), 0.34, _rgb("#F02E4C"), size=1.6, thickness=0.22),
        # Golden wisdom seeds sparkling on berry surface
        _sphere_shell(rng, 320, (0.0, 0.42, 0.0), 0.36, _rgb("#FFE278"), size=1.8, thickness=0.03),
    ]
    # 5 emerald star-shaped calyx leaves underneath
    for k in range(5):
        a = k * (2.0 * math.pi / 5.0)
        s = np.linspace(0.08, 0.62, 110, dtype=np.float32)
        w = rng.normal(0, 0.06, 110).astype(np.float32)
        lx = s * math.cos(a) - w * math.sin(a)
        lz = s * math.sin(a) + w * math.cos(a)
        ly = 0.08 + 0.06 * np.sin(s * 4.5)
        parts.append((np.stack([lx, ly, lz], axis=1), np.tile(_rgb("#2FA86E"), (110, 1)), np.full(110, 1.4, dtype=np.float32)))
    return _merge(parts)


def build_radiant_chimera_beast():
    rng = np.random.default_rng(707)
    parts = [
        # Noble bipedal/quadruped-hybrid torso glowing with warm ember core & cyan energy
        _cylinder(rng, 1000, 0.35, 1.38, 0.36, 0.24, _rgb("#E88642"), size=1.4),
        # Lion/stag horned head
        _sphere_shell(rng, 480, (0.0, 1.56, 0.08), 0.23, _rgb("#F5B66E"), size=1.45),
        # Cyan luminous energy core
        _sphere_shell(rng, 420, (0.0, 1.02, 0.18), 0.17, _rgb("#68EEFF"), size=1.75, thickness=0.25),
    ]
    # Twin antlers + swept wings + flame tail
    for side in (-1.0, 1.0):
        # Antler
        s = np.linspace(0.0, 0.55, 90, dtype=np.float32)
        ax = side * (0.12 + 0.35 * s)
        ay = 1.72 + 0.52 * s
        az = 0.05 - 0.12 * s
        parts.append((np.stack([ax, ay, az], axis=1), np.tile(_rgb("#FFE49E"), (90, 1)), np.full(90, 1.45, dtype=np.float32)))
        # Wing plume
        u = rng.random(420, dtype=np.float32)
        v = rng.random(420, dtype=np.float32)
        wx = side * (0.25 + u * 0.95)
        wy = 1.22 + 0.38 * np.sin(u * math.pi * 0.8) - v * 0.45
        wz = -0.18 - 0.22 * u
        parts.append((np.stack([wx, wy, wz], axis=1), np.tile(_rgb("#7CEEFF"), (420, 1)), np.full(420, 1.35, dtype=np.float32)))
        # Legs
        parts.append(_cylinder(rng, 220, 0.0, 0.42, 0.11, 0.08, _rgb("#C96A32"), cx=side * 0.18, cz=0.0, size=1.35))
    return _merge(parts)


def build_layered_cosmos_spire():
    rng = np.random.default_rng(808)
    parts = []
    # 5 lower abyssal rings (y = -1.25 .. -0.25)
    for i in range(5):
        y = -1.25 + i * 0.24
        r = 1.15 - i * 0.08
        col = _rgb("#6E1E4A") if i < 2 else _rgb("#992B3B")
        parts.append(_ring(170, y, r, col, size=1.35))
    # Mortal Earth disc (y = 0.0)
    parts.append(_ring(260, 0.0, 0.92, _rgb("#5CC995"), size=1.5))
    # 7 upper crystalline heavens (y = 0.25 .. 1.69)
    for i in range(7):
        y = 0.25 + i * 0.24
        r = 0.85 - i * 0.06
        t = i / 6.0
        col = _rgb("#78C8FF") * (1.0 - t) + _rgb("#FFE89E") * t
        parts.append(_ring(190, y, r, col, size=1.4))
    # Topmost crimson crown orb (y = 2.02)
    parts.append(_sphere_shell(rng, 450, (0.0, 2.02, 0.0), 0.28, _rgb("#FF5E42"), size=1.6, thickness=0.2))
    # Central vertical cosmic axis
    parts.append(_cylinder(rng, 480, -1.25, 2.02, 0.04, 0.04, _rgb("#D8E8FF"), size=1.25))
    return _merge(parts)


def save_pixel_sprite(path: Path, primary: str, secondary: str, accent: str, motif: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 40, 48
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    p = tuple(int(primary.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
    s = tuple(int(secondary.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
    a = tuple(int(accent.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) + (255,)

    if motif == "water":
        d.ellipse([4, 24, 36, 40], fill=p, outline=a)
        d.ellipse([10, 28, 30, 36], outline=s)
    elif motif == "serpent":
        d.arc([6, 22, 34, 42], 0, 360, fill=p, width=4)
        d.arc([10, 12, 30, 30], 0, 360, fill=s, width=4)
        d.rectangle([16, 6, 24, 13], fill=p)
        d.point([(18, 9), (22, 9)], fill=a)
    elif motif == "tree":
        d.rectangle([17, 26, 23, 44], fill=s)
        d.ellipse([7, 8, 33, 30], fill=p)
        for fx, fy in [(13, 15), (26, 14), (20, 21), (15, 23), (25, 22)]:
            d.rectangle([fx, fy, fx + 2, fy + 2], fill=a)
    elif motif == "berry":
        d.polygon([(8, 34), (20, 26), (32, 34), (20, 40)], fill=s)
        d.ellipse([12, 14, 28, 30], fill=p)
        for sx, sy in [(17, 19), (22, 18), (20, 24), (16, 24), (24, 23)]:
            d.point((sx, sy), fill=a)
    elif motif == "tower":
        for i in range(6):
            y = 8 + i * 6
            d.rectangle([8 + i, y, 32 - i, y + 3], fill=p if i < 3 else s)
        d.ellipse([16, 2, 24, 9], fill=a)
    else:
        # Deity / chimera iconic sprite
        d.ellipse([15, 7, 25, 17], fill=a)
        d.polygon([(12, 42), (28, 42), (24, 18), (16, 18)], fill=p)
        d.line([(6, 20), (16, 22)], fill=s, width=3)
        d.line([(34, 20), (24, 22)], fill=s, width=3)
        d.ellipse([13, 4, 27, 18], outline=s)

    img.save(path)


def main() -> int:
    store = ElementAssetStore()
    sprite_dir = PROJ_ROOT / "assets" / "sprites" / "mythic_archetypes"
    sprite_dir.mkdir(parents=True, exist_ok=True)
    catalog_items: List[Dict] = []

    # 1. New base 3D geometries (all saved with compact=True q16_u8!)
    base_specs = [
        ("mirror_water_plane", "静水面镜", "terrain", "harmonic_wave", build_mirror_water_plane, ("#1F5A8A", "#8BE8FF", "#FFE9A8", "water")),
        ("winged_balance_guardian", "双翼天平守护神", "character_part", "levitate_orbit", build_winged_balance_guardian, ("#F6E4B8", "#9CEBFF", "#FFE47A", "deity")),
        ("radiant_solar_sovereign", "日轮光辉尊者", "character_part", "solar_precession", build_radiant_solar_sovereign, ("#F7C95E", "#FFD84D", "#FFF4C2", "deity")),
        ("abyssal_crimson_serpent", "深渊赤蛇", "character_part", "vortex_spin", build_abyssal_crimson_serpent, ("#7A1826", "#D92638", "#FFBA42", "serpent")),
        ("golden_sacred_tree", "黄金圣树", "prop", "ascend_shimmer", build_golden_sacred_tree, ("#45C486", "#9C6F3E", "#FFC94D", "tree")),
        ("ruby_forbidden_berry", "红玉禁果", "prop", "heartbeat_pulse", build_ruby_forbidden_berry, ("#F02E4C", "#2FA86E", "#FFE278", "berry")),
        ("radiant_chimera_beast", "灵光奇美拉神兽", "character_part", "figure_walk_sway", build_radiant_chimera_beast, ("#E88642", "#68EEFF", "#FFE49E", "deity")),
        ("layered_cosmos_spire", "多层宇宙星塔", "architecture", "solar_precession", build_layered_cosmos_spire, ("#78C8FF", "#992B3B", "#FF5E42", "tower")),
    ]

    for eid, cname, cat, motion, fn, sp in base_specs:
        xyz, rgb, sz = fn()
        store.save_element(
            element_id=eid,
            xyz=xyz,
            rgb=rgb,
            size=sz,
            model_type="point_cloud",
            category=cat,
            default_motion=motion,
            description=f"{cname} (Reusable Mythic Archetype Asset)",
            compact=True,
        )
        sp_path = sprite_dir / f"{eid}.png"
        save_pixel_sprite(sp_path, *sp)
        catalog_items.append({"id": eid, "name_zh": cname, "kind": "base_q16_u8", "sprite": sp_path.relative_to(PROJ_ROOT).as_posix()})

    # 2. Zero-.npz parametric variants via save_variant()!
    # 2a. Celestial Golden Serpent (reuses abyssal_crimson_serpent geometry!)
    store.save_variant(
        element_id="celestial_golden_serpent",
        variant_of="abyssal_crimson_serpent",
        palette_remap={"target_hex": "#FFF2C6", "strength": 0.85, "bright_scale": 1.35},
        addons=[{"element_id": "solar_halo_ring", "pos": [0.0, 1.95, 0.0], "scale": 0.42}],
        category="character_part",
        default_motion="levitate_orbit",
        description="天界金蛇 (zero-.npz variant of abyssal_crimson_serpent)",
    )
    save_pixel_sprite(sprite_dir / "celestial_golden_serpent.png", "#FFE49E", "#FFF7D6", "#9CEBFF", "serpent")
    catalog_items.append({"id": "celestial_golden_serpent", "name_zh": "天界金蛇", "kind": "variant_zero_npz", "variant_of": "abyssal_crimson_serpent"})

    # 2b. 7 Pleroma Egyptian-Gnostic Deities reusing luminary_base_deity!
    base_deity = "luminary_base_deity" if store.exists("luminary_base_deity") else "radiant_solar_sovereign"
    deity_variants = [
        ("deity_ember_courage", "炽焰勇气神尊", "#FF7E38", "#FFB84D"),
        ("deity_emerald_justice", "翠玉公正神尊", "#42C88A", "#FFE48A"),
        ("deity_sapphire_insight", "蔚蓝灵视神尊", "#52D2FF", "#E8F8FF"),
        ("deity_cyan_wisdom", "青辉智慧神尊", "#66F0D8", "#FFE680"),
        ("deity_violet_truth", "紫光诚实神尊", "#B88CFF", "#EAE2FF"),
        ("deity_azure_sovereign", "天青自立神尊", "#4AA8FF", "#FFD85C"),
        ("deity_obsidian_vitality", "玄金生命神尊", "#8E78D8", "#F7C95E"),
    ]
    for eid, cname, target_hex, halo_hex in deity_variants:
        store.save_variant(
            element_id=eid,
            variant_of=base_deity,
            palette_remap={"target_hex": target_hex, "strength": 0.72, "bright_scale": 1.15},
            addons=None,
            category="character_part",
            default_motion="levitate_orbit",
            description=f"{cname} (zero-.npz Virtue deity archetype variant of {base_deity})",
        )
        save_pixel_sprite(sprite_dir / f"{eid}.png", target_hex, halo_hex, "#FFFFFF", "deity")
        catalog_items.append({"id": eid, "name_zh": cname, "kind": "variant_zero_npz", "variant_of": base_deity})

    cat_path = PROJ_ROOT / "assets" / "mythic_archetypes_catalog.json"
    cat_path.write_text(json.dumps({"pack": "mythic_archetypes_v0.1.3", "assets": catalog_items}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[seed_mythic_archetypes] Created {len(base_specs)} compact q16_u8 base models + {1 + len(deity_variants)} zero-.npz variants + {len(catalog_items)} 2D sprites!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
