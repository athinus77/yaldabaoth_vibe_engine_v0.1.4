#!/usr/bin/env python3
"""
Vibe Engine v7.2 — Gnostic Pantheon, Pleroma Monad, Seven Archons & Sacred Elements Generator
=============================================================================================
Generates 24 new high-detail assets in BOTH 3D Point-Cloud and 2D Pixel-Art (40x48 + 4-frame sheet):

Group A — 10 Gospel of Judas & Late Antique Sacred Elements:
  1. eucharist_chalice_bread   (圣餐圣杯与无酵饼)
  2. coptic_codex_fragment     (科普特莎草纸残页古抄本)
  3. menorah_seven_lamp        (圣殿七枝金灯台)
  4. demiurge_lion_serpent     (狮面蛇身造物主：内布罗/萨克拉)
  5. four_luminaries_angels    (四光侍从天使光翼阵)
  6. soul_spark_vessel         (尘土容器中的灵魂光核)
  7. judean_temple_arch        (犹太/罗马石砌圆拱与石柱)
  8. guest_chamber_table       (逾越节长桌与石室门框)
  9. celestial_light_beam      (垂直破云天光柱)
 10. zodiac_fate_cage          (黄道十二宫宿命星轨球笼)

Group B — 7 Pleroma Monad & Gnostic Luminous Deities (圆满界太一与诺斯替发光体):
 11. pleroma_monad_one         (圆满界太一 · 不可知至高圣灵)
 12. aeon_barbelo_mother       (巴贝罗 · 圣母元灵)
 13. aeon_autogenes_christ     (自生者 · 纯光圣子)
 14. luminary_harmozel         (第一发光体 · 哈莫泽尔)
 15. luminary_oroiael          (第二发光体 · 奥罗伊艾尔)
 16. luminary_daveithai        (第三发光体 · 达维泰)
 17. luminary_eleleth          (第四发光体 · 埃莱莱斯)

Group C — 7 Seven Archons of the Hebdomad (七执政官):
 18. archon_athoth_sheep       (第一执政官 · 阿托斯 · 绵羊首)
 19. archon_eloaios_donkey     (第二执政官 · 埃洛艾奥斯 · 驴首)
 20. archon_astaphaios_hyena   (第三执政官 · 阿斯塔菲奥斯 · 鬣狗首)
 21. archon_yao_serpent        (第四执政官 · 亚奥 · 七首蛇身)
 22. archon_sabaoth_dragon     (第五执政官 · 萨巴奥斯 · 龙首火轮座)
 23. archon_adonin_ape         (第六执政官 · 阿多宁 · 猿首)
 24. archon_sabbataios_flame   (第七执政官 · 萨巴泰奥斯 · 烈焰面)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

PROJ_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJ_ROOT / "scripts"))

from scene_graph.asset_store import ElementAssetStore
from scene_graph.seed_character_library import (
    PointCloudBuilder,
    hex_rgba255,
    shade_rgba,
    _px_rect,
    _px_set,
    _px_circle,
    _px_line,
    _add_pixel_outline,
)


# ---------------------------------------------------------------------------
# Catalog Metadata
# ---------------------------------------------------------------------------

GNOSTIC_SPECS: list[dict[str, Any]] = [
    # Group A: 10 Sacred / Gospel of Judas Elements
    {"id": "eucharist_chalice_bread", "group": "sacred_elements", "group_zh": "圣典与圣殿元素", "name_zh": "圣餐圣杯与无酵饼", "name_en": "Eucharist Chalice & Bread", "category": "prop", "motion": "static", "pivot": "bottom_center", "accent": "#F59E0B", "primary": "#D97706", "secondary": "#991B1B"},
    {"id": "coptic_codex_fragment", "group": "sacred_elements", "group_zh": "圣典与圣殿元素", "name_zh": "科普特残页古抄本", "name_en": "Coptic Codex Fragment", "category": "prop", "motion": "static", "pivot": "bottom_center", "accent": "#FDE68A", "primary": "#C29B61", "secondary": "#78350F"},
    {"id": "menorah_seven_lamp", "group": "sacred_elements", "group_zh": "圣典与圣殿元素", "name_zh": "圣殿七枝金灯台", "name_en": "Seven-Branch Menorah", "category": "prop", "motion": "static", "pivot": "bottom_center", "accent": "#FBBF24", "primary": "#F59E0B", "secondary": "#FF6B00"},
    {"id": "demiurge_lion_serpent", "group": "sacred_elements", "group_zh": "圣典与圣殿元素", "name_zh": "狮面蛇身造物主", "name_en": "Demiurge Lion-Serpent", "category": "character_part", "motion": "harmonic_wave", "pivot": "bottom_center", "accent": "#EF4444", "primary": "#B91C1C", "secondary": "#F59E0B"},
    {"id": "four_luminaries_angels", "group": "sacred_elements", "group_zh": "圣典与圣殿元素", "name_zh": "四光侍从天使阵", "name_en": "Four Luminary Angels", "category": "fx_energy", "motion": "levitate_orbit", "pivot": "center", "accent": "#E0F2FE", "primary": "#38BDF8", "secondary": "#FDE047"},
    {"id": "soul_spark_vessel", "group": "sacred_elements", "group_zh": "圣典与圣殿元素", "name_zh": "尘土容器灵魂光核", "name_en": "Soul Spark Vessel", "category": "fx_energy", "motion": "heartbeat_pulse", "pivot": "bottom_center", "accent": "#FEF08A", "primary": "#78533A", "secondary": "#FBBF24"},
    {"id": "judean_temple_arch", "group": "sacred_elements", "group_zh": "圣典与圣殿元素", "name_zh": "犹太石砌圣殿圆拱", "name_en": "Judean Temple Arch", "category": "architecture", "motion": "static", "pivot": "bottom_center", "accent": "#E7E5E4", "primary": "#D6D3D1", "secondary": "#A8A29E"},
    {"id": "guest_chamber_table", "group": "sacred_elements", "group_zh": "圣典与圣殿元素", "name_zh": "逾越节长桌与石室", "name_en": "Guest Chamber Table", "category": "architecture", "motion": "static", "pivot": "bottom_center", "accent": "#D97706", "primary": "#92400E", "secondary": "#A8A29E"},
    {"id": "celestial_light_beam", "group": "sacred_elements", "group_zh": "圣典与圣殿元素", "name_zh": "垂直破云天光柱", "name_en": "Celestial Light Beam", "category": "fx_particle", "motion": "ascend_shimmer", "pivot": "bottom_center", "accent": "#FEF9C3", "primary": "#FDE047", "secondary": "#93C5FD"},
    {"id": "zodiac_fate_cage", "group": "sacred_elements", "group_zh": "圣典与圣殿元素", "name_zh": "黄道宿命星轨球笼", "name_en": "Zodiac Fate Cage", "category": "fx_energy", "motion": "vortex_spin", "pivot": "center", "accent": "#A78BFA", "primary": "#6366F1", "secondary": "#FBBF24"},

    # Group B: 7 Pleroma Monad & Gnostic Deities (Luminaries)
    {"id": "pleroma_monad_one", "group": "pleroma_deities", "group_zh": "圆满界太一与诺斯替发光体", "name_zh": "圆满界太一", "name_en": "The Pleroma Monad", "category": "symbol", "motion": "solar_precession", "pivot": "center", "accent": "#FFFFFF", "primary": "#FEF08A", "secondary": "#60A5FA"},
    {"id": "aeon_barbelo_mother", "group": "pleroma_deities", "group_zh": "圆满界太一与诺斯替发光体", "name_zh": "巴贝罗·圣母元灵", "name_en": "Barbelo First Thought", "category": "character_part", "motion": "levitate_orbit", "pivot": "bottom_center", "accent": "#E9D5FF", "primary": "#C084FC", "secondary": "#F8FAFC"},
    {"id": "aeon_autogenes_christ", "group": "pleroma_deities", "group_zh": "圆满界太一与诺斯替发光体", "name_zh": "自生者·纯光圣子", "name_en": "Autogenes Christ", "category": "character_part", "motion": "levitate_orbit", "pivot": "bottom_center", "accent": "#FEF9C3", "primary": "#F8FAFC", "secondary": "#FBBF24"},
    {"id": "luminary_harmozel", "group": "pleroma_deities", "group_zh": "圆满界太一与诺斯替发光体", "name_zh": "第一发光体·哈莫泽尔", "name_en": "Luminary Harmozel", "category": "character_part", "motion": "levitate_orbit", "pivot": "bottom_center", "accent": "#FDE047", "primary": "#F59E0B", "secondary": "#FFFBEB"},
    {"id": "luminary_oroiael", "group": "pleroma_deities", "group_zh": "圆满界太一与诺斯替发光体", "name_zh": "第二发光体·奥罗伊艾尔", "name_en": "Luminary Oroiael", "category": "character_part", "motion": "levitate_orbit", "pivot": "bottom_center", "accent": "#7DD3FC", "primary": "#0284C7", "secondary": "#E0F2FE"},
    {"id": "luminary_daveithai", "group": "pleroma_deities", "group_zh": "圆满界太一与诺斯替发光体", "name_zh": "第三发光体·达维泰", "name_en": "Luminary Daveithai", "category": "character_part", "motion": "levitate_orbit", "pivot": "bottom_center", "accent": "#6EE7B7", "primary": "#059669", "secondary": "#ECFDF5"},
    {"id": "luminary_eleleth", "group": "pleroma_deities", "group_zh": "圆满界太一与诺斯替发光体", "name_zh": "第四发光体·埃莱莱斯", "name_en": "Luminary Eleleth", "category": "character_part", "motion": "levitate_orbit", "pivot": "bottom_center", "accent": "#D8B4FE", "primary": "#7C3AED", "secondary": "#FDE68A"},

    # Group C: 7 Seven Archons of the Hebdomad
    {"id": "archon_athoth_sheep", "group": "seven_archons", "group_zh": "七执政官 · Seven Archons", "name_zh": "阿托斯·绵羊首", "name_en": "Athoth (Sheep-Faced)", "category": "character_part", "motion": "figure_walk_sway", "pivot": "bottom_center", "accent": "#A78BFA", "primary": "#4C1D95", "secondary": "#94A3B8"},
    {"id": "archon_eloaios_donkey", "group": "seven_archons", "group_zh": "七执政官 · Seven Archons", "name_zh": "埃洛艾奥斯·驴首", "name_en": "Eloaios (Donkey-Faced)", "category": "character_part", "motion": "figure_walk_sway", "pivot": "bottom_center", "accent": "#38BDF8", "primary": "#1E3A8A", "secondary": "#D97706"},
    {"id": "archon_astaphaios_hyena", "group": "seven_archons", "group_zh": "七执政官 · Seven Archons", "name_zh": "阿斯塔菲奥斯·鬣狗首", "name_en": "Astaphaios (Hyena-Faced)", "category": "character_part", "motion": "figure_walk_sway", "pivot": "bottom_center", "accent": "#F87171", "primary": "#991B1B", "secondary": "#475569"},
    {"id": "archon_yao_serpent", "group": "seven_archons", "group_zh": "七执政官 · Seven Archons", "name_zh": "亚奥·七首蛇身", "name_en": "Yao (Seven-Headed Serpent)", "category": "character_part", "motion": "harmonic_wave", "pivot": "bottom_center", "accent": "#FACC15", "primary": "#B45309", "secondary": "#EF4444"},
    {"id": "archon_sabaoth_dragon", "group": "seven_archons", "group_zh": "七执政官 · Seven Archons", "name_zh": "萨巴奥斯·龙首火轮座", "name_en": "Sabaoth (Dragon Throne)", "category": "character_part", "motion": "levitate_orbit", "pivot": "bottom_center", "accent": "#FB923C", "primary": "#C2410C", "secondary": "#FDE047"},
    {"id": "archon_adonin_ape", "group": "seven_archons", "group_zh": "七执政官 · Seven Archons", "name_zh": "阿多宁·猿首", "name_en": "Adonin (Ape-Faced)", "category": "character_part", "motion": "figure_walk_sway", "pivot": "bottom_center", "accent": "#34D399", "primary": "#065F46", "secondary": "#D97706"},
    {"id": "archon_sabbataios_flame", "group": "seven_archons", "group_zh": "七执政官 · Seven Archons", "name_zh": "萨巴泰奥斯·烈焰面", "name_en": "Sabbataios (Flaming Face)", "category": "character_part", "motion": "flame_rise", "pivot": "bottom_center", "accent": "#FDE047", "primary": "#EA580C", "secondary": "#E2E8F0"},
]


# ---------------------------------------------------------------------------
# 3D Point-Cloud Builders
# ---------------------------------------------------------------------------

def _add_wings(b: PointCloudBuilder, y_sh: float, span: float, height: float, col_in: str, col_out: str, n_per_wing: int = 420):
    for sgn in (-1.0, 1.0):
        t = b.rng.uniform(0.0, 1.0, n_per_wing)
        v = b.rng.uniform(0.0, 1.0, n_per_wing)
        x = sgn * (0.16 + span * (t ** 0.85))
        arch = np.sin(t * np.pi) * height * 0.45
        y = y_sh + arch + (v - 0.55) * height * (0.28 + 0.72 * np.sin(t * np.pi * 0.85))
        z = -0.18 - 0.16 * (t ** 1.3) + b.rng.normal(0.0, 0.02, n_per_wing)
        c0 = np.array([int(col_in[1:3], 16), int(col_in[3:5], 16), int(col_in[5:7], 16)], dtype=np.float32) / 255.0
        c1 = np.array([int(col_out[1:3], 16), int(col_out[3:5], 16), int(col_out[5:7], 16)], dtype=np.float32) / 255.0
        rgb = c0[None, :] * (1.0 - t[:, None]) + c1[None, :] * t[:, None]
        b.add(np.stack([x, y, z], axis=1), rgb, size=1.08)


def _add_tilted_ring(b: PointCloudBuilder, center, R: float, r: float, n: int, col: str, rx_deg: float, ry_deg: float, rz_deg: float = 0.0, size: float = 1.1):
    u = b.rng.uniform(0, 2 * np.pi, n)
    v = b.rng.uniform(0, 2 * np.pi, n)
    rr = r * b.rng.uniform(0.7, 1.0, n)
    x = (R + rr * np.cos(v)) * np.cos(u)
    y = rr * np.sin(v)
    z = (R + rr * np.cos(v)) * np.sin(u)
    pts = np.stack([x, y, z], axis=1).astype(np.float32)
    ax, ay, az = map(math.radians, (rx_deg, ry_deg, rz_deg))
    Rx = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]], dtype=np.float32)
    Ry = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]], dtype=np.float32)
    Rz = np.array([[math.cos(az), -math.sin(az), 0], [math.sin(az), math.cos(az), 0], [0, 0, 1]], dtype=np.float32)
    pts = pts @ (Rz @ Ry @ Rx).T + np.asarray(center, dtype=np.float32)[None, :]
    b.add(pts, col, size=size)


def build_gnostic_pointcloud(spec: dict[str, Any], seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    b = PointCloudBuilder(seed=seed)
    cid = spec["id"]
    p1, p2, acc = spec["primary"], spec["secondary"], spec["accent"]

    # ---------------- GROUP A: 10 SACRED ELEMENTS ----------------
    if cid == "eucharist_chalice_bread":
        # Golden fluted chalice (left-center)
        b.frustum(0.0, 0.14, 0.28, 0.28, 0.10, 0.10, 420, p1, cx=-0.24)
        b.tube((-0.24, 0.14, 0.0), (-0.24, 0.56, 0.0), 0.055, 0.055, 220, acc)
        b.ellipsoid((-0.24, 0.36, 0.0), (0.10, 0.07, 0.10), 180, acc, size=1.1)
        b.frustum(0.56, 1.05, 0.09, 0.09, 0.34, 0.34, 880, acc, cx=-0.24, pleats=12, pleat_amp=0.04, color_top="#FEF08A")
        b.disc((-0.24, 0.96, 0.0), 0.28, 0.03, 320, p2, axis="y", size=1.15)
        # Paten plate + scored unleavened bread loaf (right)
        b.disc((0.36, 0.04, 0.04), 0.38, 0.04, 380, p1, axis="y")
        b.ellipsoid((0.36, 0.16, 0.04), (0.28, 0.12, 0.24), 680, "#E2B478")
        b.tube((0.18, 0.27, 0.04), (0.54, 0.27, 0.04), 0.018, 0.018, 70, "#78350F")
        b.tube((0.36, 0.27, -0.12), (0.36, 0.27, 0.20), 0.018, 0.018, 70, "#78350F")

    elif cid == "coptic_codex_fragment":
        # Slanted open leather-bound papyrus codex with ragged torn edges & glowing Coptic lines
        b.box((-0.34, 0.22, 0.0), (0.34, 0.04, 0.44), 650, p2)
        b.box((0.34, 0.22, 0.0), (0.34, 0.04, 0.44), 650, p2)
        b.box((-0.32, 0.28, 0.0), (0.30, 0.03, 0.40), 750, p1)
        # Torn right page (shorter/jagged)
        b.box((0.28, 0.28, -0.05), (0.24, 0.03, 0.32), 550, p1)
        # Glowing Coptic script lines
        for z_ln in np.linspace(-0.30, 0.28, 8):
            b.tube((-0.56, 0.33, z_ln), (-0.08, 0.33, z_ln), 0.012, 0.012, 45, acc, size=1.2)
            if z_ln < 0.15:
                b.tube((0.08, 0.33, z_ln), (0.44, 0.33, z_ln), 0.012, 0.012, 35, acc, size=1.2)
        # Floating detached glowing fragment above torn edge
        b.box((0.52, 0.56, 0.22), (0.14, 0.015, 0.14), 220, acc, size=1.25)

    elif cid == "menorah_seven_lamp":
        # Stepped temple base + central shaft + 6 symmetrical curved branches + 7 flames
        b.frustum(0.0, 0.16, 0.42, 0.42, 0.14, 0.14, 480, p1)
        b.tube((0.0, 0.16, 0.0), (0.0, 1.56, 0.0), 0.042, 0.036, 360, acc)
        for rad_x, y_join in ((0.26, 0.92), (0.50, 0.72), (0.74, 0.52)):
            for sgn in (-1.0, 1.0):
                b.tube((0.0, y_join, 0.0), (sgn * rad_x, 1.54, 0.0), 0.028, 0.024, 240, acc, curve_offset=(sgn * rad_x * 0.75, -0.18, 0.0))
        for lx in (-0.74, -0.50, -0.26, 0.0, 0.26, 0.50, 0.74):
            b.ellipsoid((lx, 1.56, 0.0), (0.055, 0.035, 0.055), 55, p1)
            b.frustum(1.59, 1.84, 0.042, 0.042, 0.008, 0.008, 95, "#FEF08A", cx=lx, color_top=p2, size=1.35)

    elif cid == "demiurge_lion_serpent":
        # Coiling crimson-gold serpent body rising to a radiant lion-maned head (Yaldabaoth/Nebro/Saklas)
        t = np.linspace(0.0, 1.0, 1400)
        ang = t * 5.2 * np.pi
        rad = 0.58 * (1.0 - 0.72 * t)
        cx = rad * np.cos(ang)
        cz = rad * np.sin(ang)
        cy = t * 1.48
        # Thicken into serpent tube
        phi = b.rng.uniform(0, 2 * np.pi, len(t))
        rr = (0.12 - 0.04 * t) * b.rng.uniform(0.7, 1.0, len(t))
        sx = cx + rr * np.cos(phi)
        sy = cy + rr * np.sin(phi) * 0.5
        sz = cz + rr * np.sin(phi)
        b.add(np.stack([sx, sy, sz], axis=1), p1, size=1.08)
        # Lion head + fiery solar mane rays
        b.ellipsoid((0.0, 1.62, 0.05), (0.20, 0.21, 0.22), 520, p2, size=1.05)
        b.ellipsoid((-0.08, 1.65, 0.23), (0.035, 0.03, 0.02), 50, "#FEF08A", size=1.4)
        b.ellipsoid((0.08, 1.65, 0.23), (0.035, 0.03, 0.02), 50, "#FEF08A", size=1.4)
        for k in range(16):
            a = k * math.tau / 16
            b.tube((0.18 * math.cos(a), 1.62 + 0.18 * math.sin(a), 0.0), (0.48 * math.cos(a), 1.62 + 0.48 * math.sin(a), -0.05), 0.028, 0.008, 55, acc, size=1.2)

    elif cid == "four_luminaries_angels":
        # 4 cruciform winged angelic silhouettes orbiting a radiant center
        b.ellipsoid((0.0, 0.0, 0.0), (0.18, 0.18, 0.18), 320, "#FFFFFF", size=1.35)
        b.torus((0.0, 0.0, 0.0), 0.82, 0.022, 320, p2, axis="y", size=1.15)
        cols = ["#FDE047", "#38BDF8", "#34D399", "#C084FC"]
        for i, c_ang in enumerate(cols):
            ang = i * math.pi / 2 + math.pi / 4
            ax, az = 0.82 * math.cos(ang), 0.82 * math.sin(ang)
            b.frustum(-0.35, 0.28, 0.16, 0.16, 0.09, 0.09, 260, c_ang, cx=ax, cz=az)
            b.ellipsoid((ax, 0.40, az), (0.08, 0.09, 0.08), 110, "#FFFFFF", size=1.15)
            # Twin mini wings
            b.tube((ax, 0.22, az), (ax + 0.28 * math.cos(ang + 1.2), 0.42, az + 0.28 * math.sin(ang + 1.2)), 0.05, 0.015, 110, acc, size=1.1)
            b.tube((ax, 0.22, az), (ax + 0.28 * math.cos(ang - 1.2), 0.42, az + 0.28 * math.sin(ang - 1.2)), 0.05, 0.015, 110, acc, size=1.1)

    elif cid == "soul_spark_vessel":
        # Cracked clay amphora shell housing an intense golden-white pulsing soul spark
        b.frustum(0.0, 0.55, 0.24, 0.24, 0.48, 0.48, 820, p1, pleats=7, pleat_amp=0.05)
        b.frustum(0.55, 1.10, 0.48, 0.48, 0.22, 0.22, 720, p1)
        b.torus((0.0, 1.12, 0.0), 0.24, 0.04, 180, p1, axis="y")
        # Radiant divine spark core & ascending light filaments escaping the vessel
        b.ellipsoid((0.0, 0.62, 0.0), (0.22, 0.26, 0.22), 680, "#FFFFFF", size=1.35)
        b.ellipsoid((0.0, 0.62, 0.0), (0.34, 0.36, 0.34), 480, p2, size=1.18)
        for k in range(8):
            a = k * math.tau / 8
            b.tube((0.12 * math.cos(a), 0.80, 0.12 * math.sin(a)), (0.34 * math.cos(a), 1.65, 0.34 * math.sin(a)), 0.016, 0.008, 70, acc, size=1.25)

    elif cid == "judean_temple_arch":
        # Twin fluted Greco-Judean limestone columns + semicircular keystone arch
        for sgn in (-1.0, 1.0):
            cx = sgn * 0.85
            b.box((cx, 0.08, 0.0), (0.24, 0.08, 0.24), 220, p2)
            b.frustum(0.16, 1.48, 0.15, 0.15, 0.13, 0.13, 680, p1, cx=cx, pleats=12, pleat_amp=0.05)
            b.frustum(1.48, 1.64, 0.14, 0.14, 0.24, 0.24, 240, acc, cx=cx)
        # Semicircular arch span
        n_arch = 1100
        ang = b.rng.uniform(0.0, math.pi, n_arch)
        rad = b.rng.uniform(0.72, 0.98, n_arch)
        z = b.rng.uniform(-0.16, 0.16, n_arch)
        x = rad * np.cos(ang)
        y = 1.60 + rad * np.sin(ang) * 0.82
        b.add(np.stack([x, y, z], axis=1), p1, size=1.05)
        # Keystone glow accent
        b.box((0.0, 2.34, 0.0), (0.14, 0.16, 0.18), 220, acc, size=1.12)

    elif cid == "guest_chamber_table":
        # Stone doorway frame behind + low Passover banquet table with hanging oil lamp
        b.box((-0.95, 0.92, -0.38), (0.14, 0.92, 0.16), 420, p2)
        b.box((0.95, 0.92, -0.38), (0.14, 0.92, 0.16), 420, p2)
        b.box((0.0, 1.84, -0.38), (1.10, 0.14, 0.18), 460, p2)
        # Banquet table
        b.box((0.0, 0.56, 0.10), (0.82, 0.055, 0.36), 880, p1)
        for lx in (-0.68, 0.68):
            for lz in (-0.16, 0.36):
                b.box((lx, 0.28, lz), (0.055, 0.28, 0.055), 110, p1)
        # Hanging brass oil lamp in center
        b.tube((0.0, 1.72, 0.05), (0.0, 1.24, 0.05), 0.012, 0.012, 80, acc)
        b.ellipsoid((0.0, 1.18, 0.05), (0.14, 0.06, 0.14), 220, acc, size=1.2)
        b.ellipsoid((0.0, 1.28, 0.05), (0.06, 0.08, 0.06), 140, "#FEF08A", size=1.4)

    elif cid == "celestial_light_beam":
        # Volumetric vertical shaft of golden-white light piercing clouds with ascending motes
        b.frustum(0.0, 2.40, 0.62, 0.62, 0.26, 0.26, 1650, p1, color_top="#FFFFFF", size=1.15)
        b.frustum(0.0, 2.40, 0.22, 0.22, 0.10, 0.10, 950, "#FFFFFF", size=1.35)
        for ry in (0.15, 0.75, 1.45, 2.10):
            b.torus((0.0, ry, 0.0), 0.68 - ry * 0.15, 0.025, 190, p2, axis="y", size=1.2)

    elif cid == "zodiac_fate_cage":
        # 3 interlocking armillary/zodiac rings + 12 bright star-nodes forming a fate sphere
        _add_tilted_ring(b, (0, 0, 0), 0.92, 0.032, 650, p1, 0, 0, 0, size=1.1)
        _add_tilted_ring(b, (0, 0, 0), 0.92, 0.032, 650, p1, 60, 25, 0, size=1.1)
        _add_tilted_ring(b, (0, 0, 0), 0.92, 0.032, 650, acc, -60, 25, 0, size=1.1)
        _add_tilted_ring(b, (0, 0, 0), 0.62, 0.024, 420, p2, 23.5, 0, 0, size=1.15)
        for k in range(12):
            a = k * math.tau / 12
            b.ellipsoid((0.92 * math.cos(a), 0.0, 0.92 * math.sin(a)), (0.065, 0.065, 0.065), 65, p2, size=1.35)

    # ---------------- GROUP B: PLEROMA MONAD & LUMINARIES ----------------
    elif cid == "pleroma_monad_one":
        # Transcendent Pleroma Monad: pure blinding core + nested orthogonal light-spheres + 12 emanation rays
        b.ellipsoid((0, 0, 0), (0.28, 0.28, 0.28), 750, "#FFFFFF", size=1.45)
        b.ellipsoid((0, 0, 0), (0.50, 0.50, 0.50), 550, p1, size=1.2, shell=0.92)
        for rx, ry, rz, rad, col in (
            (0, 0, 0, 0.78, "#FFFFFF"),
            (90, 0, 0, 0.78, p1),
            (0, 0, 90, 0.78, p2),
            (45, 45, 0, 1.04, p1),
            (-45, 45, 0, 1.04, p2),
        ):
            _add_tilted_ring(b, (0, 0, 0), rad, 0.022, 340, col, rx, ry, rz, size=1.18)
        for k in range(12):
            a = k * math.tau / 12
            b.tube((0.30 * math.cos(a), 0.30 * math.sin(a), 0.0), (1.18 * math.cos(a), 1.18 * math.sin(a), 0.0), 0.018, 0.005, 55, "#FFFFFF", size=1.3)

    elif cid in ("aeon_barbelo_mother", "aeon_autogenes_christ", "luminary_harmozel", "luminary_oroiael", "luminary_daveithai", "luminary_eleleth"):
        # Radiant luminous Gnostic deity body (hovering slightly above ground)
        b.frustum(0.14, 1.02, 0.42, 0.32, 0.18, 0.15, 980, p1, pleats=12, pleat_amp=0.06, color_top=p2)
        b.frustum(1.02, 1.54, 0.18, 0.15, 0.25, 0.16, 620, p2, color_top="#FFFFFF")
        b.ellipsoid((0.0, 1.76, 0.0), (0.13, 0.16, 0.13), 380, "#FFFFFF", size=1.18)
        # Expressive revelation arms
        b.tube((-0.24, 1.48, 0.0), (-0.58, 1.38, 0.18), 0.06, 0.04, 190, p2)
        b.tube((0.24, 1.48, 0.0), (0.58, 1.38, 0.18), 0.06, 0.04, 190, p2)
        # Signature deity iconography
        if cid == "aeon_barbelo_mother":
            # Triple-ring crown + crescent mirror + flowing veil of liquid light
            for i, ry in enumerate((1.92, 2.02, 2.12)):
                b.torus((0.0, ry, 0.0), 0.22 - i * 0.04, 0.018, 140, acc, axis="y", size=1.2)
            b.ribbon_arc([(-0.68, 0.45, -0.10), (-0.56, 1.45, -0.16), (0.0, 2.05, -0.18), (0.56, 1.45, -0.16), (0.68, 0.45, -0.10)], 0.065, 520, acc, size=1.2)
            b.torus((0.0, 1.18, 0.22), 0.20, 0.02, 180, "#FFFFFF", axis="z", size=1.3)
        elif cid == "aeon_autogenes_christ":
            # 12-ray starburst mandala behind + pure prism light pillar
            b.torus((0.0, 1.68, -0.18), 0.56, 0.024, 320, p2, axis="z", size=1.25)
            for k in range(12):
                a = k * math.tau / 12
                b.tube((0.22 * math.cos(a), 1.68 + 0.22 * math.sin(a), -0.18), (0.84 * math.cos(a), 1.68 + 0.84 * math.sin(a), -0.18), 0.02, 0.006, 55, acc, size=1.3)
        elif cid == "luminary_harmozel":
            _add_wings(b, 1.44, 0.78, 0.72, "#FFFFFF", p1, 460)
            b.torus((0.0, 1.76, -0.16), 0.44, 0.022, 240, acc, axis="z", size=1.25)
            b.tube((0.58, 0.20, 0.18), (0.58, 2.12, 0.18), 0.022, 0.018, 200, acc, size=1.2)
        elif cid == "luminary_oroiael":
            _add_wings(b, 1.44, 0.72, 0.66, "#E0F2FE", p1, 420)
            _add_tilted_ring(b, (0.0, 1.68, -0.16), 0.52, 0.022, 260, acc, 35, 25, 0, size=1.2)
            _add_tilted_ring(b, (0.0, 1.68, -0.16), 0.52, 0.022, 260, p2, -35, 25, 0, size=1.2)
        elif cid == "luminary_daveithai":
            _add_wings(b, 1.44, 0.74, 0.68, "#ECFDF5", p1, 420)
            b.ellipsoid((0.0, 1.15, 0.24), (0.14, 0.14, 0.14), 220, "#FFFFFF", size=1.35)
            b.torus((0.0, 1.76, -0.16), 0.42, 0.02, 240, acc, axis="z", size=1.2)
        elif cid == "luminary_eleleth":
            _add_wings(b, 1.44, 0.80, 0.76, "#FDE68A", p1, 460)
            b.torus((0.0, 1.76, -0.16), 0.48, 0.024, 240, p2, axis="z", size=1.25)
            b.ellipsoid((0.0, 2.26, 0.0), (0.10, 0.10, 0.10), 140, "#FEF08A", size=1.4)

    # ---------------- GROUP C: SEVEN ARCHONS ----------------
    else:
        # Base armored archon torso & legs (except Yao serpent & Sabaoth dragon chariot)
        if cid == "archon_yao_serpent":
            # Serpentine lower body + armored chest + 7 cobra-hooded heads fanning behind
            t = np.linspace(0.0, 1.0, 950)
            ang = t * 3.8 * np.pi
            rad = 0.52 * (1.0 - 0.65 * t)
            phi = b.rng.uniform(0, 2 * np.pi, len(t))
            rr = 0.11 * b.rng.uniform(0.7, 1.0, len(t))
            b.add(np.stack([rad * np.cos(ang) + rr * np.cos(phi), t * 0.95 + rr * 0.3 * np.sin(phi), rad * np.sin(ang) + rr * np.sin(phi)], axis=1), p1, size=1.08)
            b.frustum(0.92, 1.48, 0.22, 0.16, 0.28, 0.18, 620, p1)
            b.torus((0.0, 1.66, -0.18), 0.52, 0.025, 240, acc, axis="z", size=1.2)
            for k in range(7):
                a = math.radians(-75 + k * 25)
                hx, hy = 0.46 * math.sin(a), 1.64 + 0.44 * math.cos(a)
                b.tube((0.0, 1.48, 0.0), (hx, hy, 0.04), 0.042, 0.028, 120, p2, curve_offset=(hx * 0.35, 0.10, 0.04))
                b.ellipsoid((hx, hy, 0.06), (0.07, 0.08, 0.07), 85, acc, size=1.22)
        elif cid == "archon_sabaoth_dragon":
            # Four-wheeled blazing Merkabah throne + dragon-headed winged archon
            for sx in (-0.48, 0.48):
                for sz in (-0.28, 0.28):
                    b.torus((sx, 0.24, sz), 0.22, 0.032, 160, p2, axis="x", size=1.2)
            b.box((0.0, 0.48, 0.0), (0.48, 0.08, 0.36), 420, p1)
            b.frustum(0.56, 1.42, 0.24, 0.20, 0.28, 0.18, 680, p1, color_top=acc)
            _add_wings(b, 1.32, 0.78, 0.68, p2, p1, 420)
            # Dragon head + twin horns
            b.ellipsoid((0.0, 1.62, 0.06), (0.14, 0.15, 0.22), 360, acc)
            for sgn in (-1.0, 1.0):
                b.tube((sgn * 0.09, 1.72, 0.0), (sgn * 0.26, 2.02, -0.10), 0.03, 0.01, 95, p2, size=1.15)
        else:
            # Towering armored archon body
            b.tube((-0.14, 0.0, 0.0), (-0.12, 0.88, 0.0), 0.09, 0.105, 300, p2)
            b.tube((0.14, 0.0, 0.0), (0.12, 0.88, 0.0), 0.09, 0.105, 300, p2)
            b.frustum(0.62, 1.46, 0.28, 0.22, 0.30, 0.20, 880, p1, pleats=8, pleat_amp=0.05)
            b.ellipsoid((-0.34, 1.42, 0.0), (0.13, 0.11, 0.13), 160, p2)
            b.ellipsoid((0.34, 1.42, 0.0), (0.13, 0.11, 0.13), 160, p2)
            b.tube((-0.32, 1.38, 0.0), (-0.48, 1.02, 0.18), 0.065, 0.05, 180, p1)
            b.tube((0.32, 1.38, 0.0), (0.48, 1.18, 0.20), 0.065, 0.05, 180, p1)

            if cid == "archon_athoth_sheep":
                # Ram/Sheep head with curled Saturnian horns + tilted planetary ring
                b.ellipsoid((0.0, 1.66, 0.04), (0.14, 0.16, 0.18), 340, p2)
                for sgn in (-1.0, 1.0):
                    b.torus((sgn * 0.20, 1.72, 0.02), 0.11, 0.032, 160, acc, axis="x", size=1.18)
                _add_tilted_ring(b, (0.0, 1.56, -0.06), 0.62, 0.026, 320, acc, 22, 0, -14, size=1.2)
            elif cid == "archon_eloaios_donkey":
                # Tall pointed donkey ears + lightning scepter
                b.ellipsoid((0.0, 1.66, 0.05), (0.13, 0.16, 0.20), 340, p2)
                for sgn in (-1.0, 1.0):
                    b.tube((sgn * 0.08, 1.78, 0.0), (sgn * 0.20, 2.18, -0.04), 0.042, 0.016, 120, acc, size=1.12)
                b.tube((0.50, 0.10, 0.20), (0.50, 2.08, 0.20), 0.024, 0.024, 200, acc, size=1.2)
            elif cid == "archon_astaphaios_hyena":
                # Jagged hyena snout & dorsal mane spikes + iron glaive
                b.ellipsoid((0.0, 1.66, 0.08), (0.14, 0.14, 0.22), 340, p2)
                for k in range(5):
                    b.tube((0.0, 1.74 + k * 0.03, 0.02 - k * 0.05), (0.0, 1.98 + k * 0.02, -0.08 - k * 0.06), 0.03, 0.008, 55, acc, size=1.2)
                b.tube((0.50, 0.05, 0.20), (0.50, 2.16, 0.20), 0.024, 0.02, 200, p2)
                b.box((0.58, 1.96, 0.20), (0.10, 0.18, 0.02), 140, acc, size=1.25)
            elif cid == "archon_adonin_ape":
                # Broad ape brow ridge + twin brass keys + mist ring
                b.ellipsoid((0.0, 1.65, 0.05), (0.17, 0.15, 0.16), 360, p2)
                b.box((0.0, 1.72, 0.16), (0.14, 0.04, 0.05), 110, acc)
                b.torus((0.0, 0.35, 0.0), 0.60, 0.03, 240, acc, axis="y", size=1.18)
                b.tube((0.48, 1.18, 0.20), (0.48, 1.66, 0.20), 0.02, 0.02, 95, p2, size=1.15)
                b.torus((0.48, 1.72, 0.20), 0.08, 0.018, 85, acc, axis="z", size=1.25)
            elif cid == "archon_sabbataios_flame":
                # Blazing fire-head + lunar crescent halo behind
                b.frustum(1.52, 2.16, 0.18, 0.18, 0.02, 0.02, 560, p1, color_top=acc, size=1.3)
                b.torus((0.0, 1.78, -0.14), 0.44, 0.028, 260, p2, axis="z", size=1.22)

    return b.build()


# ---------------------------------------------------------------------------
# 2D Pixel-Art Builder (40x48 RGBA + 4-Frame Animated Sheet)
# ---------------------------------------------------------------------------

def build_gnostic_pixel_frame(spec: dict[str, Any], frame_idx: int = 0) -> np.ndarray:
    w, h = 40, 48
    img = np.zeros((h, w, 4), dtype=np.uint8)
    p1 = hex_rgba255(spec["primary"])
    p1_hi = shade_rgba(p1, 1.25)
    p1_sh = shade_rgba(p1, 0.72)
    p2 = hex_rgba255(spec["secondary"])
    acc = hex_rgba255(spec["accent"])
    white = (255, 255, 255, 255)
    cid = spec["id"]

    bob = [0, -1, 0, 1][frame_idx % 4]
    cx = 20

    if cid == "eucharist_chalice_bread":
        _px_rect(img, 10, 38, 18, 41, p1)
        _px_rect(img, 13, 28, 15, 38, acc)
        _px_circle(img, 14, 21, 6.0, 6.5, acc)
        _px_rect(img, 9, 17, 19, 20, p2)
        _px_rect(img, 23, 38, 35, 41, p1)
        _px_circle(img, 29, 34, 5.5, 3.8, (226, 180, 120, 255))
        _px_line(img, 26, 34, 32, 34, (120, 53, 15, 255), 1)
    elif cid == "coptic_codex_fragment":
        _px_rect(img, 6, 18 + bob, 19, 38 + bob, p2)
        _px_rect(img, 21, 20 + bob, 33, 38 + bob, p2)
        _px_rect(img, 8, 20 + bob, 18, 36 + bob, p1)
        _px_rect(img, 22, 22 + bob, 30, 35 + bob, p1)
        for yy in range(22, 35, 3):
            _px_line(img, 10, yy + bob, 16, yy + bob, acc, 1)
        _px_rect(img, 29, 11 - bob, 35, 16 - bob, acc)
    elif cid == "menorah_seven_lamp":
        _px_rect(img, 14, 38, 26, 42, p1)
        _px_line(img, cx, 14, cx, 38, acc, 2)
        for dx, yj in ((4, 28), (8, 24), (12, 20)):
            _px_line(img, cx - dx, 14, cx - dx, yj, acc, 1)
            _px_line(img, cx - dx, yj, cx, yj + 3, acc, 1)
            _px_line(img, cx + dx, 14, cx + dx, yj, acc, 1)
            _px_line(img, cx + dx, yj, cx, yj + 3, acc, 1)
        for dx in (-12, -8, -4, 0, 4, 8, 12):
            _px_rect(img, cx + dx - 1, 9 + (bob if dx % 8 == 0 else -bob), cx + dx + 1, 13, (254, 240, 138, 255))
    elif cid == "demiurge_lion_serpent":
        for row in range(18):
            ox = int(math.sin(row * 0.6 + frame_idx) * 5)
            _px_circle(img, cx + ox, 40 - row, 4.0, 2.2, p1)
        _px_circle(img, cx, 16 + bob, 7.5, 7.5, acc)
        _px_circle(img, cx, 16 + bob, 4.8, 5.0, p2)
        _px_set(img, cx - 2, 15 + bob, white)
        _px_set(img, cx + 2, 15 + bob, white)
    elif cid == "four_luminaries_angels":
        _px_circle(img, cx, 24, 4.0, 4.0, white)
        cols = [(253, 224, 71, 255), (56, 189, 248, 255), (52, 211, 153, 255), (192, 132, 252, 255)]
        for (ax, ay), cc in zip([(10, 13), (30, 13), (10, 34), (30, 34)], cols):
            _px_rect(img, ax - 2, ay + bob, ax + 2, ay + 6 + bob, cc)
            _px_circle(img, ax, ay - 2 + bob, 2.2, 2.2, white)
            _px_line(img, ax - 5, ay + 1 + bob, ax + 5, ay + 1 + bob, acc, 1)
    elif cid == "soul_spark_vessel":
        _px_circle(img, cx, 30, 9.0, 10.0, p1)
        _px_rect(img, cx - 5, 17, cx + 5, 22, p1_sh)
        _px_circle(img, cx, 29 + bob, 4.5, 5.0, p2)
        _px_circle(img, cx, 29 + bob, 2.2, 2.5, white)
        _px_line(img, cx, 8 + bob, cx, 19, acc, 1)
    elif cid == "judean_temple_arch":
        _px_rect(img, 7, 18, 12, 42, p1)
        _px_rect(img, 28, 18, 33, 42, p1)
        for ang in np.linspace(0, math.pi, 32):
            _px_circle(img, int(cx + 11 * math.cos(ang)), int(19 - 10 * math.sin(ang)), 2.2, 2.2, p1)
        _px_rect(img, cx - 2, 7, cx + 2, 12, acc)
    elif cid == "guest_chamber_table":
        _px_rect(img, 5, 8, 8, 42, p2)
        _px_rect(img, 32, 8, 35, 42, p2)
        _px_rect(img, 5, 8, 35, 11, p2)
        _px_rect(img, 9, 28, 31, 31, p1)
        _px_rect(img, 11, 31, 13, 42, p1)
        _px_rect(img, 27, 31, 29, 42, p1)
        _px_line(img, cx, 11, cx, 20, acc, 1)
        _px_circle(img, cx, 21 + bob, 2.5, 2.2, (254, 240, 138, 255))
    elif cid == "celestial_light_beam":
        for row in range(6, 43):
            hw = 3 + int((row - 6) * 0.22)
            _px_rect(img, cx - hw, row, cx + hw, row, p1)
            _px_rect(img, cx - max(1, hw // 2), row, cx + max(1, hw // 2), row, white)
        _px_line(img, cx - 10, 38 - bob, cx + 10, 38 - bob, p2, 1)
    elif cid == "zodiac_fate_cage":
        for ang in np.linspace(0, 2 * math.pi, 40):
            _px_set(img, int(cx + 13 * math.cos(ang)), int(24 + 13 * math.sin(ang)), p1)
            _px_set(img, int(cx + 13 * math.cos(ang)), int(24 + 6 * math.sin(ang)), acc)
            _px_set(img, int(cx + 6 * math.cos(ang)), int(24 + 13 * math.sin(ang)), p1)
        for k in range(8):
            a = k * math.tau / 8 + frame_idx * 0.15
            _px_circle(img, int(cx + 13 * math.cos(a)), int(24 + 13 * math.sin(a)), 1.3, 1.3, p2)
    elif cid == "pleroma_monad_one":
        for ang in np.linspace(0, 2 * math.pi, 48):
            _px_set(img, int(cx + 14 * math.cos(ang)), int(24 + 14 * math.sin(ang)), p2)
            _px_set(img, int(cx + 10 * math.cos(ang)), int(24 + 10 * math.sin(ang)), p1)
        for k in range(8):
            a = k * math.tau / 8 + frame_idx * 0.12
            _px_line(img, cx, 24, int(cx + 16 * math.cos(a)), int(24 + 16 * math.sin(a)), p1, 1)
        _px_circle(img, cx, 24, 5.5, 5.5, white)
    elif spec["group"] == "pleroma_deities":
        hy = 14 + bob
        # Radiant halo + wings + luminous robed deity
        for ang in np.linspace(0, 2 * math.pi, 36):
            _px_set(img, int(cx + 9 * math.cos(ang)), int(hy + 9 * math.sin(ang)), acc)
        _px_line(img, cx - 5, hy + 7, cx - 15, hy + 2, p1, 3)
        _px_line(img, cx + 5, hy + 7, cx + 15, hy + 2, p1, 3)
        for row in range(22):
            hw = 4 + (1 if row > 8 else 0) + (2 if row > 15 else 0)
            _px_rect(img, cx - hw, hy + 6 + row, cx + hw, hy + 6 + row, p1 if row > 9 else p2)
        _px_circle(img, cx, hy, 4.0, 4.2, white)
        _px_line(img, cx - 5, hy + 9, cx - 10, hy + 11, p2, 2)
        _px_line(img, cx + 5, hy + 9, cx + 10, hy + 11, p2, 2)
    else:
        # Seven Archons
        hy = 15 + bob
        if cid == "archon_sabaoth_dragon":
            _px_circle(img, cx - 8, 39, 4.0, 4.0, p2)
            _px_circle(img, cx + 8, 39, 4.0, 4.0, p2)
            _px_line(img, cx - 5, hy + 7, cx - 15, hy + 2, p2, 3)
            _px_line(img, cx + 5, hy + 7, cx + 15, hy + 2, p2, 3)
        elif cid == "archon_yao_serpent":
            for k in range(5):
                ox = (k - 2) * 5
                _px_circle(img, cx + ox, hy - 5 + abs(k - 2), 2.2, 2.2, acc)
        # Armored body
        _px_rect(img, cx - 6, hy + 6, cx + 6, hy + 25, p1)
        _px_rect(img, cx - 8, hy + 6, cx - 5, hy + 10, p2)
        _px_rect(img, cx + 5, hy + 6, cx + 8, hy + 10, p2)
        _px_circle(img, cx, hy, 4.5, 4.5, acc if cid == "archon_sabbataios_flame" else p2)
        _px_set(img, cx - 2, hy, (254, 240, 138, 255))
        _px_set(img, cx + 2, hy, (254, 240, 138, 255))
        if cid == "archon_athoth_sheep":
            _px_circle(img, cx - 6, hy - 1, 2.5, 2.5, acc)
            _px_circle(img, cx + 6, hy - 1, 2.5, 2.5, acc)
        elif cid == "archon_eloaios_donkey":
            _px_line(img, cx - 3, hy - 4, cx - 5, hy - 11, acc, 2)
            _px_line(img, cx + 3, hy - 4, cx + 5, hy - 11, acc, 2)
        elif cid == "archon_astaphaios_hyena":
            _px_line(img, cx + 10, hy - 7, cx + 10, hy + 25, p2, 1)
            _px_rect(img, cx + 10, hy - 6, cx + 14, hy - 1, acc)
        elif cid == "archon_sabbataios_flame":
            _px_rect(img, cx - 3, hy - 9, cx + 3, hy - 3, acc)

    return _add_pixel_outline(img)


# ---------------------------------------------------------------------------
# Main Seeding Pipeline
# ---------------------------------------------------------------------------

def main():
    store = ElementAssetStore()
    sprite_root = PROJ_ROOT / "assets" / "sprites" / "gnostic"
    sprite_root.mkdir(parents=True, exist_ok=True)

    catalog_entries: list[dict[str, Any]] = []
    print(f"[seed_gnostic] Building {len(GNOSTIC_SPECS)} Gnostic/Pleroma/Archon/Sacred assets (3D point-cloud + 2D pixel-art)...")

    for idx, spec in enumerate(GNOSTIC_SPECS):
        cid = spec["id"]
        grp = spec["group"]
        seed = 9000 + idx * 131

        xyz, rgb, sz = build_gnostic_pointcloud(spec, seed=seed)
        if spec["pivot"] == "center":
            xyz[:, 1] -= 0.5 * (float(xyz[:, 1].min()) + float(xyz[:, 1].max()))

        tags = ["gnostic", grp, spec["group_zh"], spec["category"], cid]
        meta = store.save_element(
            element_id=cid,
            xyz=xyz,
            rgb=rgb,
            size=sz,
            category=spec["category"],
            model_type="point_cloud",
            default_motion=spec["motion"],
            description=f"{spec['group_zh']}：{spec['name_zh']} ({spec['name_en']})",
            tags=tags,
            pivot=spec["pivot"],
            author="vibe_gnostic_pack_v7_2",
            version="1.0.0",
        )

        # Save 2D pixel sprite + 4-frame sheet
        grp_dir = sprite_root / grp
        grp_dir.mkdir(parents=True, exist_ok=True)
        frames = [build_gnostic_pixel_frame(spec, f) for f in range(4)]
        single_path = grp_dir / f"{cid}.png"
        sheet_path = grp_dir / f"{cid}_sheet.png"
        Image.fromarray(frames[0], mode="RGBA").save(single_path)
        Image.fromarray(np.concatenate(frames, axis=1), mode="RGBA").save(sheet_path)

        catalog_entries.append({
            "id": cid,
            "group": grp,
            "group_zh": spec["group_zh"],
            "name_zh": spec["name_zh"],
            "name_en": spec["name_en"],
            "category": spec["category"],
            "default_motion": spec["motion"],
            "point_cloud": {
                "element_id": cid,
                "npz_path": f"assets/elements/{cid}.npz",
                "point_count": int(len(xyz)),
                "bounds": {"min": meta.get("bounds_min"), "max": meta.get("bounds_max")},
            },
            "pixel": {
                "sprite_path": str(single_path.relative_to(PROJ_ROOT)),
                "sheet_path": str(sheet_path.relative_to(PROJ_ROOT)),
                "frame_size": [40, 48],
                "frames": 4,
            },
            "palette": {"primary": spec["primary"], "secondary": spec["secondary"], "accent": spec["accent"]},
        })

    cat_path = PROJ_ROOT / "assets" / "gnostic_catalog.json"
    with open(cat_path, "w", encoding="utf-8") as f:
        json.dump({
            "schema_version": "1.0",
            "total_assets": len(catalog_entries),
            "groups": ["sacred_elements", "pleroma_deities", "seven_archons"],
            "assets": catalog_entries,
        }, f, ensure_ascii=False, indent=2)

    print(f"[seed_gnostic] Done! Total={len(catalog_entries)} saved to assets/elements/ & assets/sprites/gnostic/")


if __name__ == "__main__":
    main()
