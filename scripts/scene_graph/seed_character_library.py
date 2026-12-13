#!/usr/bin/env python3
"""
Vibe Engine v7.0 — Multicultural Character Library Generator (35 Point-Cloud + 35 Pixel-Art)
===========================================================================================
Generates 35 distinct cultural character archetypes across 5 styles (7 each):
  - middle_eastern (中东风格): 7 characters
  - hebrew         (希伯来风格): 7 characters
  - european       (欧洲风格): 7 characters
  - east_asian     (东亚风格): 7 characters
  - indian         (印度风格): 7 characters

Each character is built in BOTH modalities:
  1. 3D Point-Cloud (.npz + .meta.json in assets/elements/, registered in index.json)
     - 3,200~4,400 sculpted 3D points per character, Y-up, bottom_center pivot (y=0.0)
     - Distinct silhouettes, cultural headgear, robes/armor, props/weapons, poses
  2. 2D Pixel-Art Sprite (32x48 RGBA + 4-frame 128x48 animated spritesheet in assets/sprites/characters/)
     - Handcrafted-style 1px dark outline + 3-tone shading + cultural headgear/garments/props

Also writes assets/sprites/characters/index.json and assets/character_pool.json
for instant random selection in both videos and games.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PROJ_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJ_ROOT / "scripts"))

from scene_graph.asset_store import ElementAssetStore


# ---------------------------------------------------------------------------
# Color helpers
# ---------------------------------------------------------------------------

def hex_rgb01(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float32) / 255.0


def hex_rgba255(h: str, a: int = 255) -> tuple[int, int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def shade_rgba(col: tuple[int, int, int, int], factor: float) -> tuple[int, int, int, int]:
    r, g, b, a = col
    return (
        max(0, min(255, int(r * factor))),
        max(0, min(255, int(g * factor))),
        max(0, min(255, int(b * factor))),
        a,
    )


# ---------------------------------------------------------------------------
# 3D Point-Cloud Primitives
# ---------------------------------------------------------------------------

class PointCloudBuilder:
    def __init__(self, seed: int = 42):
        self.rng = np.random.default_rng(seed)
        self._xyz: list[np.ndarray] = []
        self._rgb: list[np.ndarray] = []
        self._size: list[np.ndarray] = []

    def add(self, xyz: np.ndarray, color: str | np.ndarray, size: float = 1.0, jitter_rgb: float = 0.05):
        xyz = np.asarray(xyz, dtype=np.float32)
        if len(xyz) == 0:
            return
        n = len(xyz)
        col = hex_rgb01(color) if isinstance(color, str) else np.asarray(color, dtype=np.float32)
        if col.ndim == 1:
            rgb = np.tile(col, (n, 1))
        else:
            rgb = col.astype(np.float32)
        if jitter_rgb > 0:
            rgb = np.clip(rgb + self.rng.normal(0.0, jitter_rgb, rgb.shape).astype(np.float32), 0.0, 1.0)
        sz = np.full((n,), float(size), dtype=np.float32) * self.rng.uniform(0.85, 1.15, n).astype(np.float32)
        self._xyz.append(xyz)
        self._rgb.append(rgb)
        self._size.append(sz)

    def ellipsoid(self, center, radii, n: int, color: str, size: float = 1.0, shell: float = 0.85):
        u = self.rng.uniform(0, 1, n)
        v = self.rng.uniform(0, 1, n)
        theta = 2 * np.pi * u
        phi = np.arccos(2 * v - 1)
        r = self.rng.uniform(shell, 1.0, n) ** (1.0 / 3.0)
        x = r * np.sin(phi) * np.cos(theta) * radii[0] + center[0]
        y = r * np.cos(phi) * radii[1] + center[1]
        z = r * np.sin(phi) * np.sin(theta) * radii[2] + center[2]
        self.add(np.stack([x, y, z], axis=1), color, size)

    def frustum(
        self, y0: float, y1: float, rx0: float, rz0: float, rx1: float, rz1: float,
        n: int, color: str, cx: float = 0.0, cz: float = 0.0,
        pleats: int = 0, pleat_amp: float = 0.0, size: float = 1.0,
        color_top: str | None = None,
    ):
        t = self.rng.uniform(0.0, 1.0, n)
        ang = self.rng.uniform(0.0, 2 * np.pi, n)
        shell = self.rng.uniform(0.86, 1.0, n)
        rx = (rx0 + (rx1 - rx0) * t) * shell
        rz = (rz0 + (rz1 - rz0) * t) * shell
        if pleats > 0 and pleat_amp > 0:
            wave = 1.0 + pleat_amp * np.sin(pleats * ang) * (1.0 - 0.5 * t)
            rx = rx * wave
            rz = rz * wave
        x = cx + rx * np.cos(ang)
        y = y0 + (y1 - y0) * t
        z = cz + rz * np.sin(ang)
        if color_top is not None:
            c0 = hex_rgb01(color)
            c1 = hex_rgb01(color_top)
            rgb = c0[None, :] * (1.0 - t[:, None]) + c1[None, :] * t[:, None]
            self.add(np.stack([x, y, z], axis=1), rgb, size)
        else:
            self.add(np.stack([x, y, z], axis=1), color, size)

    def tube(self, p0, p1, r0: float, r1: float, n: int, color: str, size: float = 1.0, curve_offset=None):
        p0 = np.asarray(p0, dtype=np.float32)
        p1 = np.asarray(p1, dtype=np.float32)
        t = self.rng.uniform(0.0, 1.0, n)
        if curve_offset is not None:
            pm = 0.5 * (p0 + p1) + np.asarray(curve_offset, dtype=np.float32)
            pts = ((1 - t) ** 2)[:, None] * p0 + (2 * (1 - t) * t)[:, None] * pm + (t ** 2)[:, None] * p1
            tang = p1 - p0
        else:
            pts = p0[None, :] + t[:, None] * (p1 - p0)[None, :]
            tang = p1 - p0
        tn = float(np.linalg.norm(tang))
        tang = tang / tn if tn > 1e-6 else np.array([0, 1, 0], dtype=np.float32)
        ref = np.array([0, 0, 1], dtype=np.float32) if abs(tang[2]) < 0.85 else np.array([1, 0, 0], dtype=np.float32)
        u = np.cross(tang, ref)
        u /= max(1e-6, float(np.linalg.norm(u)))
        v = np.cross(tang, u)
        ang = self.rng.uniform(0.0, 2 * np.pi, n)
        rad = (r0 + (r1 - r0) * t) * self.rng.uniform(0.75, 1.0, n)
        xyz = pts + (rad * np.cos(ang))[:, None] * u[None, :] + (rad * np.sin(ang))[:, None] * v[None, :]
        self.add(xyz, color, size)

    def torus(self, center, R: float, r: float, n: int, color: str, axis: str = "y", size: float = 1.0):
        u = self.rng.uniform(0, 2 * np.pi, n)
        v = self.rng.uniform(0, 2 * np.pi, n)
        rr = r * self.rng.uniform(0.7, 1.0, n)
        a = (R + rr * np.cos(v)) * np.cos(u)
        b = (R + rr * np.cos(v)) * np.sin(u)
        c = rr * np.sin(v)
        if axis == "y":
            xyz = np.stack([a + center[0], c + center[1], b + center[2]], axis=1)
        elif axis == "z":
            xyz = np.stack([a + center[0], b + center[1], c + center[2]], axis=1)
        else:
            xyz = np.stack([c + center[0], a + center[1], b + center[2]], axis=1)
        self.add(xyz, color, size)

    def disc(self, center, radius: float, thickness: float, n: int, color: str, axis: str = "z", size: float = 1.0):
        r = radius * np.sqrt(self.rng.uniform(0.0, 1.0, n))
        ang = self.rng.uniform(0.0, 2 * np.pi, n)
        th = self.rng.uniform(-0.5 * thickness, 0.5 * thickness, n)
        a = r * np.cos(ang)
        b = r * np.sin(ang)
        if axis == "z":
            xyz = np.stack([a + center[0], b + center[1], th + center[2]], axis=1)
        elif axis == "y":
            xyz = np.stack([a + center[0], th + center[1], b + center[2]], axis=1)
        else:
            xyz = np.stack([th + center[0], a + center[1], b + center[2]], axis=1)
        self.add(xyz, color, size)

    def box(self, center, half_ext, n: int, color: str, size: float = 1.0):
        x = self.rng.uniform(-half_ext[0], half_ext[0], n) + center[0]
        y = self.rng.uniform(-half_ext[1], half_ext[1], n) + center[1]
        z = self.rng.uniform(-half_ext[2], half_ext[2], n) + center[2]
        self.add(np.stack([x, y, z], axis=1), color, size)

    def ribbon_arc(self, pts_ctrl, width: float, n: int, color: str, size: float = 1.05):
        pts_ctrl = np.asarray(pts_ctrl, dtype=np.float32)
        m = len(pts_ctrl) - 1
        t = self.rng.uniform(0.0, float(m), n)
        seg = np.clip(t.astype(int), 0, m - 1)
        frac = (t - seg)[:, None]
        base = pts_ctrl[seg] * (1.0 - frac) + pts_ctrl[seg + 1] * frac
        off = self.rng.uniform(-width, width, (n, 3)).astype(np.float32)
        off[:, 2] *= 0.4
        self.add(base + off, color, size)

    def build(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        xyz = np.concatenate(self._xyz, axis=0)
        rgb = np.concatenate(self._rgb, axis=0)
        sz = np.concatenate(self._size, axis=0)
        # Normalize bottom flush to y = 0.0 and center X/Z around 0
        min_y = float(xyz[:, 1].min())
        xyz[:, 1] -= min_y
        return xyz, rgb, sz


# ---------------------------------------------------------------------------
# 35 Character Definitions (5 Styles x 7 Archetypes)
# ---------------------------------------------------------------------------

CHARACTER_SPECS: list[dict[str, Any]] = [
    # ======================== 1. MIDDLE EASTERN (中东风格) ========================
    {
        "id": "me_desert_nomad", "style": "middle_eastern", "style_zh": "中东风格",
        "name_zh": "沙漠游牧行者", "name_en": "Desert Nomad",
        "motion": "figure_walk_sway",
        "skin": "#D9A47C", "primary": "#C9955A", "secondary": "#7A3E26", "accent": "#E8C58B", "trim": "#2D241E",
        "headgear": "keffiyeh", "garment": "desert_cloak", "pose": "staff_stride", "prop": "walking_staff",
        "beard": "short", "aura": None,
    },
    {
        "id": "me_sufi_dervish", "style": "middle_eastern", "style_zh": "中东风格",
        "name_zh": "苏菲旋转托钵僧", "name_en": "Sufi Whirling Dervish",
        "motion": "vortex_spin",
        "skin": "#D6A17E", "primary": "#F4EFE6", "secondary": "#C59B47", "accent": "#FFE5A3", "trim": "#8B5A2B",
        "headgear": "sikke_hat", "garment": "whirling_skirt", "pose": "whirling_arms", "prop": None,
        "beard": "short", "aura": "whirl_ring",
    },
    {
        "id": "me_persian_magi", "style": "middle_eastern", "style_zh": "中东风格",
        "name_zh": "波斯祆教祭司", "name_en": "Persian Magi",
        "motion": "figure_walk_sway",
        "skin": "#D8A582", "primary": "#EAE3D2", "secondary": "#B45309", "accent": "#FBBF24", "trim": "#7C2D12",
        "headgear": "persian_tiara", "garment": "ceremonial_robe", "pose": "censer_hold", "prop": "fire_censer",
        "beard": "long", "aura": "flame_sparks",
    },
    {
        "id": "me_caliphate_scholar", "style": "middle_eastern", "style_zh": "中东风格",
        "name_zh": "智慧宫天文学者", "name_en": "House of Wisdom Scholar",
        "motion": "figure_walk_sway",
        "skin": "#CFA07B", "primary": "#1E3A5F", "secondary": "#D4AF37", "accent": "#38BDF8", "trim": "#F3E5AB",
        "headgear": "turban_large", "garment": "wide_kaftan", "pose": "astrolabe_gaze", "prop": "astrolabe",
        "beard": "pointed", "aura": None,
    },
    {
        "id": "me_mamluk_warrior", "style": "middle_eastern", "style_zh": "中东风格",
        "name_zh": "马穆鲁克弯刀武士", "name_en": "Mamluk Scimitar Warrior",
        "motion": "figure_walk_sway",
        "skin": "#C9926A", "primary": "#991B1B", "secondary": "#CBD5E1", "accent": "#F59E0B", "trim": "#475569",
        "headgear": "spired_helm", "garment": "lamellar_armor", "pose": "sword_shield", "prop": "scimitar_shield",
        "beard": "short", "aura": None,
    },
    {
        "id": "me_palace_dancer", "style": "middle_eastern", "style_zh": "中东风格",
        "name_zh": "宫廷纱幔舞者", "name_en": "Palace Veil Dancer",
        "motion": "figure_walk_sway",
        "skin": "#DCA884", "primary": "#0D9488", "secondary": "#F59E0B", "accent": "#5EEAD4", "trim": "#FDE68A",
        "headgear": "crescent_diadem", "garment": "harem_veil", "pose": "dance_sway", "prop": "silk_veil",
        "beard": None, "aura": None,
    },
    {
        "id": "me_caravan_merchant", "style": "middle_eastern", "style_zh": "中东风格",
        "name_zh": "丝路驼队商主", "name_en": "Silk Road Merchant",
        "motion": "figure_walk_sway",
        "skin": "#CA946C", "primary": "#6D28D9", "secondary": "#D97706", "accent": "#FCD34D", "trim": "#4C1D95",
        "headgear": "turban_wide", "garment": "fur_mantle", "pose": "scales_hold", "prop": "balance_scales",
        "beard": "full", "aura": None,
    },

    # ======================== 2. HEBREW (希伯来风格) ========================
    {
        "id": "hb_high_priest", "style": "hebrew", "style_zh": "希伯来风格",
        "name_zh": "圣殿大祭司", "name_en": "Temple High Priest",
        "motion": "figure_walk_sway",
        "skin": "#DFB08C", "primary": "#1D4ED8", "secondary": "#F8FAFC", "accent": "#FBBF24", "trim": "#DC2626",
        "headgear": "priest_mitre", "garment": "ephod_breastplate", "pose": "priestly_blessing", "prop": "hoshen_gems",
        "beard": "long", "aura": "gold_halo",
    },
    {
        "id": "hb_wilderness_prophet", "style": "hebrew", "style_zh": "希伯来风格",
        "name_zh": "旷野先知", "name_en": "Wilderness Prophet",
        "motion": "figure_walk_sway",
        "skin": "#CE9D78", "primary": "#78533A", "secondary": "#A68A64", "accent": "#FDE68A", "trim": "#4A3222",
        "headgear": "wild_hair", "garment": "camel_mantle", "pose": "prophecy_point", "prop": "gnarled_staff",
        "beard": "long", "aura": None,
    },
    {
        "id": "hb_torah_scribe", "style": "hebrew", "style_zh": "希伯来风格",
        "name_zh": "律法经文抄写士", "name_en": "Torah Scribe",
        "motion": "figure_walk_sway",
        "skin": "#E2B592", "primary": "#F1F5F9", "secondary": "#1E3A8A", "accent": "#F59E0B", "trim": "#94A3B8",
        "headgear": "tallit_hood", "garment": "tallit_robe", "pose": "scroll_read", "prop": "torah_scroll",
        "beard": "full", "aura": None,
    },
    {
        "id": "hb_levite_harpist", "style": "hebrew", "style_zh": "希伯来风格",
        "name_zh": "利未竖琴乐师", "name_en": "Levite Harpist",
        "motion": "figure_walk_sway",
        "skin": "#DDB08C", "primary": "#EFEAE0", "secondary": "#3730A3", "accent": "#FBBF24", "trim": "#B45309",
        "headgear": "headband", "garment": "linen_tunic", "pose": "harp_play", "prop": "kinnor_harp",
        "beard": "short", "aura": None,
    },
    {
        "id": "hb_maccabee_sentinel", "style": "hebrew", "style_zh": "希伯来风格",
        "name_zh": "马加比圣殿卫士", "name_en": "Maccabee Sentinel",
        "motion": "figure_walk_sway",
        "skin": "#D19E79", "primary": "#92400E", "secondary": "#D97706", "accent": "#FDE047", "trim": "#451A03",
        "headgear": "bronze_helm", "garment": "scale_cuirass", "pose": "spear_guard", "prop": "spear_shield",
        "beard": "short", "aura": None,
    },
    {
        "id": "hb_essene_mystic", "style": "hebrew", "style_zh": "希伯来风格",
        "name_zh": "艾赛尼苦修隐士", "name_en": "Essene Mystic",
        "motion": "levitate_orbit",
        "skin": "#DFB493", "primary": "#F8FAFC", "secondary": "#CBD5E1", "accent": "#FEF08A", "trim": "#94A3B8",
        "headgear": "white_hood", "garment": "ascetic_robe", "pose": "lamp_hold", "prop": "oil_lamp_jar",
        "beard": "long", "aura": "soft_glow",
    },
    {
        "id": "hb_shofar_herald", "style": "hebrew", "style_zh": "希伯来风格",
        "name_zh": "羊角号传令官", "name_en": "Shofar Herald",
        "motion": "figure_walk_sway",
        "skin": "#D6A37E", "primary": "#B91C1C", "secondary": "#F8FAFC", "accent": "#FBBF24", "trim": "#1E3A8A",
        "headgear": "headband", "garment": "fringed_mantle", "pose": "horn_blow", "prop": "shofar_horn",
        "beard": "short", "aura": "sound_waves",
    },

    # ======================== 3. EUROPEAN (欧洲风格) ========================
    {
        "id": "eu_plate_knight", "style": "european", "style_zh": "欧洲风格",
        "name_zh": "哥特板甲骑士", "name_en": "Gothic Plate Knight",
        "motion": "figure_walk_sway",
        "skin": "#E5C1A1", "primary": "#94A3B8", "secondary": "#B91C1C", "accent": "#F8FAFC", "trim": "#F59E0B",
        "headgear": "plumed_helm", "garment": "plate_armor", "pose": "greatsword_ready", "prop": "greatsword",
        "beard": None, "aura": None,
    },
    {
        "id": "eu_monastic_friar", "style": "european", "style_zh": "欧洲风格",
        "name_zh": "修道院修士", "name_en": "Monastic Friar",
        "motion": "figure_walk_sway",
        "skin": "#E8C3A4", "primary": "#5C4033", "secondary": "#3E2723", "accent": "#FCD34D", "trim": "#D7CCC8",
        "headgear": "monk_cowl", "garment": "monastic_robe", "pose": "lantern_codex", "prop": "lantern_book",
        "beard": None, "aura": None,
    },
    {
        "id": "eu_renaissance_alchemist", "style": "european", "style_zh": "欧洲风格",
        "name_zh": "文艺复兴炼金术士", "name_en": "Renaissance Alchemist",
        "motion": "figure_walk_sway",
        "skin": "#E6BE9E", "primary": "#312E81", "secondary": "#B45309", "accent": "#34D399", "trim": "#F59E0B",
        "headgear": "velvet_beret", "garment": "scholar_gown", "pose": "flask_raise", "prop": "alembic_flask",
        "beard": "pointed", "aura": None,
    },
    {
        "id": "eu_celtic_druid", "style": "european", "style_zh": "欧洲风格",
        "name_zh": "凯尔特德鲁伊", "name_en": "Celtic Druid",
        "motion": "figure_walk_sway",
        "skin": "#E8C5A8", "primary": "#166534", "secondary": "#D6D3D1", "accent": "#86EFAC", "trim": "#78350F",
        "headgear": "antler_crown", "garment": "druid_cloak", "pose": "staff_stride", "prop": "oak_orb_staff",
        "beard": "long", "aura": "leaf_sparks",
    },
    {
        "id": "eu_greco_philosopher", "style": "european", "style_zh": "欧洲风格",
        "name_zh": "古希腊哲人", "name_en": "Greco-Roman Philosopher",
        "motion": "figure_walk_sway",
        "skin": "#E3BA99", "primary": "#F8FAFC", "secondary": "#CBD5E1", "accent": "#FBBF24", "trim": "#0284C7",
        "headgear": "laurel_wreath", "garment": "toga_drape", "pose": "plato_point", "prop": "hand_scroll",
        "beard": "full", "aura": None,
    },
    {
        "id": "eu_byzantine_empress", "style": "european", "style_zh": "欧洲风格",
        "name_zh": "拜占庭皇室圣像", "name_en": "Byzantine Imperial Noble",
        "motion": "figure_walk_sway",
        "skin": "#ECC8AC", "primary": "#581C87", "secondary": "#F59E0B", "accent": "#FDE68A", "trim": "#E11D48",
        "headgear": "byzantine_crown", "garment": "imperial_loros", "pose": "orb_hold", "prop": "globus_orb",
        "beard": None, "aura": "gold_halo",
    },
    {
        "id": "eu_nordic_skald", "style": "european", "style_zh": "欧洲风格",
        "name_zh": "北欧维京战士", "name_en": "Nordic Viking Warrior",
        "motion": "figure_walk_sway",
        "skin": "#E7C2A3", "primary": "#334155", "secondary": "#78350F", "accent": "#38BDF8", "trim": "#94A3B8",
        "headgear": "nordic_helm", "garment": "fur_tunic", "pose": "axe_shield", "prop": "axe_round_shield",
        "beard": "braided", "aura": None,
    },

    # ======================== 4. EAST ASIAN (东亚风格) ========================
    {
        "id": "ea_daoist_immortal", "style": "east_asian", "style_zh": "东亚风格",
        "name_zh": "道家清修仙师", "name_en": "Daoist Immortal",
        "motion": "levitate_orbit",
        "skin": "#ECC9A8", "primary": "#E0F2FE", "secondary": "#0284C7", "accent": "#38BDF8", "trim": "#1E293B",
        "headgear": "daoist_topknot", "garment": "wide_daopao", "pose": "whisk_grace", "prop": "fuchen_whisk",
        "beard": "long", "aura": "taiji_halo",
    },
    {
        "id": "ea_chan_monk", "style": "east_asian", "style_zh": "东亚风格",
        "name_zh": "禅宗行脚僧", "name_en": "Chan Zen Monk",
        "motion": "figure_walk_sway",
        "skin": "#E4BE99", "primary": "#D97706", "secondary": "#64748B", "accent": "#FDE047", "trim": "#92400E",
        "headgear": "shaved_head", "garment": "kasaya_robe", "pose": "staff_stride", "prop": "khakkhara_staff",
        "beard": None, "aura": None,
    },
    {
        "id": "ea_tang_scholar", "style": "east_asian", "style_zh": "东亚风格",
        "name_zh": "盛唐文士", "name_en": "Tang Dynasty Scholar",
        "motion": "figure_walk_sway",
        "skin": "#ECC8A6", "primary": "#0F766E", "secondary": "#F1F5F9", "accent": "#FBBF24", "trim": "#134E4A",
        "headgear": "futou_cap", "garment": "yuanlingpao", "pose": "fan_poise", "prop": "folding_fan",
        "beard": "pointed", "aura": None,
    },
    {
        "id": "ea_samurai_ronin", "style": "east_asian", "style_zh": "东亚风格",
        "name_zh": "东瀛武士浪人", "name_en": "Samurai Ronin",
        "motion": "figure_walk_sway",
        "skin": "#E5BF9A", "primary": "#1E293B", "secondary": "#991B1B", "accent": "#E2E8F0", "trim": "#D97706",
        "headgear": "kasa_hat", "garment": "samurai_hakama", "pose": "katana_draw", "prop": "katana_blade",
        "beard": None, "aura": None,
    },
    {
        "id": "ea_hanfu_celestial", "style": "east_asian", "style_zh": "东亚风格",
        "name_zh": "飞天广袖仙女", "name_en": "Celestial Hanfu Maiden",
        "motion": "levitate_orbit",
        "skin": "#F2D2B6", "primary": "#EC4899", "secondary": "#FDF2F8", "accent": "#FDE047", "trim": "#F472B6",
        "headgear": "phoenix_hairbun", "garment": "ruqun_dress", "pose": "dance_sway", "prop": "celestial_ribbons",
        "beard": None, "aura": "soft_glow",
    },
    {
        "id": "ea_imperial_general", "style": "east_asian", "style_zh": "东亚风格",
        "name_zh": "明光铠大将", "name_en": "Imperial General",
        "motion": "figure_walk_sway",
        "skin": "#E0B68F", "primary": "#B91C1C", "secondary": "#F59E0B", "accent": "#FEF08A", "trim": "#450A0A",
        "headgear": "general_helm", "garment": "mingguang_armor", "pose": "halberd_guard", "prop": "long_halberd",
        "beard": "full", "aura": None,
    },
    {
        "id": "ea_joseon_seonbi", "style": "east_asian", "style_zh": "东亚风格",
        "name_zh": "朝鲜儒生雅士", "name_en": "Joseon Seonbi Scholar",
        "motion": "figure_walk_sway",
        "skin": "#ECCAA8", "primary": "#F8FAFC", "secondary": "#93C5FD", "accent": "#1E293B", "trim": "#3B82F6",
        "headgear": "joseon_gat", "garment": "dopo_coat", "pose": "scroll_read", "prop": "hand_scroll",
        "beard": "pointed", "aura": None,
    },

    # ======================== 5. INDIAN (印度风格) ========================
    {
        "id": "in_vedic_rishi", "style": "indian", "style_zh": "印度风格",
        "name_zh": "吠陀圣仙苦行者", "name_en": "Vedic Rishi Sage",
        "motion": "figure_walk_sway",
        "skin": "#B87A52", "primary": "#EA580C", "secondary": "#FDE68A", "accent": "#FBBF24", "trim": "#7C2D12",
        "headgear": "jata_bun", "garment": "dhoti_thread", "pose": "priestly_blessing", "prop": "kamandalu_pot",
        "beard": "long", "aura": "gold_halo",
    },
    {
        "id": "in_temple_dancer", "style": "indian", "style_zh": "印度风格",
        "name_zh": "神庙婆罗多舞者", "name_en": "Bharatanatyam Dancer",
        "motion": "figure_walk_sway",
        "skin": "#C0825A", "primary": "#DC2626", "secondary": "#F59E0B", "accent": "#FDE047", "trim": "#15803D",
        "headgear": "temple_crown", "garment": "pleated_sari", "pose": "tribhanga_dance", "prop": None,
        "beard": None, "aura": None,
    },
    {
        "id": "in_rajput_warrior", "style": "indian", "style_zh": "印度风格",
        "name_zh": "拉杰普特武士", "name_en": "Rajput Warrior",
        "motion": "figure_walk_sway",
        "skin": "#B5764E", "primary": "#E11D48", "secondary": "#FBBF24", "accent": "#E2E8F0", "trim": "#881337",
        "headgear": "rajput_pagri", "garment": "flared_jama", "pose": "sword_shield", "prop": "scimitar_shield",
        "beard": "short", "aura": None,
    },
    {
        "id": "in_mughal_emperor", "style": "indian", "style_zh": "印度风格",
        "name_zh": "莫卧儿宫廷贵族", "name_en": "Mughal Royal Courtier",
        "motion": "figure_walk_sway",
        "skin": "#BE8058", "primary": "#047857", "secondary": "#F59E0B", "accent": "#FEF3C7", "trim": "#064E3B",
        "headgear": "mughal_turban", "garment": "sherwani_coat", "pose": "orb_hold", "prop": "katar_scepter",
        "beard": "short", "aura": None,
    },
    {
        "id": "in_buddhist_bodhisattva", "style": "indian", "style_zh": "印度风格",
        "name_zh": "印度菩萨圣像", "name_en": "Indian Bodhisattva",
        "motion": "levitate_orbit",
        "skin": "#D49B6A", "primary": "#F59E0B", "secondary": "#FEF3C7", "accent": "#F472B6", "trim": "#B45309",
        "headgear": "bodhisattva_crown", "garment": "uttariya_drape", "pose": "lotus_mudra", "prop": "glowing_lotus",
        "beard": None, "aura": "mandala_halo",
    },
    {
        "id": "in_sitar_musician", "style": "indian", "style_zh": "印度风格",
        "name_zh": "古典西塔琴乐师", "name_en": "Classical Sitar Musician",
        "motion": "figure_walk_sway",
        "skin": "#B77952", "primary": "#7E22CE", "secondary": "#F59E0B", "accent": "#FDE047", "trim": "#4C1D95",
        "headgear": "headband", "garment": "kurta_dupatta", "pose": "sitar_play", "prop": "sitar_instrument",
        "beard": "short", "aura": None,
    },
    {
        "id": "in_tantric_yogi", "style": "indian", "style_zh": "印度风格",
        "name_zh": "脉轮冥想瑜伽师", "name_en": "Tantric Chakra Yogi",
        "motion": "levitate_orbit",
        "skin": "#8BA4C4", "primary": "#F97316", "secondary": "#38BDF8", "accent": "#FDE047", "trim": "#1E3A8A",
        "headgear": "jata_bun", "garment": "lotus_seated", "pose": "meditation_lotus", "prop": "chakra_column",
        "beard": None, "aura": "mandala_halo",
    },
]


# ---------------------------------------------------------------------------
# 3D Point-Cloud Character Builder
# ---------------------------------------------------------------------------

def build_character_pointcloud(spec: dict[str, Any], seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    b = PointCloudBuilder(seed=seed)
    skin = spec["skin"]
    p1 = spec["primary"]
    p2 = spec["secondary"]
    acc = spec["accent"]
    trim = spec["trim"]
    garment = spec["garment"]
    headgear = spec["headgear"]
    pose = spec["pose"]
    prop = spec["prop"]
    beard = spec["beard"]
    aura = spec["aura"]

    is_seated = (garment == "lotus_seated")
    y_hip = 0.55 if is_seated else 0.90
    y_sh = 1.05 if is_seated else 1.42
    y_hd = 1.28 if is_seated else 1.66

    # 1. Lower body / Garment silhouette
    if is_seated:
        # Cross-legged lotus base hovering slightly
        b.torus((0.0, 0.34, 0.04), 0.30, 0.11, 680, p1, axis="y", size=1.05)
        b.ellipsoid((0.0, 0.38, 0.0), (0.34, 0.14, 0.24), 420, p1, size=1.0)
        b.frustum(0.45, y_sh, 0.19, 0.14, 0.23, 0.15, 650, skin, size=1.0)
    elif garment == "whirling_skirt":
        # Wide conical flared whirling dervish skirt
        b.frustum(0.02, 0.88, 0.64, 0.64, 0.19, 0.17, 1350, p1, pleats=14, pleat_amp=0.07, size=1.02, color_top=p1)
        b.torus((0.0, 0.88, 0.0), 0.19, 0.04, 180, p2, axis="y", size=1.0)
        b.frustum(0.88, y_sh, 0.19, 0.15, 0.23, 0.16, 620, p1, size=1.0)
    elif garment in ("lamellar_armor", "scale_cuirass", "plate_armor", "mingguang_armor", "fur_tunic"):
        # Armored legs + boots + sculpted cuirass + optional cape
        b.tube((-0.13, 0.0, 0.0), (-0.12, 0.86, 0.0), 0.085, 0.10, 320, trim, size=1.0)
        b.tube((0.13, 0.0, 0.0), (0.12, 0.86, 0.0), 0.085, 0.10, 320, trim, size=1.0)
        b.frustum(0.56, 0.92, 0.26, 0.20, 0.21, 0.17, 450, p2, pleats=8, pleat_amp=0.05, size=1.0)
        b.frustum(0.88, y_sh, 0.21, 0.16, 0.28, 0.18, 720, p1, size=1.05)
        # Pauldrons / shoulder armor
        b.ellipsoid((-0.30, y_sh - 0.03, 0.0), (0.12, 0.10, 0.12), 180, p2, size=1.05)
        b.ellipsoid((0.30, y_sh - 0.03, 0.0), (0.12, 0.10, 0.12), 180, p2, size=1.05)
        # Flowing back cape
        b.frustum(0.18, y_sh - 0.04, 0.34, 0.06, 0.24, 0.05, 420, p2 if garment != "plate_armor" else p2, cz=-0.19, size=0.95)
    elif garment == "samurai_hakama":
        # Wide pleated hakama trousers + armored torso
        b.frustum(0.02, 0.86, 0.21, 0.16, 0.14, 0.13, 420, p1, cx=-0.14, pleats=6, pleat_amp=0.08, size=1.0)
        b.frustum(0.02, 0.86, 0.21, 0.16, 0.14, 0.13, 420, p1, cx=0.14, pleats=6, pleat_amp=0.08, size=1.0)
        b.torus((0.0, 0.86, 0.0), 0.21, 0.045, 160, acc, axis="y", size=1.0)
        b.frustum(0.86, y_sh, 0.21, 0.15, 0.26, 0.16, 680, p2, size=1.02)
    elif garment in ("harem_veil", "pleated_sari", "ruqun_dress"):
        # Graceful hourglass / flowing layered dress
        b.frustum(0.02, 0.88, 0.36, 0.30, 0.17, 0.14, 1050, p1, pleats=12, pleat_amp=0.06, size=1.0, color_top=p2)
        b.torus((0.0, 0.88, 0.0), 0.17, 0.038, 180, acc, axis="y", size=1.05)
        b.frustum(0.88, y_sh, 0.16, 0.13, 0.21, 0.14, 580, p1, size=1.0)
    elif garment == "dhoti_thread":
        b.frustum(0.06, 0.88, 0.27, 0.22, 0.20, 0.16, 820, p1, pleats=8, pleat_amp=0.05, size=1.0)
        b.frustum(0.88, y_sh, 0.19, 0.14, 0.24, 0.15, 620, skin, size=1.0)
        # Sacred diagonal thread (yajnopavita)
        b.tube((-0.18, y_sh, 0.13), (0.16, 0.88, 0.14), 0.02, 0.02, 140, acc, size=1.1)
    elif garment == "ephod_breastplate":
        b.frustum(0.02, 0.90, 0.34, 0.26, 0.22, 0.17, 920, p2, pleats=10, pleat_amp=0.04, size=1.0)
        b.frustum(0.32, y_sh, 0.28, 0.22, 0.26, 0.17, 820, p1, size=1.02)
        # 12-gemstone breastplate (Hoshen)
        gem_cols = ["#EF4444", "#F59E0B", "#10B981", "#3B82F6", "#8B5CF6", "#EC4899"]
        for r_i in range(4):
            for c_i in range(3):
                gx = -0.07 + c_i * 0.07
                gy = 1.08 + r_i * 0.065
                b.ellipsoid((gx, gy, 0.19), (0.024, 0.024, 0.022), 28, gem_cols[(r_i * 3 + c_i) % len(gem_cols)], size=1.25)
    elif garment in ("wide_daopao", "yuanlingpao", "dopo_coat", "wide_kaftan", "scholar_gown", "sherwani_coat", "flared_jama", "kurta_dupatta"):
        # Flowing scholarly / royal robe with waist sash & layered collar
        b.frustum(0.02, 0.90, 0.38, 0.30, 0.21, 0.16, 1020, p1, pleats=10, pleat_amp=0.05, size=1.0, color_top=p1)
        b.torus((0.0, 0.90, 0.0), 0.21, 0.04, 180, p2, axis="y", size=1.05)
        b.frustum(0.90, y_sh, 0.21, 0.16, 0.26, 0.17, 680, p1, size=1.0)
        b.tube((-0.12, y_sh, 0.15), (0.12, 0.96, 0.16), 0.025, 0.025, 110, acc, size=1.05)
    else:
        # Classic draped robe / mantle / toga / kasaya / loros
        b.frustum(0.02, 0.90, 0.35, 0.27, 0.22, 0.17, 980, p1, pleats=9, pleat_amp=0.05, size=1.0)
        b.frustum(0.90, y_sh, 0.22, 0.16, 0.26, 0.17, 680, p1, size=1.0)
        # Diagonal mantle / stole / sash
        b.tube((-0.24, y_sh, 0.12), (0.20, 0.72, 0.16), 0.065, 0.075, 280, p2, size=1.02)

    # 2. Neck & Head
    b.tube((0.0, y_sh - 0.02, 0.0), (0.0, y_hd - 0.10, 0.0), 0.065, 0.06, 110, skin, size=0.95)
    b.ellipsoid((0.0, y_hd, 0.01), (0.125, 0.155, 0.135), 420, skin, size=0.98)

    # Beard if any
    if beard == "long":
        b.frustum(y_hd - 0.36, y_hd - 0.07, 0.03, 0.02, 0.10, 0.07, 220, trim, cz=0.09, size=0.95)
    elif beard == "full":
        b.ellipsoid((0.0, y_hd - 0.14, 0.08), (0.105, 0.11, 0.075), 180, trim, size=0.95)
    elif beard == "pointed":
        b.frustum(y_hd - 0.24, y_hd - 0.08, 0.02, 0.02, 0.075, 0.05, 130, trim, cz=0.10, size=0.92)
    elif beard == "short":
        b.ellipsoid((0.0, y_hd - 0.11, 0.08), (0.09, 0.065, 0.065), 120, trim, size=0.9)
    elif beard == "braided":
        b.tube((-0.04, y_hd - 0.08, 0.10), (-0.06, y_hd - 0.34, 0.11), 0.035, 0.02, 95, trim, size=0.95)
        b.tube((0.04, y_hd - 0.08, 0.10), (0.06, y_hd - 0.34, 0.11), 0.035, 0.02, 95, trim, size=0.95)

    # 3. Cultural Headgear (very distinct silhouettes!)
    if headgear == "keffiyeh":
        b.ellipsoid((0.0, y_hd + 0.04, -0.02), (0.16, 0.15, 0.16), 280, acc, size=1.0)
        b.torus((0.0, y_hd + 0.12, 0.0), 0.135, 0.028, 160, trim, axis="y", size=1.05)
        b.frustum(y_sh - 0.06, y_hd + 0.02, 0.22, 0.10, 0.16, 0.14, 220, acc, cz=-0.06, size=0.95)
    elif headgear == "sikke_hat":
        b.frustum(y_hd + 0.06, y_hd + 0.44, 0.125, 0.125, 0.10, 0.10, 320, trim, size=1.02)
    elif headgear == "persian_tiara":
        b.frustum(y_hd + 0.06, y_hd + 0.34, 0.12, 0.12, 0.16, 0.15, 300, acc, pleats=8, pleat_amp=0.07, size=1.05)
    elif headgear in ("turban_large", "turban_wide", "mughal_turban", "rajput_pagri"):
        rad_t = 0.18 if headgear in ("turban_large", "turban_wide") else 0.165
        b.torus((0.0, y_hd + 0.11, 0.0), rad_t * 0.72, 0.078, 320, p2, axis="y", size=1.05)
        b.ellipsoid((0.0, y_hd + 0.15, 0.0), (rad_t, 0.10, rad_t), 220, p2, size=1.0)
        if headgear in ("mughal_turban", "rajput_pagri"):
            # Jeweled feather aigrette (kalgi/sarpech)
            b.tube((0.0, y_hd + 0.18, 0.12), (0.04, y_hd + 0.44, 0.10), 0.028, 0.012, 120, acc, size=1.15, curve_offset=(0.06, 0.04, -0.02))
    elif headgear == "spired_helm":
        b.ellipsoid((0.0, y_hd + 0.07, 0.0), (0.145, 0.14, 0.145), 240, p2, size=1.05)
        b.frustum(y_hd + 0.16, y_hd + 0.40, 0.07, 0.07, 0.01, 0.01, 120, acc, size=1.1)
    elif headgear == "crescent_diadem":
        b.torus((0.0, y_hd + 0.10, 0.0), 0.13, 0.02, 120, acc, axis="y", size=1.1)
        b.torus((0.0, y_hd + 0.22, 0.08), 0.07, 0.018, 90, acc, axis="z", size=1.2)
    elif headgear == "priest_mitre":
        b.ellipsoid((0.0, y_hd + 0.14, 0.0), (0.165, 0.13, 0.165), 280, p2, size=1.02)
        b.box((0.0, y_hd + 0.11, 0.15), (0.08, 0.035, 0.015), 90, acc, size=1.2)
    elif headgear in ("tallit_hood", "white_hood", "monk_cowl"):
        hood_c = p1 if headgear != "tallit_hood" else p1
        b.ellipsoid((0.0, y_hd + 0.03, -0.03), (0.175, 0.19, 0.185), 340, hood_c, size=1.02)
        if headgear == "tallit_hood":
            b.torus((0.0, y_hd + 0.11, 0.0), 0.16, 0.02, 120, p2, axis="y", size=1.05)
    elif headgear == "plumed_helm":
        b.ellipsoid((0.0, y_hd + 0.03, 0.0), (0.145, 0.16, 0.16), 280, p1, size=1.05)
        b.ribbon_arc([(0.0, y_hd + 0.16, 0.04), (0.0, y_hd + 0.34, -0.06), (0.0, y_hd + 0.22, -0.26)], 0.045, 220, p2, size=1.1)
    elif headgear == "velvet_beret":
        b.ellipsoid((0.03, y_hd + 0.13, 0.0), (0.20, 0.075, 0.19), 260, p1, size=1.02)
    elif headgear == "antler_crown":
        b.torus((0.0, y_hd + 0.10, 0.0), 0.135, 0.025, 130, p1, axis="y", size=1.05)
        for sgn in (-1, 1):
            b.tube((sgn * 0.11, y_hd + 0.12, 0.0), (sgn * 0.28, y_hd + 0.42, -0.02), 0.022, 0.01, 110, trim, size=1.08, curve_offset=(sgn * 0.06, 0.0, 0.0))
            b.tube((sgn * 0.20, y_hd + 0.28, -0.01), (sgn * 0.33, y_hd + 0.34, 0.04), 0.015, 0.008, 60, trim, size=1.05)
    elif headgear == "laurel_wreath":
        b.torus((0.0, y_hd + 0.10, 0.0), 0.135, 0.026, 170, acc, axis="y", size=1.1)
    elif headgear == "byzantine_crown":
        b.frustum(y_hd + 0.09, y_hd + 0.28, 0.13, 0.13, 0.16, 0.16, 260, p2, size=1.12)
        b.tube((-0.14, y_hd + 0.10, 0.02), (-0.15, y_hd - 0.12, 0.02), 0.018, 0.018, 65, acc, size=1.1)
        b.tube((0.14, y_hd + 0.10, 0.02), (0.15, y_hd - 0.12, 0.02), 0.018, 0.018, 65, acc, size=1.1)
    elif headgear in ("nordic_helm", "bronze_helm", "general_helm"):
        b.ellipsoid((0.0, y_hd + 0.06, 0.0), (0.145, 0.13, 0.145), 240, p2 if headgear != "nordic_helm" else trim, size=1.05)
        if headgear == "general_helm":
            b.tube((0.0, y_hd + 0.18, 0.0), (0.0, y_hd + 0.44, -0.05), 0.026, 0.012, 130, p1, size=1.15)
        elif headgear == "nordic_helm":
            for sgn in (-1, 1):
                b.tube((sgn * 0.13, y_hd + 0.08, 0.0), (sgn * 0.24, y_hd + 0.24, 0.02), 0.022, 0.01, 75, acc, size=1.08)
    elif headgear == "daoist_topknot":
        b.ellipsoid((0.0, y_hd + 0.16, -0.01), (0.07, 0.075, 0.07), 120, trim, size=1.0)
        b.tube((-0.16, y_hd + 0.17, -0.01), (0.16, y_hd + 0.17, -0.01), 0.012, 0.012, 80, acc, size=1.15)
    elif headgear == "futou_cap":
        b.ellipsoid((0.0, y_hd + 0.11, 0.0), (0.135, 0.10, 0.135), 200, "#1E293B", size=1.0)
        b.tube((-0.34, y_hd + 0.10, -0.02), (0.34, y_hd + 0.10, -0.02), 0.018, 0.018, 130, "#1E293B", size=1.05)
    elif headgear == "kasa_hat":
        # Wide iconic conical bamboo sedge hat
        b.frustum(y_hd + 0.06, y_hd + 0.28, 0.44, 0.44, 0.03, 0.03, 460, "#D4A373", size=1.05)
    elif headgear == "phoenix_hairbun":
        b.ellipsoid((-0.09, y_hd + 0.15, -0.02), (0.065, 0.075, 0.06), 110, "#1E1B18", size=1.0)
        b.ellipsoid((0.09, y_hd + 0.15, -0.02), (0.065, 0.075, 0.06), 110, "#1E1B18", size=1.0)
        b.torus((0.0, y_hd + 0.16, 0.04), 0.09, 0.02, 110, acc, axis="z", size=1.15)
    elif headgear == "joseon_gat":
        # Wide flat brim + cylindrical crown
        b.disc((0.0, y_hd + 0.09, 0.0), 0.36, 0.02, 260, "#111827", axis="y", size=1.02)
        b.frustum(y_hd + 0.10, y_hd + 0.32, 0.125, 0.125, 0.115, 0.115, 220, "#1F2937", size=1.02)
    elif headgear == "jata_bun":
        b.frustum(y_hd + 0.08, y_hd + 0.30, 0.11, 0.11, 0.06, 0.06, 200, "#2D1E16", size=1.0)
        b.torus((0.0, y_hd + 0.22, 0.07), 0.045, 0.012, 70, acc, axis="z", size=1.2)
    elif headgear in ("temple_crown", "bodhisattva_crown"):
        b.frustum(y_hd + 0.08, y_hd + 0.36, 0.13, 0.13, 0.03, 0.03, 300, acc, pleats=6, pleat_amp=0.08, size=1.12)
    elif headgear == "wild_hair":
        b.ellipsoid((0.0, y_hd + 0.03, -0.04), (0.175, 0.18, 0.16), 240, trim, size=1.0)
    elif headgear == "headband":
        b.torus((0.0, y_hd + 0.08, 0.0), 0.13, 0.022, 130, acc, axis="y", size=1.08)

    # 4. Articulated Arms (driven by pose)
    arm_c = p1 if garment not in ("dhoti_thread", "lotus_seated", "toga_drape") else skin
    l_sh = (-0.25, y_sh - 0.04, 0.0)
    r_sh = (0.25, y_sh - 0.04, 0.0)

    if pose == "whirling_arms":
        l_hand = (-0.64, y_sh - 0.06, 0.06)
        r_hand = (0.64, y_sh + 0.24, 0.06)
    elif pose == "priestly_blessing":
        l_hand = (-0.38, y_sh + 0.24, 0.24)
        r_hand = (0.38, y_sh + 0.24, 0.24)
    elif pose == "prophecy_point":
        l_hand = (-0.34, y_sh - 0.30, 0.18)
        r_hand = (0.44, y_sh + 0.38, 0.22)
    elif pose == "sword_shield" or pose == "axe_shield":
        l_hand = (-0.36, y_sh - 0.18, 0.22)
        r_hand = (0.44, y_sh + 0.22, 0.18)
    elif pose == "greatsword_ready":
        l_hand = (0.04, y_sh - 0.22, 0.26)
        r_hand = (0.14, y_sh - 0.16, 0.26)
    elif pose == "dance_sway" or pose == "tribhanga_dance":
        l_hand = (-0.52, y_sh + 0.20, 0.14)
        r_hand = (0.48, y_sh - 0.18, 0.18)
    elif pose == "meditation_lotus":
        l_hand = (-0.24, y_hip + 0.04, 0.20)
        r_hand = (0.24, y_hip + 0.04, 0.20)
    elif pose == "horn_blow":
        l_hand = (-0.14, y_hd - 0.06, 0.20)
        r_hand = (0.18, y_hd - 0.04, 0.24)
    elif pose == "plato_point":
        l_hand = (-0.24, y_sh - 0.30, 0.18)
        r_hand = (0.26, y_sh + 0.36, 0.18)
    elif pose == "katana_draw":
        l_hand = (-0.20, y_hip + 0.04, 0.22)
        r_hand = (0.36, y_sh - 0.16, 0.24)
    elif pose == "scroll_read":
        l_hand = (-0.22, y_sh - 0.22, 0.28)
        r_hand = (0.22, y_sh - 0.22, 0.28)
    elif pose == "harp_play" or pose == "sitar_play":
        l_hand = (-0.22, y_sh - 0.16, 0.26)
        r_hand = (0.18, y_sh - 0.26, 0.26)
    elif pose == "lotus_mudra":
        l_hand = (-0.30, y_sh - 0.14, 0.24)
        r_hand = (0.28, y_sh + 0.08, 0.24)
    else:
        l_hand = (-0.32, y_sh - 0.32, 0.16)
        r_hand = (0.34, y_sh - 0.16, 0.22)

    b.tube(l_sh, l_hand, 0.065, 0.048, 220, arm_c, size=1.0)
    b.tube(r_sh, r_hand, 0.065, 0.048, 220, arm_c, size=1.0)
    b.ellipsoid(l_hand, (0.045, 0.045, 0.045), 45, skin, size=0.95)
    b.ellipsoid(r_hand, (0.045, 0.045, 0.045), 45, skin, size=0.95)

    # 5. Props / Weapons / Instruments / Ritual Objects
    if prop in ("walking_staff", "gnarled_staff", "oak_orb_staff", "khakkhara_staff"):
        sx = r_hand[0] + 0.04
        sz = r_hand[2]
        b.tube((sx, 0.0, sz), (sx, 1.98, sz), 0.022, 0.022, 240, trim, size=1.05)
        if prop == "oak_orb_staff":
            b.ellipsoid((sx, 2.04, sz), (0.085, 0.085, 0.085), 140, acc, size=1.3)
        elif prop == "khakkhara_staff":
            b.torus((sx, 2.02, sz), 0.09, 0.018, 120, acc, axis="z", size=1.2)
    elif prop == "fire_censer":
        b.tube(r_hand, (r_hand[0], r_hand[1] - 0.30, r_hand[2]), 0.012, 0.012, 55, acc, size=1.0)
        b.ellipsoid((r_hand[0], r_hand[1] - 0.34, r_hand[2]), (0.09, 0.065, 0.09), 140, acc, size=1.15)
        b.frustum(r_hand[1] - 0.28, r_hand[1] - 0.06, 0.06, 0.06, 0.01, 0.01, 110, "#FF6B00", cx=r_hand[0], cz=r_hand[2], size=1.25)
    elif prop == "astrolabe":
        b.torus((r_hand[0] + 0.04, r_hand[1] + 0.06, r_hand[2] + 0.06), 0.14, 0.018, 160, acc, axis="z", size=1.2)
        b.torus((r_hand[0] + 0.04, r_hand[1] + 0.06, r_hand[2] + 0.06), 0.08, 0.014, 100, p2, axis="z", size=1.15)
    elif prop == "scimitar_shield":
        b.tube(r_hand, (r_hand[0] + 0.30, r_hand[1] + 0.56, r_hand[2] + 0.04), 0.022, 0.012, 170, "#E2E8F0", size=1.15, curve_offset=(0.14, -0.06, 0.0))
        b.disc((l_hand[0] - 0.06, l_hand[1], l_hand[2] + 0.08), 0.24, 0.035, 240, acc, axis="z", size=1.08)
    elif prop == "axe_round_shield":
        b.tube((r_hand[0], r_hand[1] - 0.14, r_hand[2]), (r_hand[0] + 0.18, r_hand[1] + 0.52, r_hand[2]), 0.022, 0.022, 130, trim, size=1.05)
        b.box((r_hand[0] + 0.24, r_hand[1] + 0.44, r_hand[2]), (0.11, 0.10, 0.02), 120, "#CBD5E1", size=1.12)
        b.disc((l_hand[0] - 0.08, l_hand[1], l_hand[2] + 0.08), 0.28, 0.035, 260, p2, axis="z", size=1.05)
    elif prop == "spear_shield":
        b.tube((r_hand[0] + 0.04, 0.02, r_hand[2]), (r_hand[0] + 0.04, 2.15, r_hand[2]), 0.02, 0.018, 220, trim, size=1.05)
        b.frustum(2.05, 2.30, 0.045, 0.018, 0.005, 0.005, 90, acc, cx=r_hand[0] + 0.04, cz=r_hand[2], size=1.2)
        b.disc((l_hand[0] - 0.06, l_hand[1], l_hand[2] + 0.08), 0.26, 0.035, 240, p2, axis="z", size=1.05)
    elif prop == "greatsword":
        b.tube((0.08, 0.06, 0.30), (0.08, 1.38, 0.30), 0.032, 0.012, 230, "#F1F5F9", size=1.18)
        b.tube((-0.10, 1.24, 0.30), (0.26, 1.24, 0.30), 0.02, 0.02, 75, trim, size=1.1)
    elif prop == "long_halberd":
        b.tube((r_hand[0] + 0.06, 0.0, r_hand[2]), (r_hand[0] + 0.06, 2.22, r_hand[2]), 0.022, 0.022, 230, trim, size=1.05)
        b.box((r_hand[0] + 0.16, 2.02, r_hand[2]), (0.11, 0.14, 0.018), 120, acc, size=1.2)
    elif prop == "katana_blade":
        b.tube((r_hand[0], r_hand[1], r_hand[2]), (r_hand[0] + 0.56, r_hand[1] + 0.42, r_hand[2] + 0.12), 0.018, 0.010, 180, "#F8FAFC", size=1.2, curve_offset=(0.06, 0.08, 0.0))
    elif prop == "silk_veil" or prop == "celestial_ribbons":
        b.ribbon_arc([
            (-0.62, 0.55, -0.05), (-0.58, 1.38, -0.14), (0.0, 1.88, -0.18),
            (0.58, 1.38, -0.14), (0.62, 0.55, -0.05),
        ], 0.055, 420, acc, size=1.18)
    elif prop == "balance_scales":
        b.tube((r_hand[0] - 0.18, r_hand[1] + 0.08, r_hand[2]), (r_hand[0] + 0.18, r_hand[1] + 0.08, r_hand[2]), 0.012, 0.012, 70, acc, size=1.1)
        b.disc((r_hand[0] - 0.18, r_hand[1] - 0.14, r_hand[2]), 0.075, 0.02, 70, acc, axis="y", size=1.15)
        b.disc((r_hand[0] + 0.18, r_hand[1] - 0.14, r_hand[2]), 0.075, 0.02, 70, acc, axis="y", size=1.15)
    elif prop == "torah_scroll":
        b.box((0.0, r_hand[1], r_hand[2] + 0.04), (0.20, 0.14, 0.015), 220, "#FEF3C7", size=1.12)
        b.tube((-0.21, r_hand[1] - 0.22, r_hand[2] + 0.04), (-0.21, r_hand[1] + 0.22, r_hand[2] + 0.04), 0.022, 0.022, 80, trim, size=1.05)
        b.tube((0.21, r_hand[1] - 0.22, r_hand[2] + 0.04), (0.21, r_hand[1] + 0.22, r_hand[2] + 0.04), 0.022, 0.022, 80, trim, size=1.05)
    elif prop == "kinnor_harp":
        b.tube((-0.06, y_hip + 0.06, 0.26), (-0.26, y_sh + 0.12, 0.26), 0.025, 0.02, 95, trim, size=1.05)
        b.tube((-0.06, y_hip + 0.06, 0.26), (0.14, y_sh + 0.12, 0.26), 0.025, 0.02, 95, trim, size=1.05)
        b.tube((-0.26, y_sh + 0.12, 0.26), (0.14, y_sh + 0.12, 0.26), 0.022, 0.022, 80, trim, size=1.05)
        for sx in np.linspace(-0.18, 0.06, 5):
            b.tube((sx, y_hip + 0.16, 0.26), (sx, y_sh + 0.11, 0.26), 0.008, 0.008, 30, acc, size=1.2)
    elif prop == "sitar_instrument":
        b.ellipsoid((0.18, y_hip + 0.08, 0.24), (0.14, 0.14, 0.11), 170, p2, size=1.08)
        b.tube((0.12, y_hip + 0.14, 0.25), (-0.34, y_sh + 0.34, 0.22), 0.028, 0.02, 180, trim, size=1.05)
    elif prop == "shofar_horn":
        b.tube((0.04, y_hd - 0.04, 0.16), (0.48, y_hd + 0.26, 0.28), 0.022, 0.065, 190, acc, size=1.15, curve_offset=(0.14, -0.10, 0.06))
    elif prop == "oil_lamp_jar":
        b.ellipsoid((r_hand[0], r_hand[1] + 0.04, r_hand[2]), (0.08, 0.045, 0.06), 110, "#D97706", size=1.1)
        b.ellipsoid((r_hand[0] + 0.06, r_hand[1] + 0.11, r_hand[2]), (0.04, 0.06, 0.04), 90, "#FEF08A", size=1.35)
    elif prop == "lantern_book":
        b.box((r_hand[0], r_hand[1] - 0.16, r_hand[2]), (0.065, 0.09, 0.065), 140, acc, size=1.25)
        b.box((l_hand[0], l_hand[1], l_hand[2] + 0.05), (0.09, 0.12, 0.028), 110, trim, size=1.0)
    elif prop == "alembic_flask":
        b.ellipsoid((r_hand[0], r_hand[1] + 0.08, r_hand[2]), (0.09, 0.09, 0.09), 150, acc, size=1.25)
        b.tube((r_hand[0], r_hand[1] + 0.15, r_hand[2]), (r_hand[0], r_hand[1] + 0.28, r_hand[2]), 0.025, 0.022, 60, "#E2E8F0", size=1.1)
    elif prop == "globus_orb" or prop == "katar_scepter":
        b.ellipsoid((r_hand[0], r_hand[1] + 0.08, r_hand[2]), (0.09, 0.09, 0.09), 140, acc, size=1.25)
        b.tube((r_hand[0], r_hand[1] + 0.16, r_hand[2]), (r_hand[0], r_hand[1] + 0.28, r_hand[2]), 0.015, 0.015, 50, acc, size=1.2)
    elif prop == "fuchen_whisk":
        b.tube(r_hand, (r_hand[0] + 0.16, r_hand[1] + 0.24, r_hand[2]), 0.018, 0.015, 70, trim, size=1.0)
        b.ribbon_arc([(r_hand[0] + 0.16, r_hand[1] + 0.24, r_hand[2]), (r_hand[0] + 0.34, r_hand[1] + 0.18, r_hand[2]), (r_hand[0] + 0.42, r_hand[1] - 0.10, r_hand[2])], 0.05, 160, "#F8FAFC", size=1.15)
    elif prop == "folding_fan":
        b.disc((r_hand[0] + 0.08, r_hand[1] + 0.08, r_hand[2] + 0.04), 0.15, 0.015, 150, acc, axis="z", size=1.12)
    elif prop == "hand_scroll":
        b.tube((l_hand[0] - 0.04, l_hand[1] - 0.12, l_hand[2] + 0.04), (l_hand[0] + 0.04, l_hand[1] + 0.14, l_hand[2] + 0.04), 0.032, 0.032, 110, "#FEF3C7", size=1.1)
    elif prop == "kamandalu_pot":
        b.ellipsoid((l_hand[0], l_hand[1] - 0.10, l_hand[2]), (0.09, 0.095, 0.09), 130, acc, size=1.1)
    elif prop == "glowing_lotus":
        b.ellipsoid((l_hand[0], l_hand[1] + 0.09, l_hand[2]), (0.10, 0.07, 0.10), 160, acc, size=1.3)
    elif prop == "chakra_column":
        chakra_cols = ["#EF4444", "#F97316", "#FACC15", "#22C55E", "#38BDF8", "#6366F1", "#E879F9"]
        for i, cc in enumerate(chakra_cols):
            cy = 0.40 + i * 0.155
            b.ellipsoid((0.0, cy, 0.14), (0.042, 0.042, 0.042), 42, cc, size=1.4)

    # 6. Optional Back Halo / Aura
    if aura in ("gold_halo", "mandala_halo", "taiji_halo"):
        r_halo = 0.36 if aura == "gold_halo" else 0.44
        b.torus((0.0, y_hd + 0.04, -0.18), r_halo, 0.022, 260, acc, axis="z", size=1.25)
        if aura == "mandala_halo":
            b.torus((0.0, y_hd + 0.04, -0.18), r_halo * 0.72, 0.015, 160, p1, axis="z", size=1.15)
    elif aura == "whirl_ring":
        b.torus((0.0, 0.14, 0.0), 0.74, 0.024, 240, acc, axis="y", size=1.2)
    elif aura == "sound_waves":
        for rr in (0.16, 0.28):
            b.torus((0.56, y_hd + 0.30, 0.30), rr, 0.014, 110, acc, axis="x", size=1.25)

    return b.build()


# ---------------------------------------------------------------------------
# 2D Pixel-Art Character Builder (32x48 RGBA + 4-Frame Animation Sheet)
# ---------------------------------------------------------------------------

def _px_rect(arr: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int, int]):
    h, w = arr.shape[:2]
    x0, x1 = max(0, x0), min(w - 1, x1)
    y0, y1 = max(0, y0), min(h - 1, y1)
    if x0 <= x1 and y0 <= y1:
        arr[y0:y1 + 1, x0:x1 + 1] = col


def _px_set(arr: np.ndarray, x: int, y: int, col: tuple[int, int, int, int]):
    h, w = arr.shape[:2]
    if 0 <= x < w and 0 <= y < h:
        arr[y, x] = col


def _px_circle(arr: np.ndarray, cx: int, cy: int, rx: float, ry: float, col: tuple[int, int, int, int]):
    h, w = arr.shape[:2]
    for y in range(max(0, int(cy - ry - 1)), min(h, int(cy + ry + 2))):
        for x in range(max(0, int(cx - rx - 1)), min(w, int(cx + rx + 2))):
            if ((x - cx) / max(0.5, rx)) ** 2 + ((y - cy) / max(0.5, ry)) ** 2 <= 1.0:
                arr[y, x] = col


def _px_line(arr: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int, int], thick: int = 1):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        x = int(round(x0 + (x1 - x0) * i / steps))
        y = int(round(y0 + (y1 - y0) * i / steps))
        for dx in range(-(thick // 2), (thick + 1) // 2):
            for dy in range(-(thick // 2), (thick + 1) // 2):
                _px_set(arr, x + dx, y + dy, col)


def _add_pixel_outline(arr: np.ndarray) -> np.ndarray:
    """Add crisp 1px dark silhouette outline around non-transparent pixels."""
    out = arr.copy()
    h, w = arr.shape[:2]
    alpha = arr[:, :, 3] > 0
    for y in range(h):
        for x in range(w):
            if not alpha[y, x]:
                # Check 4-neighbors
                neighbors = []
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and alpha[ny, nx]:
                        neighbors.append(arr[ny, nx])
                if neighbors:
                    avg = np.mean(neighbors, axis=0)
                    out[y, x] = (int(avg[0] * 0.25), int(avg[1] * 0.25), int(avg[2] * 0.25), 255)
    return out


def build_character_pixel_frame(spec: dict[str, Any], frame_idx: int = 0) -> np.ndarray:
    """Render a 32x48 pixel-art RGBA frame with subtle 4-frame idle/sway animation."""
    w, h = 32, 48
    img = np.zeros((h, w, 4), dtype=np.uint8)

    skin = hex_rgba255(spec["skin"])
    skin_sh = shade_rgba(skin, 0.78)
    p1 = hex_rgba255(spec["primary"])
    p1_hi = shade_rgba(p1, 1.22)
    p1_sh = shade_rgba(p1, 0.72)
    p2 = hex_rgba255(spec["secondary"])
    p2_sh = shade_rgba(p2, 0.74)
    acc = hex_rgba255(spec["accent"])
    trim = hex_rgba255(spec["trim"])
    eye_col = (24, 20, 26, 255)

    garment = spec["garment"]
    headgear = spec["headgear"]
    pose = spec["pose"]
    prop = spec["prop"]
    beard = spec["beard"]
    aura = spec["aura"]

    # Subtle 4-frame animation offsets
    bob = [0, -1, 0, 1][frame_idx % 4]
    sway = [0, 1, 0, -1][frame_idx % 4]
    is_seated = (garment == "lotus_seated")
    cx = 16
    hy = (16 if is_seated else 13) + bob

    # 0. Back Halo / Aura / Veil
    if aura in ("gold_halo", "mandala_halo", "taiji_halo"):
        r_h = 8 if aura != "gold_halo" else 6
        for ang in np.linspace(0, 2 * np.pi, 36, endpoint=False):
            _px_set(img, int(round(cx + r_h * np.cos(ang))), int(round(hy + r_h * np.sin(ang))), acc)
    if prop in ("silk_veil", "celestial_ribbons"):
        _px_line(img, 6, hy + 18, 5, hy + 5, acc, 1)
        _px_line(img, 5, hy + 5, 16, hy - 5, acc, 1)
        _px_line(img, 16, hy - 5, 27, hy + 5, acc, 1)
        _px_line(img, 27, hy + 5, 26, hy + 18, acc, 1)

    # 1. Lower Body / Garment
    if is_seated:
        _px_circle(img, cx, hy + 19, 8, 3.5, p1)
        _px_circle(img, cx, hy + 18, 6, 2.2, p1_hi)
        _px_rect(img, cx - 4, hy + 6, cx + 4, hy + 16, skin)
        _px_rect(img, cx - 4, hy + 6, cx - 3, hy + 16, skin_sh)
    elif garment == "whirling_skirt":
        for row in range(14):
            hw = 4 + int(row * 0.65)
            _px_rect(img, cx - hw, hy + 15 + row, cx + hw, hy + 15 + row, p1)
            _px_set(img, cx - hw + 2, hy + 15 + row, p1_sh)
            _px_set(img, cx + hw - 2, hy + 15 + row, p1_hi)
        _px_rect(img, cx - 4, hy + 6, cx + 4, hy + 15, p1)
        _px_rect(img, cx - 4, hy + 14, cx + 4, hy + 15, p2)
    elif garment in ("lamellar_armor", "scale_cuirass", "plate_armor", "mingguang_armor", "fur_tunic"):
        # Cape behind
        _px_rect(img, cx - 6, hy + 7, cx + 6, hy + 26, p2_sh)
        # Legs + boots
        _px_rect(img, cx - 4, hy + 17, cx - 2, hy + 28, trim)
        _px_rect(img, cx + 2, hy + 17, cx + 4, hy + 28, trim)
        # Armored torso + skirt
        _px_rect(img, cx - 5, hy + 6, cx + 5, hy + 18, p1)
        _px_rect(img, cx - 3, hy + 7, cx + 2, hy + 13, p1_hi)
        _px_rect(img, cx - 5, hy + 15, cx + 5, hy + 16, acc)
        # Pauldrons
        _px_rect(img, cx - 7, hy + 6, cx - 5, hy + 9, p2)
        _px_rect(img, cx + 5, hy + 6, cx + 7, hy + 9, p2)
    elif garment == "samurai_hakama":
        _px_rect(img, cx - 6, hy + 16, cx - 1, hy + 28, p1)
        _px_rect(img, cx + 1, hy + 16, cx + 6, hy + 28, p1)
        _px_rect(img, cx - 5, hy + 6, cx + 5, hy + 16, p2)
        _px_rect(img, cx - 5, hy + 15, cx + 5, hy + 16, acc)
    elif garment == "dhoti_thread":
        _px_rect(img, cx - 5, hy + 16, cx + 5, hy + 28, p1)
        _px_rect(img, cx - 4, hy + 6, cx + 4, hy + 16, skin)
        _px_line(img, cx - 4, hy + 6, cx + 3, hy + 15, acc, 1)
    elif garment == "ephod_breastplate":
        _px_rect(img, cx - 6, hy + 16, cx + 6, hy + 29, p2)
        _px_rect(img, cx - 5, hy + 6, cx + 5, hy + 24, p1)
        # Hoshen glowing gems
        gem_px = [(239, 68, 68, 255), (250, 204, 21, 255), (34, 197, 94, 255), (56, 189, 248, 255)]
        for gy in range(3):
            for gx in range(3):
                _px_set(img, cx - 1 + gx, hy + 9 + gy, gem_px[(gy * 3 + gx) % 4])
    else:
        # Flowing robe / dress / kaftan / tunic
        for row in range(23):
            hw = 4 + (1 if row > 8 else 0) + (1 if row > 15 else 0)
            col_r = p1 if row % 5 != 0 else p1_hi
            _px_rect(img, cx - hw, hy + 6 + row, cx + hw, hy + 6 + row, col_r)
            _px_set(img, cx - hw, hy + 6 + row, p1_sh)
        _px_rect(img, cx - 5, hy + 14, cx + 5, hy + 15, p2)
        _px_line(img, cx - 4, hy + 7, cx + 3, hy + 14, p2, 1)

    # 2. Head & Face
    _px_circle(img, cx, hy, 4.0, 4.3, skin)
    _px_set(img, cx - 2, hy, eye_col)
    _px_set(img, cx + 2, hy, eye_col)
    # Beard
    if beard == "long":
        _px_rect(img, cx - 2, hy + 2, cx + 2, hy + 8, trim)
        _px_rect(img, cx - 1, hy + 8, cx + 1, hy + 10, trim)
    elif beard in ("full", "braided"):
        _px_rect(img, cx - 3, hy + 2, cx + 3, hy + 6, trim)
    elif beard in ("short", "pointed"):
        _px_rect(img, cx - 2, hy + 2, cx + 2, hy + 5, trim)

    # 3. Cultural Headgear
    if headgear == "keffiyeh":
        _px_rect(img, cx - 5, hy - 5, cx + 5, hy + 4, acc)
        _px_circle(img, cx, hy, 3.2, 3.3, skin)
        _px_set(img, cx - 2, hy, eye_col)
        _px_set(img, cx + 2, hy, eye_col)
        _px_rect(img, cx - 5, hy - 5, cx + 5, hy - 4, trim)
    elif headgear == "sikke_hat":
        _px_rect(img, cx - 3, hy - 11, cx + 3, hy - 4, trim)
    elif headgear == "persian_tiara":
        _px_rect(img, cx - 4, hy - 9, cx + 4, hy - 4, acc)
        _px_rect(img, cx - 5, hy - 10, cx + 5, hy - 9, acc)
    elif headgear in ("turban_large", "turban_wide", "mughal_turban", "rajput_pagri"):
        _px_circle(img, cx, hy - 4, 6.0, 3.2, p2)
        _px_set(img, cx, hy - 5, acc)
        if headgear in ("mughal_turban", "rajput_pagri"):
            _px_line(img, cx, hy - 7, cx + 2, hy - 11, acc, 1)
    elif headgear == "spired_helm":
        _px_circle(img, cx, hy - 3, 4.5, 3.0, p2)
        _px_line(img, cx, hy - 6, cx, hy - 11, acc, 1)
    elif headgear == "crescent_diadem":
        _px_rect(img, cx - 4, hy - 5, cx + 4, hy - 4, acc)
        _px_set(img, cx - 1, hy - 7, acc)
        _px_set(img, cx + 1, hy - 7, acc)
        _px_set(img, cx, hy - 6, acc)
    elif headgear == "priest_mitre":
        _px_circle(img, cx, hy - 5, 5.2, 3.0, p2)
        _px_rect(img, cx - 2, hy - 5, cx + 2, hy - 4, acc)
    elif headgear in ("tallit_hood", "white_hood", "monk_cowl"):
        _px_rect(img, cx - 5, hy - 5, cx + 5, hy + 5, p1)
        _px_circle(img, cx, hy, 3.0, 3.3, skin)
        _px_set(img, cx - 2, hy, eye_col)
        _px_set(img, cx + 2, hy, eye_col)
        if headgear == "tallit_hood":
            _px_rect(img, cx - 5, hy - 4, cx + 5, hy - 4, p2)
    elif headgear == "plumed_helm":
        _px_circle(img, cx, hy - 1, 4.5, 4.5, p1)
        _px_rect(img, cx - 3, hy, cx + 3, hy, (30, 35, 45, 255))
        _px_line(img, cx, hy - 6, cx - 4, hy - 10, p2, 2)
    elif headgear == "velvet_beret":
        _px_circle(img, cx + 1, hy - 5, 6.0, 2.4, p1)
    elif headgear == "antler_crown":
        _px_rect(img, cx - 4, hy - 5, cx + 4, hy - 4, p1)
        _px_line(img, cx - 4, hy - 5, cx - 8, hy - 11, trim, 1)
        _px_line(img, cx + 4, hy - 5, cx + 8, hy - 11, trim, 1)
    elif headgear == "laurel_wreath":
        _px_rect(img, cx - 4, hy - 4, cx + 4, hy - 3, acc)
    elif headgear == "byzantine_crown":
        _px_rect(img, cx - 4, hy - 8, cx + 4, hy - 4, p2)
        _px_line(img, cx - 5, hy - 4, cx - 5, hy + 2, acc, 1)
        _px_line(img, cx + 5, hy - 4, cx + 5, hy + 2, acc, 1)
    elif headgear in ("nordic_helm", "bronze_helm", "general_helm"):
        _px_circle(img, cx, hy - 3, 4.5, 2.8, p2 if headgear != "nordic_helm" else trim)
        if headgear == "general_helm":
            _px_line(img, cx, hy - 6, cx, hy - 11, p1, 2)
        elif headgear == "nordic_helm":
            _px_line(img, cx - 4, hy - 4, cx - 7, hy - 8, acc, 1)
            _px_line(img, cx + 4, hy - 4, cx + 7, hy - 8, acc, 1)
    elif headgear == "daoist_topknot":
        _px_rect(img, cx - 2, hy - 7, cx + 2, hy - 4, trim)
        _px_line(img, cx - 5, hy - 6, cx + 5, hy - 6, acc, 1)
    elif headgear == "futou_cap":
        _px_rect(img, cx - 4, hy - 7, cx + 4, hy - 4, (30, 41, 59, 255))
        _px_line(img, cx - 10, hy - 5, cx + 10, hy - 5, (30, 41, 59, 255), 1)
    elif headgear == "kasa_hat":
        _px_line(img, cx - 11, hy - 3, cx + 11, hy - 3, (212, 163, 115, 255), 2)
        _px_line(img, cx - 7, hy - 5, cx + 7, hy - 5, (212, 163, 115, 255), 2)
        _px_rect(img, cx - 3, hy - 7, cx + 3, hy - 6, (186, 136, 88, 255))
    elif headgear == "phoenix_hairbun":
        _px_circle(img, cx - 3, hy - 5, 2.2, 2.2, (30, 27, 24, 255))
        _px_circle(img, cx + 3, hy - 5, 2.2, 2.2, (30, 27, 24, 255))
        _px_rect(img, cx - 2, hy - 6, cx + 2, hy - 5, acc)
    elif headgear == "joseon_gat":
        _px_line(img, cx - 10, hy - 4, cx + 10, hy - 4, (17, 24, 39, 255), 1)
        _px_rect(img, cx - 4, hy - 9, cx + 4, hy - 4, (31, 41, 55, 255))
    elif headgear == "jata_bun":
        _px_rect(img, cx - 3, hy - 9, cx + 3, hy - 4, (45, 30, 22, 255))
        _px_set(img, cx, hy - 7, acc)
    elif headgear in ("temple_crown", "bodhisattva_crown"):
        _px_rect(img, cx - 4, hy - 7, cx + 4, hy - 4, acc)
        _px_rect(img, cx - 2, hy - 10, cx + 2, hy - 7, acc)
    elif headgear == "headband":
        _px_rect(img, cx - 4, hy - 3, cx + 4, hy - 3, acc)

    # 4. Arms & Props
    arm_c = p1 if garment not in ("dhoti_thread", "lotus_seated") else skin
    if pose == "whirling_arms":
        _px_line(img, cx - 5, hy + 7, cx - 12, hy + 8 + sway, arm_c, 2)
        _px_line(img, cx + 5, hy + 7, cx + 12, hy + 3 - sway, arm_c, 2)
    elif pose in ("priestly_blessing", "prophecy_point"):
        _px_line(img, cx - 5, hy + 7, cx - 9, hy + 3, arm_c, 2)
        _px_line(img, cx + 5, hy + 7, cx + 9, hy + 2, arm_c, 2)
    elif pose in ("dance_sway", "tribhanga_dance"):
        _px_line(img, cx - 5, hy + 7, cx - 10, hy + 3 + sway, arm_c, 2)
        _px_line(img, cx + 5, hy + 7, cx + 10, hy + 11 - sway, arm_c, 2)
    elif pose == "meditation_lotus":
        _px_line(img, cx - 4, hy + 7, cx - 6, hy + 15, skin, 2)
        _px_line(img, cx + 4, hy + 7, cx + 6, hy + 15, skin, 2)
    else:
        _px_line(img, cx - 5, hy + 7, cx - 8, hy + 14 + sway, arm_c, 2)
        _px_line(img, cx + 5, hy + 7, cx + 8, hy + 12 - sway, arm_c, 2)

    # Key Props
    if prop in ("walking_staff", "gnarled_staff", "oak_orb_staff", "khakkhara_staff"):
        _px_line(img, cx + 10, hy - 5, cx + 10, hy + 28, trim, 1)
        if prop in ("oak_orb_staff", "khakkhara_staff"):
            _px_circle(img, cx + 10, hy - 6, 2.2, 2.2, acc)
    elif prop in ("scimitar_shield", "axe_round_shield", "spear_shield"):
        _px_circle(img, cx - 9, hy + 13, 3.8, 4.2, p2)
        _px_set(img, cx - 9, hy + 13, acc)
        if prop == "spear_shield":
            _px_line(img, cx + 10, hy - 8, cx + 10, hy + 28, trim, 1)
            _px_rect(img, cx + 9, hy - 10, cx + 11, hy - 7, acc)
        else:
            _px_line(img, cx + 8, hy + 11, cx + 13, hy + 1, (226, 232, 240, 255), 1)
    elif prop == "greatsword":
        _px_line(img, cx + 2, hy + 9, cx + 2, hy + 28, (241, 245, 249, 255), 2)
        _px_line(img, cx - 2, hy + 11, cx + 6, hy + 11, trim, 1)
    elif prop == "long_halberd":
        _px_line(img, cx + 10, hy - 8, cx + 10, hy + 28, trim, 1)
        _px_rect(img, cx + 10, hy - 6, cx + 13, hy - 2, acc)
    elif prop == "katana_blade":
        _px_line(img, cx + 7, hy + 13, cx + 14, hy + 5, (248, 250, 252, 255), 1)
    elif prop == "torah_scroll":
        _px_rect(img, cx - 5, hy + 11, cx + 5, hy + 17, (254, 243, 199, 255))
        _px_line(img, cx - 6, hy + 9, cx - 6, hy + 19, trim, 1)
        _px_line(img, cx + 6, hy + 9, cx + 6, hy + 19, trim, 1)
    elif prop == "kinnor_harp":
        _px_rect(img, cx - 4, hy + 9, cx + 4, hy + 17, acc)
        _px_rect(img, cx - 3, hy + 10, cx + 3, hy + 16, (0, 0, 0, 0))
        _px_line(img, cx - 1, hy + 10, cx - 1, hy + 16, acc, 1)
        _px_line(img, cx + 1, hy + 10, cx + 1, hy + 16, acc, 1)
    elif prop == "sitar_instrument":
        _px_circle(img, cx + 5, hy + 16, 3.0, 3.0, p2)
        _px_line(img, cx + 4, hy + 15, cx - 7, hy + 3, trim, 1)
    elif prop == "shofar_horn":
        _px_line(img, cx + 3, hy + 1, cx + 12, hy - 3, acc, 2)
    elif prop in ("fire_censer", "oil_lamp_jar", "lantern_book", "alembic_flask", "globus_orb", "katar_scepter", "glowing_lotus"):
        _px_circle(img, cx + 9, hy + 11, 2.2, 2.2, acc)
    elif prop == "astrolabe":
        _px_circle(img, cx + 9, hy + 10, 3.0, 3.0, acc)
        _px_circle(img, cx + 9, hy + 10, 1.5, 1.5, p1)
    elif prop == "balance_scales":
        _px_line(img, cx + 6, hy + 10, cx + 13, hy + 10, acc, 1)
        _px_rect(img, cx + 6, hy + 13, cx + 8, hy + 14, acc)
        _px_rect(img, cx + 11, hy + 13, cx + 13, hy + 14, acc)
    elif prop == "fuchen_whisk":
        _px_line(img, cx + 8, hy + 11, cx + 13, hy + 5, (248, 250, 252, 255), 2)
    elif prop == "folding_fan":
        _px_circle(img, cx + 9, hy + 10, 3.0, 2.4, acc)
    elif prop == "chakra_column":
        c_cols = [(239, 68, 68, 255), (249, 115, 22, 255), (250, 204, 21, 255), (34, 197, 94, 255), (56, 189, 248, 255), (168, 85, 247, 255)]
        for ci, cc in enumerate(c_cols):
            _px_set(img, cx, hy + 16 - ci * 2, cc)

    return _add_pixel_outline(img)


# ---------------------------------------------------------------------------
# Main Seeding Pipeline
# ---------------------------------------------------------------------------

def main():
    store = ElementAssetStore()
    sprite_root = PROJ_ROOT / "assets" / "sprites" / "characters"
    sprite_root.mkdir(parents=True, exist_ok=True)

    pool_entries: list[dict[str, Any]] = []
    sprite_index: list[dict[str, Any]] = []

    print(f"[seed_characters] Building {len(CHARACTER_SPECS)} multicultural characters (3D point-cloud + 2D pixel-art)...")
    for idx, spec in enumerate(CHARACTER_SPECS):
        cid = spec["id"]
        style = spec["style"]
        seed = 7000 + idx * 97

        # 1. Build & save 3D point cloud
        xyz, rgb, sz = build_character_pointcloud(spec, seed=seed)
        tags = [
            "character", "humanoid", style, spec["style_zh"],
            spec["headgear"], spec["garment"], spec["pose"],
        ]
        meta = store.save_element(
            element_id=cid,
            xyz=xyz,
            rgb=rgb,
            size=sz,
            category="character_part",
            model_type="point_cloud",
            default_motion=spec["motion"],
            description=f"{spec['style_zh']}人物点云模型：{spec['name_zh']} ({spec['name_en']})",
            tags=tags,
            pivot="bottom_center",
            author="vibe_character_library_v1",
            version="1.0.0",
        )

        # 2. Build & save 2D pixel-art sprite (32x48) + 4-frame animated sheet (128x48)
        style_dir = sprite_root / style
        style_dir.mkdir(parents=True, exist_ok=True)
        frames = [build_character_pixel_frame(spec, f) for f in range(4)]
        single_path = style_dir / f"{cid}.png"
        sheet_path = style_dir / f"{cid}_sheet.png"

        Image.fromarray(frames[0], mode="RGBA").save(single_path)
        sheet = np.concatenate(frames, axis=1)  # 48 x 128 x 4
        Image.fromarray(sheet, mode="RGBA").save(sheet_path)

        rel_single = str(single_path.relative_to(PROJ_ROOT))
        rel_sheet = str(sheet_path.relative_to(PROJ_ROOT))

        entry = {
            "id": cid,
            "style": style,
            "style_zh": spec["style_zh"],
            "name_zh": spec["name_zh"],
            "name_en": spec["name_en"],
            "default_motion": spec["motion"],
            "point_cloud": {
                "element_id": cid,
                "npz_path": f"assets/elements/{cid}.npz",
                "point_count": int(len(xyz)),
                "bounds": {"min": meta.get("bounds_min"), "max": meta.get("bounds_max")},
            },
            "pixel": {
                "sprite_path": rel_single,
                "sheet_path": rel_sheet,
                "frame_size": [32, 48],
                "frames": 4,
            },
            "palette": {
                "primary": spec["primary"],
                "secondary": spec["secondary"],
                "accent": spec["accent"],
            },
        }
        pool_entries.append(entry)
        sprite_index.append({
            "id": cid,
            "style": style,
            "name_zh": spec["name_zh"],
            "name_en": spec["name_en"],
            "sprite_path": rel_single,
            "sheet_path": rel_sheet,
            "frame_size": [32, 48],
            "frames": 4,
        })

    # Write pixel sprite index & unified character pool catalog
    with open(sprite_root / "index.json", "w", encoding="utf-8") as f:
        json.dump({"schema_version": "1.0", "total_sprites": len(sprite_index), "sprites": sprite_index}, f, ensure_ascii=False, indent=2)

    pool_path = PROJ_ROOT / "assets" / "character_pool.json"
    with open(pool_path, "w", encoding="utf-8") as f:
        json.dump({
            "schema_version": "1.0",
            "total_characters": len(pool_entries),
            "styles": ["middle_eastern", "hebrew", "european", "east_asian", "indian"],
            "characters": pool_entries,
        }, f, ensure_ascii=False, indent=2)

    # Print summary by style
    counts = {}
    for e in pool_entries:
        counts[e["style"]] = counts.get(e["style"], 0) + 1
    print(f"[seed_characters] Done! Total={len(pool_entries)} | By style: {counts}")
    print(f"[seed_characters] Saved catalog to {pool_path}")


if __name__ == "__main__":
    main()
