#!/usr/bin/env python3
"""
Seed the 5 new atomic point-cloud elements required by the Gospel of Judas 8-minute script:
  1. luminous_cloud_canopy  (fx_energy, magnetic_swirl, center)
  2. mortal_shell_husk      (character_part, seismic_tremor, bottom_center)
  3. silver_coins_stack     (prop, static, bottom_center)
  4. thirteenth_star_core   (fx_energy, heartbeat_pulse, center)
  5. twelve_archons_ring    (fx_energy, vortex_spin, center)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

from scene_graph.asset_store import ElementAssetStore


def _normalize_bottom_center(xyz: np.ndarray) -> np.ndarray:
    xyz = xyz.astype(np.float32)
    cx = 0.5 * (xyz[:, 0].min() + xyz[:, 0].max())
    cz = 0.5 * (xyz[:, 2].min() + xyz[:, 2].max())
    min_y = xyz[:, 1].min()
    xyz[:, 0] -= cx
    xyz[:, 1] -= min_y
    xyz[:, 2] -= cz
    return xyz


def _normalize_center(xyz: np.ndarray) -> np.ndarray:
    xyz = xyz.astype(np.float32)
    c = 0.5 * (xyz.min(axis=0) + xyz.max(axis=0))
    return xyz - c


def build_luminous_cloud_canopy(rng: np.random.Generator):
    """Volumetric billowing sacred luminous cloud canopy (pale cyan + pure white core)."""
    pts, cols = [], []
    # 1. Central billowing cloud lobes (9 overlapping soft ellipsoids)
    lobes = [
        (0.0, 0.06, 0.0, 0.58, 0.24, 0.48, 950),
        (-0.36, 0.00, 0.08, 0.36, 0.18, 0.34, 480),
        (0.36, 0.01, -0.06, 0.36, 0.18, 0.34, 480),
        (-0.18, 0.14, -0.14, 0.34, 0.19, 0.30, 360),
        (0.20, 0.13, 0.14, 0.34, 0.19, 0.30, 360),
        (0.0, -0.08, 0.0, 0.44, 0.12, 0.38, 320),
        (-0.52, -0.06, -0.05, 0.24, 0.12, 0.22, 200),
        (0.52, -0.05, 0.05, 0.24, 0.12, 0.22, 200),
    ]
    for cx, cy, cz, rx, ry, rz, n in lobes:
        u = rng.uniform(-1.0, 1.0, n)
        phi = rng.uniform(0.0, math.tau, n)
        # Shell-weighted radial distribution so cloud has crisp luminous rim + soft interior
        r = rng.beta(2.2, 1.1, n)
        s = np.sqrt(np.maximum(0.0, 1.0 - u * u))
        x = cx + rx * r * s * np.cos(phi)
        y = cy + ry * r * u
        z = cz + rz * r * s * np.sin(phi)
        # Organic billowing displacement
        wave = 0.035 * np.sin(x * 7.5 + z * 6.0) * np.cos(y * 9.0)
        y = y + wave
        p = np.stack([x, y, z], axis=-1)
        pts.append(p)
        # Luminous core white-cyan transitioning to deeper sky blue at outer rim
        dist_core = np.sqrt((x / 0.72) ** 2 + (y / 0.32) ** 2 + (z / 0.62) ** 2)
        t = np.clip(dist_core, 0.0, 1.0)
        c = np.stack([
            0.96 * (1.0 - t) + 0.30 * t,
            0.98 * (1.0 - t) + 0.74 * t,
            1.00 * (1.0 - t) + 0.98 * t,
        ], axis=-1)
        cols.append(c)

    # 2. Delicate swirling halo wisps beneath canopy
    n_wisp = 450
    ang = rng.uniform(0.0, math.tau, n_wisp)
    rad = rng.uniform(0.32, 0.78, n_wisp)
    wy = -0.10 + 0.06 * np.sin(ang * 3.0) + rng.normal(0.0, 0.025, n_wisp)
    wx = rad * np.cos(ang)
    wz = rad * np.sin(ang) * 0.82
    pts.append(np.stack([wx, wy, wz], axis=-1))
    cols.append(np.tile(np.array([0.62, 0.88, 1.0], dtype=np.float32), (n_wisp, 1)))

    xyz = _normalize_center(np.concatenate(pts, axis=0))
    rgb = np.clip(np.concatenate(cols, axis=0), 0.0, 1.0).astype(np.float32)
    return xyz, rgb


def build_mortal_shell_husk(rng: np.random.Generator):
    """Hollow cracked earthen/ash-stone mortal humanoid husk (point cloud surface)."""
    pts, cols = [], []

    def add_limb_shell(p0, p1, r0, r1, n, crack_prob=0.18):
        p0 = np.array(p0, dtype=np.float32)
        p1 = np.array(p1, dtype=np.float32)
        axis = p1 - p0
        length = float(np.linalg.norm(axis))
        if length < 1e-5:
            return
        u_vec = axis / length
        ref = np.array([0.0, 0.0, 1.0], dtype=np.float32) if abs(u_vec[2]) < 0.9 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
        v1 = np.cross(u_vec, ref)
        v1 /= np.linalg.norm(v1)
        v2 = np.cross(u_vec, v1)

        t = rng.uniform(0.0, 1.0, n)
        ang = rng.uniform(0.0, math.tau, n)
        rad = r0 * (1.0 - t) + r1 * t
        # Slight weathered irregularity
        rad = rad * (1.0 + 0.07 * np.sin(ang * 5.0 + t * 8.0))
        p = (
            p0[None, :]
            + axis[None, :] * t[:, None]
            + (v1[None, :] * np.cos(ang)[:, None] + v2[None, :] * np.sin(ang)[:, None]) * rad[:, None]
        )
        # Cracks glowing faintly amber-ash along fractures
        crack = (np.abs(np.sin(ang * 3.0 + t * 9.0)) < crack_prob).astype(np.float32)
        base_col = np.array([0.48, 0.45, 0.42], dtype=np.float32)
        crack_col = np.array([0.85, 0.52, 0.24], dtype=np.float32)
        c = base_col[None, :] * (1.0 - crack[:, None]) + crack_col[None, :] * crack[:, None]
        c *= rng.uniform(0.84, 1.12, (n, 1)).astype(np.float32)
        pts.append(p)
        cols.append(c)

    # Torso husk (split slightly open in front chest to suggest shedding shell)
    n_torso = 1100
    t = rng.uniform(0.0, 1.0, n_torso)
    # Leave a vertical glowing fissure in front (+Z)
    ang = rng.uniform(-math.pi * 0.85, math.pi * 0.85, n_torso) + math.pi
    rx = 0.18 - 0.03 * np.cos(t * math.pi)
    rz = 0.11 - 0.015 * np.cos(t * math.pi)
    ty = 0.46 + t * 0.46
    tx = rx * np.sin(ang)
    tz = rz * np.cos(ang)
    p_torso = np.stack([tx, ty, tz], axis=-1)
    edge_glow = np.exp(-((np.abs(ang - math.pi) - math.pi * 0.85) ** 2) / 0.06)
    c_torso = np.stack([
        0.46 + 0.48 * edge_glow,
        0.43 + 0.34 * edge_glow,
        0.41 + 0.10 * edge_glow,
    ], axis=-1) * rng.uniform(0.85, 1.12, (n_torso, 1))
    pts.append(p_torso)
    cols.append(c_torso)

    # Head husk
    n_head = 420
    u = rng.uniform(-1.0, 1.0, n_head)
    phi = rng.uniform(0.0, math.tau, n_head)
    s = np.sqrt(np.maximum(0.0, 1.0 - u * u))
    hx = 0.095 * s * np.cos(phi)
    hy = 1.04 + 0.115 * u
    hz = 0.105 * s * np.sin(phi)
    pts.append(np.stack([hx, hy, hz], axis=-1))
    cols.append(np.tile(np.array([0.52, 0.49, 0.46], dtype=np.float32), (n_head, 1)) * rng.uniform(0.82, 1.12, (n_head, 1)))

    # Limbs (arms slightly open, legs rooted)
    add_limb_shell((-0.18, 0.88, 0.0), (-0.31, 0.56, 0.04), 0.055, 0.042, 260)
    add_limb_shell((0.18, 0.88, 0.0), (0.31, 0.56, 0.04), 0.055, 0.042, 260)
    add_limb_shell((-0.09, 0.48, 0.0), (-0.11, 0.0, 0.0), 0.072, 0.052, 340)
    add_limb_shell((0.09, 0.48, 0.0), (0.11, 0.0, 0.0), 0.072, 0.052, 340)

    # Flaking husk fragments peeling outward
    n_flake = 280
    fa = rng.uniform(0.0, math.tau, n_flake)
    fr = rng.uniform(0.24, 0.42, n_flake)
    fy = rng.uniform(0.20, 1.08, n_flake)
    pts.append(np.stack([fr * np.cos(fa), fy, fr * np.sin(fa)], axis=-1))
    cols.append(np.tile(np.array([0.78, 0.54, 0.30], dtype=np.float32), (n_flake, 1)))

    xyz = _normalize_bottom_center(np.concatenate(pts, axis=0))
    rgb = np.clip(np.concatenate(cols, axis=0), 0.0, 1.0).astype(np.float32)
    return xyz, rgb


def build_silver_coins_stack(rng: np.random.Generator):
    """Neat stacks + scattered ancient silver coins on y=0 with crisp rims."""
    pts, cols = [], []

    def add_coin(cx, cy, cz, radius, thickness, tilt_x=0.0, tilt_z=0.0, n_rim=68, n_face=52):
        # Rim
        ang = rng.uniform(0.0, math.tau, n_rim)
        yy = rng.uniform(0.0, thickness, n_rim)
        rx = radius * np.cos(ang)
        rz = radius * np.sin(ang)
        # Top face (with subtle embossed inner ring)
        r_f = radius * np.sqrt(rng.uniform(0.0, 1.0, n_face))
        a_f = rng.uniform(0.0, math.tau, n_face)
        fx = r_f * np.cos(a_f)
        fz = r_f * np.sin(a_f)
        fy = np.full(n_face, thickness, dtype=np.float32) + 0.004 * np.cos(r_f / radius * math.pi * 3.0)

        lx = np.concatenate([rx, fx])
        ly = np.concatenate([yy, fy])
        lz = np.concatenate([rz, fz])

        if abs(tilt_x) > 1e-4:
            ct, st = math.cos(tilt_x), math.sin(tilt_x)
            ly, lz = ly * ct - lz * st, ly * st + lz * ct
        if abs(tilt_z) > 1e-4:
            ct, st = math.cos(tilt_z), math.sin(tilt_z)
            lx, ly = lx * ct - ly * st, lx * st + ly * ct

        p = np.stack([lx + cx, ly + cy, lz + cz], axis=-1)
        pts.append(p)
        # Cool metallic silver-white with subtle warm sheen on rim
        n_tot = n_rim + n_face
        base = np.array([0.84, 0.88, 0.94], dtype=np.float32)
        c = base[None, :] * rng.uniform(0.82, 1.10, (n_tot, 1)).astype(np.float32)
        c[:n_rim] *= np.array([1.04, 1.01, 0.96], dtype=np.float32)
        cols.append(c)

    # Main tall stack (10 coins)
    r_c = 0.15
    th = 0.026
    for i in range(10):
        jx = float(rng.uniform(-0.008, 0.008))
        jz = float(rng.uniform(-0.008, 0.008))
        add_coin(-0.14 + jx, i * th, -0.04 + jz, r_c, th)

    # Second medium stack (7 coins)
    for i in range(7):
        jx = float(rng.uniform(-0.008, 0.008))
        jz = float(rng.uniform(-0.008, 0.008))
        add_coin(0.16 + jx, i * th, -0.08 + jz, r_c * 0.96, th)

    # Third shorter stack (4 coins)
    for i in range(4):
        add_coin(0.02, i * th, 0.16, r_c * 0.94, th)

    # 3 scattered foreground coins (one leaning slightly)
    add_coin(-0.28, 0.0, 0.22, r_c * 0.92, th)
    add_coin(0.28, 0.0, 0.20, r_c * 0.92, th)
    add_coin(0.02, 0.04, 0.04, r_c * 0.92, th, tilt_x=0.35, tilt_z=-0.20)

    xyz = _normalize_bottom_center(np.concatenate(pts, axis=0))
    rgb = np.clip(np.concatenate(cols, axis=0), 0.0, 1.0).astype(np.float32)
    return xyz, rgb


def build_thirteenth_star_core(rng: np.random.Generator):
    """Radiant 13-rayed star core with inner plasma sphere and twin inclined halos."""
    pts, cols = [], []

    # 1. Inner luminous star sphere
    n_core = 900
    u = rng.uniform(-1.0, 1.0, n_core)
    phi = rng.uniform(0.0, math.tau, n_core)
    r = 0.16 * (rng.uniform(0.3, 1.0, n_core) ** 0.5)
    s = np.sqrt(np.maximum(0.0, 1.0 - u * u))
    pts.append(np.stack([r * s * np.cos(phi), r * u, r * s * np.sin(phi)], axis=-1))
    cols.append(np.tile(np.array([0.97, 0.97, 1.0], dtype=np.float32), (n_core, 1)))

    # 2. 13 sharp 3D star rays (equatorial + polar inclination)
    for k in range(13):
        n_ray = 110
        t = rng.uniform(0.0, 1.0, n_ray) ** 1.3
        az = k * (math.tau / 13.0)
        el = 0.38 * math.sin(k * 2.1)
        ray_len = 0.56 if (k % 2 == 0) else 0.42
        dx = math.cos(el) * math.cos(az)
        dy = math.sin(el)
        dz = math.cos(el) * math.sin(az)
        spread = (1.0 - t) * 0.032 + 0.004
        px = dx * (0.14 + t * ray_len) + rng.normal(0.0, spread, n_ray)
        py = dy * (0.14 + t * ray_len) + rng.normal(0.0, spread, n_ray)
        pz = dz * (0.14 + t * ray_len) + rng.normal(0.0, spread, n_ray)
        pts.append(np.stack([px, py, pz], axis=-1))
        # White-gold core fading into radiant indigo-violet tips
        c = np.stack([
            0.98 * (1.0 - t) + 0.58 * t,
            0.95 * (1.0 - t) + 0.56 * t,
            1.00 * (1.0 - t) + 0.98 * t,
        ], axis=-1)
        cols.append(c)

    # 3. Twin inclined energy rings
    for tilt in (0.48, -0.52):
        n_ring = 420
        ang = rng.uniform(0.0, math.tau, n_ring)
        rad = 0.38 + rng.normal(0.0, 0.015, n_ring)
        x = rad * np.cos(ang)
        y = rng.normal(0.0, 0.012, n_ring)
        z = rad * np.sin(ang)
        ct, st = math.cos(tilt), math.sin(tilt)
        ry = y * ct - z * st
        rz = y * st + z * ct
        pts.append(np.stack([x, ry, rz], axis=-1))
        cols.append(np.tile(np.array([0.70, 0.72, 1.0], dtype=np.float32), (n_ring, 1)))

    xyz = _normalize_center(np.concatenate(pts, axis=0))
    rgb = np.clip(np.concatenate(cols, axis=0), 0.0, 1.0).astype(np.float32)
    return xyz, rgb


def build_twelve_archons_ring(rng: np.random.Generator):
    """12-node zodiacal/archon orbital ring with outer/inner bands and 12 glowing archon spheres."""
    pts, cols = [], []

    # 1. Outer and inner concentric zodiacal rings
    for rad, n_r, col_base in (
        (0.62, 900, np.array([0.82, 0.36, 0.24], dtype=np.float32)),
        (0.48, 650, np.array([0.55, 0.58, 0.85], dtype=np.float32)),
    ):
        ang = rng.uniform(0.0, math.tau, n_r)
        rr = rad + rng.normal(0.0, 0.014, n_r)
        yy = rng.normal(0.0, 0.018, n_r)
        pts.append(np.stack([rr * np.cos(ang), yy, rr * np.sin(ang)], axis=-1))
        cols.append(col_base[None, :] * rng.uniform(0.85, 1.15, (n_r, 1)))

    # 2. 12 distinct archon nodes evenly spaced around the ring + radial spokes
    for k in range(12):
        az = k * (math.tau / 12.0)
        cx = 0.55 * math.cos(az)
        cz = 0.55 * math.sin(az)
        # Archon orb
        n_orb = 95
        u = rng.uniform(-1.0, 1.0, n_orb)
        phi = rng.uniform(0.0, math.tau, n_orb)
        r = 0.055 * (rng.uniform(0.2, 1.0, n_orb) ** 0.45)
        s = np.sqrt(np.maximum(0.0, 1.0 - u * u))
        pts.append(np.stack([cx + r * s * np.cos(phi), r * u, cz + r * s * np.sin(phi)], axis=-1))
        # Alternate warm crimson-amber & cold starlight indigo nodes
        node_col = np.array([1.0, 0.56, 0.28], dtype=np.float32) if (k % 2 == 0) else np.array([0.78, 0.84, 1.0], dtype=np.float32)
        cols.append(np.tile(node_col, (n_orb, 1)))

        # Subtle radial tick spoke between inner & outer rings
        n_sp = 24
        t = rng.uniform(0.48, 0.62, n_sp)
        pts.append(np.stack([t * math.cos(az), rng.normal(0.0, 0.008, n_sp), t * math.sin(az)], axis=-1))
        cols.append(np.tile(np.array([0.92, 0.72, 0.45], dtype=np.float32), (n_sp, 1)))

    xyz = _normalize_center(np.concatenate(pts, axis=0))
    rgb = np.clip(np.concatenate(cols, axis=0), 0.0, 1.0).astype(np.float32)
    return xyz, rgb


def main() -> None:
    store = ElementAssetStore()
    rng = np.random.default_rng(777)

    specs = [
        (
            "luminous_cloud_canopy",
            build_luminous_cloud_canopy,
            "fx_energy",
            "magnetic_swirl",
            "center",
            "随耶稣降临缓缓散开的淡蓝发光圣云",
            ["judas", "cloud", "sacred", "point_cloud", "gnostic"],
        ),
        (
            "mortal_shell_husk",
            build_mortal_shell_husk,
            "character_part",
            "seismic_tremor",
            "bottom_center",
            "由执政官捏塑而成的沉重暗灰肉身外壳点云",
            ["judas", "husk", "mortal", "shell", "point_cloud"],
        ),
        (
            "silver_coins_stack",
            build_silver_coins_stack,
            "prop",
            "static",
            "bottom_center",
            "堆叠齐整的古代银币点云，冰冷无情",
            ["judas", "silver", "coins", "prop", "static"],
        ),
        (
            "thirteenth_star_core",
            build_thirteenth_star_core,
            "fx_energy",
            "heartbeat_pulse",
            "center",
            "于犹大头顶悄然浮现的靛紫第十三星核",
            ["judas", "star", "thirteenth", "daimon", "point_cloud"],
        ),
        (
            "twelve_archons_ring",
            build_twelve_archons_ring,
            "fx_energy",
            "vortex_spin",
            "center",
            "正在合拢补齐第十二位的旋转星环",
            ["judas", "archons", "twelve", "zodiac", "ring"],
        ),
    ]

    for eid, fn, cat, mot, pivot, desc, tags in specs:
        xyz, rgb = fn(rng)
        meta = store.save_element(
            element_id=eid,
            xyz=xyz,
            rgb=rgb,
            category=cat,
            model_type="point_cloud",
            default_motion=mot,
            description=desc,
            tags=tags,
            pivot=pivot,
            author="vibe_v7_judas_seeder",
        )
        print(f"[ok] Saved {eid:24s} | pts={meta['point_count']:4d} | bounds={meta['bounds_min']} -> {meta['bounds_max']}")


if __name__ == "__main__":
    main()
