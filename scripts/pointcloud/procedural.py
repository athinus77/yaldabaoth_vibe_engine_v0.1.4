#!/usr/bin/env python3
"""
Script-to-3D Procedural Point Cloud Modeling.
Generates true 3D architectural, cosmic, nautical, and sacred geometry point clouds
directly from script preset names or Chinese script keywords.
"""
import math
import numpy as np

_PROC_CACHE = {}

AVAILABLE_PRESETS = (
    "temple_arch",
    "sacred_flame",
    "cosmic_astrolabe",
    "sailing_ship",
    "mountain_terrain",
    "lotus_mandala",
    "double_helix",
    "faravahar_3d",
)


def _hex_to_rgb01(accent_hex: str):
    h = (accent_hex or "#F59E0B").lstrip("#")
    if len(h) != 6:
        return np.array([0.96, 0.68, 0.18], dtype=np.float32)
    return np.array([int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0], dtype=np.float32)


def infer_preset_from_script(headline: str = "", subline: str = "", highlight: str = "") -> str:
    """Automatically choose the best 3D procedural point-cloud preset from Chinese script text."""
    text = f"{headline} {subline} {highlight}"
    rules = [
        (("渡海", "帆船", "阿拉伯海", "航海", "船队", "波斯湾", "海岸"), "sailing_ship"),
        (("泰西封", "拱门", "波斯波利斯", "圣火庙", "乌德瓦达", "神庙", "列柱", "殿"), "temple_arch"),
        (("法拉瓦哈", "翼盘", "双翼", "有翼", "善思"), "faravahar_3d"),
        (("星盘", "宇宙", "周期", "一万两千", "天穹", "地球", "星辰", "诺鲁孜"), "cosmic_astrolabe"),
        (("山脉", "高原", "恰克恰克", "荒漠", "丝绸之路", "河西", "葱岭"), "mountain_terrain"),
        (("莲花", "牛奶", "白糖", "曼陀罗", "帕西", "甘甜"), "lotus_mandala"),
        (("双螺旋", "创世", "光暗", "进化", "脉络"), "double_helix"),
    ]
    for kws, preset in rules:
        if any(k in text for k in kws):
            return preset
    return "sacred_flame"


def _gen_temple_arch(n: int, rng, accent: np.ndarray):
    """3D Sassanian Taq Kasra parabolic vault + flanking Persepolis columns + floor fire altar."""
    n_arch = int(n * 0.42)
    n_cols = int(n * 0.30)
    n_floor = int(n * 0.16)
    n_fire = n - n_arch - n_cols - n_floor

    # Parabolic vault tunnel
    u = rng.uniform(-1.0, 1.0, n_arch)
    z = rng.uniform(-0.70, 0.70, n_arch)
    x = u * 0.68
    y = 0.78 * (1.0 - u * u) - 0.42
    # Add architectural thickness
    x += rng.normal(0, 0.015, n_arch)
    y += rng.normal(0, 0.015, n_arch)
    rgb_arch = np.outer(np.ones(n_arch), accent) * rng.uniform(0.75, 1.15, (n_arch, 1))
    sz_arch = rng.uniform(1.4, 2.6, n_arch)

    # 6 fluted columns (3 left, 3 right)
    col_xs = [-1.15, -0.92, -0.78, 0.78, 0.92, 1.15]
    col_zs = [-0.45, 0.0, 0.45, -0.45, 0.0, 0.45]
    per_c = n_cols // len(col_xs)
    cx_list, cy_list, cz_list = [], [], []
    for cx0, cz0 in zip(col_xs, col_zs):
        th = rng.uniform(0, math.tau, per_c)
        cy = rng.uniform(-0.48, 0.55, per_c)
        r = 0.075 + 0.01 * np.cos(th * 8.0)  # fluted ridges
        cx_list.append(cx0 + np.cos(th) * r)
        cy_list.append(cy)
        cz_list.append(cz0 + np.sin(th) * r)
    x_c = np.concatenate(cx_list); y_c = np.concatenate(cy_list); z_c = np.concatenate(cz_list)
    rem = n_cols - len(x_c)
    if rem > 0:
        x_c = np.pad(x_c, (0, rem)); y_c = np.pad(y_c, (0, rem)); z_c = np.pad(z_c, (0, rem))
    rgb_c = np.outer(np.ones(n_cols), np.array([0.98, 0.90, 0.72])) * rng.uniform(0.65, 1.05, (n_cols, 1))
    sz_c = rng.uniform(1.2, 2.2, n_cols)

    # Stone temple plinth floor
    xf = rng.uniform(-1.35, 1.35, n_floor)
    zf = rng.uniform(-0.85, 0.85, n_floor)
    yf = np.full(n_floor, -0.48) + rng.normal(0, 0.008, n_floor)
    rgb_f = np.outer(np.ones(n_floor), np.array([0.45, 0.52, 0.68])) * rng.uniform(0.5, 1.0, (n_floor, 1))
    sz_f = rng.uniform(1.0, 1.6, n_floor)

    # Central sacred flame inside arch
    h_f = rng.uniform(0.0, 1.0, n_fire) ** 1.2
    ang_f = rng.uniform(0, math.tau, n_fire) + h_f * 5.0
    rf = (1.0 - h_f) * 0.18 * rng.uniform(0.2, 1.0, n_fire)
    x_fr = np.cos(ang_f) * rf
    z_fr = np.sin(ang_f) * rf
    y_fr = -0.35 + h_f * 0.58
    rgb_fr = np.stack([np.ones(n_fire), np.clip(0.95 - h_f * 0.55, 0.25, 1.0), np.clip(0.55 - h_f * 0.5, 0.05, 0.7)], axis=-1)
    sz_fr = rng.uniform(1.8, 3.4, n_fire)

    xyz = np.vstack([
        np.stack([x, y, z], axis=-1),
        np.stack([x_c, y_c, z_c], axis=-1),
        np.stack([xf, yf, zf], axis=-1),
        np.stack([x_fr, y_fr, z_fr], axis=-1),
    ]).astype(np.float32)
    rgb = np.clip(np.vstack([rgb_arch, rgb_c, rgb_f, rgb_fr]), 0.0, 1.0).astype(np.float32)
    size = np.concatenate([sz_arch, sz_c, sz_f, sz_fr]).astype(np.float32)
    return xyz, rgb, size


def _gen_sacred_flame(n: int, rng, accent: np.ndarray):
    """3D swirling volumetric sacred flame atop ornate fire chalice with rising embers."""
    n_bowl = int(n * 0.34)
    n_flame = int(n * 0.52)
    n_embers = n - n_bowl - n_flame

    # Ornate bronze chalice (lathe surface)
    v = rng.uniform(0.0, 1.0, n_bowl)
    th = rng.uniform(0, math.tau, n_bowl)
    # Profile radius: wide base -> narrow stem -> flared fire bowl
    r_prof = np.where(
        v < 0.25, 0.42 - v * 1.1,
        np.where(v < 0.55, 0.14 + 0.03 * np.sin((v - 0.25) * 20.0), 0.14 + (v - 0.55) * 0.92)
    )
    xb = np.cos(th) * r_prof
    zb = np.sin(th) * r_prof
    yb = -0.82 + v * 0.76
    rgb_b = np.outer(np.ones(n_bowl), np.array([0.88, 0.65, 0.24])) * rng.uniform(0.6, 1.1, (n_bowl, 1))
    sz_b = rng.uniform(1.3, 2.2, n_bowl)

    # Volumetric helical flame tongues
    u = rng.uniform(0.0, 1.0, n_flame) ** 1.15
    ang = rng.uniform(0, math.tau, n_flame) + u * 6.5
    rad = np.sin(u * math.pi) * 0.40 * (1.0 - 0.45 * u) * rng.uniform(0.15, 1.0, n_flame)
    xf = np.cos(ang) * rad + 0.06 * np.sin(u * 9.0)
    zf = np.sin(ang) * rad + 0.06 * np.cos(u * 7.0)
    yf = -0.06 + u * 0.96
    # Hot white-gold core -> amber mid -> deep crimson tips
    rgb_f = np.stack([
        np.ones(n_flame),
        np.clip(0.98 - u * 0.65, 0.22, 1.0),
        np.clip(0.70 - u * 0.85, 0.04, 0.80),
    ], axis=-1)
    sz_f = rng.uniform(1.8, 3.5, n_flame)

    # Rising spiral embers
    ue = rng.uniform(0.0, 1.0, n_embers)
    ae = rng.uniform(0, math.tau, n_embers)
    re = rng.uniform(0.25, 1.15, n_embers)
    xe = np.cos(ae) * re
    ze = np.sin(ae) * re
    ye = -0.5 + ue * 1.45
    rgb_e = np.outer(np.ones(n_embers), accent) * rng.uniform(0.8, 1.2, (n_embers, 1))
    sz_e = rng.uniform(1.2, 2.6, n_embers)

    xyz = np.vstack([
        np.stack([xb, yb, zb], axis=-1),
        np.stack([xf, yf, zf], axis=-1),
        np.stack([xe, ye, ze], axis=-1),
    ]).astype(np.float32)
    rgb = np.clip(np.vstack([rgb_b, rgb_f, rgb_e]), 0.0, 1.0).astype(np.float32)
    size = np.concatenate([sz_b, sz_f, sz_e]).astype(np.float32)
    return xyz, rgb, size


def _gen_cosmic_astrolabe(n: int, rng, accent: np.ndarray):
    """3D nested armillary sphere with tilted ecliptic rings & glowing solar core."""
    n_core = int(n * 0.22)
    n_rings = int(n * 0.62)
    n_stars = n - n_core - n_rings

    # Radiant sun sphere
    u = rng.uniform(-1, 1, n_core)
    th = rng.uniform(0, math.tau, n_core)
    r = 0.26 * (rng.uniform(0.3, 1.0, n_core) ** 0.4)
    s = np.sqrt(1 - u * u)
    xc, yc, zc = r * s * np.cos(th), r * u, r * s * np.sin(th)
    rgb_c = np.outer(np.ones(n_core), np.array([1.0, 0.88, 0.48]))
    sz_c = rng.uniform(1.8, 3.2, n_core)

    # 5 tilted armillary rings
    tilts = [
        (0.0, 0.0, 0.56, accent),
        (0.42, 0.2, 0.74, np.array([0.35, 0.78, 0.98])),
        (-0.55, 0.7, 0.90, accent),
        (1.15, -0.3, 1.02, np.array([0.96, 0.88, 0.68])),
        (math.pi / 2, 0.0, 0.96, np.array([0.42, 0.82, 0.96])),
    ]
    per_r = n_rings // len(tilts)
    xr, yr, zr, cr = [], [], [], []
    for rx, rz, rad, col in tilts:
        ang = rng.uniform(0, math.tau, per_r)
        tube = rng.normal(0, 0.016, per_r)
        px = (rad + tube) * np.cos(ang)
        py = rng.normal(0, 0.016, per_r)
        pz = (rad + tube) * np.sin(ang)
        # Rotate X then Z
        y1 = py * math.cos(rx) - pz * math.sin(rx)
        z1 = py * math.sin(rx) + pz * math.cos(rx)
        x2 = px * math.cos(rz) - y1 * math.sin(rz)
        y2 = px * math.sin(rz) + y1 * math.cos(rz)
        xr.append(x2); yr.append(y2); zr.append(z1)
        cr.append(np.outer(np.ones(per_r), col) * rng.uniform(0.75, 1.15, (per_r, 1)))
    xr = np.concatenate(xr); yr = np.concatenate(yr); zr = np.concatenate(zr)
    rgb_r = np.vstack(cr)
    rem = n_rings - len(xr)
    if rem > 0:
        xr = np.pad(xr, (0, rem)); yr = np.pad(yr, (0, rem)); zr = np.pad(zr, (0, rem))
        rgb_r = np.vstack([rgb_r, np.ones((rem, 3))])
    sz_r = rng.uniform(1.4, 2.5, n_rings)

    # Outer zodiac dust halo
    ang_s = rng.uniform(0, math.tau, n_stars)
    rad_s = rng.uniform(0.95, 1.38, n_stars)
    xs = np.cos(ang_s) * rad_s
    zs = np.sin(ang_s) * rad_s
    ys = rng.normal(0, 0.14, n_stars)
    rgb_s = np.outer(np.ones(n_stars), np.array([0.78, 0.88, 1.0]))
    sz_s = rng.uniform(1.0, 2.0, n_stars)

    xyz = np.vstack([
        np.stack([xc, yc, zc], axis=-1),
        np.stack([xr, yr, zr], axis=-1),
        np.stack([xs, ys, zs], axis=-1),
    ]).astype(np.float32)
    rgb = np.clip(np.vstack([rgb_c, rgb_r, rgb_s]), 0.0, 1.0).astype(np.float32)
    size = np.concatenate([sz_c, sz_r, sz_s]).astype(np.float32)
    return xyz, rgb, size


def _gen_sailing_ship(n: int, rng, accent: np.ndarray):
    """3D Arabian Sea Persian dhow hull + billowing triangular lateen sail + 3D ocean waves."""
    n_hull = int(n * 0.28)
    n_sail = int(n * 0.34)
    n_sea = n - n_hull - n_sail

    # Curved boat hull
    u = rng.uniform(-1.0, 1.0, n_hull)  # bow to stern
    v = rng.uniform(-1.0, 1.0, n_hull)  # port to starboard
    width = 0.26 * (1.0 - 0.78 * u * u)
    xh = u * 0.78
    zh = v * width
    yh = -0.32 + 0.16 * (v * v) + 0.12 * (u * u)
    rgb_h = np.outer(np.ones(n_hull), np.array([0.86, 0.62, 0.26])) * rng.uniform(0.7, 1.1, (n_hull, 1))
    sz_h = rng.uniform(1.4, 2.4, n_hull)

    # Billowing lateen triangular sail
    a = rng.uniform(0.0, 1.0, n_sail)
    b = rng.uniform(0.0, 1.0, n_sail)
    mask = (a + b) > 1.0
    a[mask] = 1.0 - a[mask]
    b[mask] = 1.0 - b[mask]
    # Sail vertices: mast top (-0.08, 0.80), yard front (0.58, -0.05), tack (-0.36, -0.10)
    xs = -0.08 + a * (0.58 + 0.08) + b * (-0.36 + 0.08)
    ys = 0.80 + a * (-0.05 - 0.80) + b * (-0.10 - 0.80)
    zs = 0.18 * np.sin(a * math.pi) * np.sin(b * math.pi) + rng.normal(0, 0.012, n_sail)
    rgb_s = np.outer(np.ones(n_sail), np.array([1.0, 0.94, 0.78])) * rng.uniform(0.8, 1.1, (n_sail, 1))
    sz_s = rng.uniform(1.5, 2.6, n_sail)

    # 3D ocean surface waves
    xw = rng.uniform(-1.45, 1.45, n_sea)
    zw = rng.uniform(-1.05, 1.05, n_sea)
    yw = -0.36 + 0.065 * np.sin(xw * 4.5 + zw * 2.2) + 0.035 * np.cos(zw * 5.0)
    rgb_w = np.outer(np.ones(n_sea), np.array([0.22, 0.66, 0.96])) * rng.uniform(0.55, 1.1, (n_sea, 1))
    sz_w = rng.uniform(1.1, 2.0, n_sea)

    xyz = np.vstack([
        np.stack([xh, yh, zh], axis=-1),
        np.stack([xs, ys, zs], axis=-1),
        np.stack([xw, yw, zw], axis=-1),
    ]).astype(np.float32)
    rgb = np.clip(np.vstack([rgb_h, rgb_s, rgb_w]), 0.0, 1.0).astype(np.float32)
    size = np.concatenate([sz_h, sz_s, sz_w]).astype(np.float32)
    return xyz, rgb, size


def _gen_mountain_terrain(n: int, rng, accent: np.ndarray):
    """3D procedural Iranian Plateau & Zagros mountain peaks with elevation coloring."""
    x = rng.uniform(-1.35, 1.35, n)
    z = rng.uniform(-1.05, 1.05, n)
    y = (
        0.55 * np.exp(-((x + 0.35) ** 2 + (z - 0.15) ** 2) * 2.2)
        + 0.48 * np.exp(-((x - 0.45) ** 2 + (z + 0.25) ** 2) * 2.8)
        + 0.30 * np.exp(-((x) ** 2 + (z + 0.45) ** 2) * 4.0)
        + 0.08 * np.sin(x * 5.0) * np.cos(z * 4.5)
        - 0.42
    )
    h_norm = np.clip((y + 0.45) / 0.85, 0.0, 1.0)
    rgb = np.stack([
        0.22 + 0.78 * h_norm,
        0.38 + 0.50 * h_norm,
        0.62 - 0.22 * h_norm + 0.35 * (h_norm ** 3),
    ], axis=-1)
    size = (1.2 + 1.8 * h_norm).astype(np.float32)
    xyz = np.stack([x, y, z], axis=-1).astype(np.float32)
    return xyz, np.clip(rgb, 0.0, 1.0).astype(np.float32), size


def _gen_lotus_mandala(n: int, rng, accent: np.ndarray):
    """3D sacred lotus petals blooming around a golden torus knot."""
    n_knot = int(n * 0.38)
    n_petals = n - n_knot

    # Torus knot (p=3, q=5)
    t = rng.uniform(0, math.tau, n_knot)
    r = 0.28 + 0.10 * np.cos(5 * t)
    xk = r * np.cos(3 * t) + rng.normal(0, 0.015, n_knot)
    zk = r * np.sin(3 * t) + rng.normal(0, 0.015, n_knot)
    yk = 0.18 + 0.14 * np.sin(5 * t) + rng.normal(0, 0.015, n_knot)
    rgb_k = np.outer(np.ones(n_knot), np.array([1.0, 0.88, 0.42]))
    sz_k = rng.uniform(1.6, 2.8, n_knot)

    # 12 layered 3D lotus petals
    k_idx = rng.integers(0, 12, n_petals)
    u = rng.uniform(0.0, 1.0, n_petals)
    v = rng.uniform(-1.0, 1.0, n_petals)
    base_ang = k_idx * (math.tau / 12.0) + (k_idx % 2) * 0.12
    petal_w = 0.24 * np.sin(u * math.pi)
    rad = 0.22 + u * 0.88
    ang = base_ang + v * petal_w * 0.55
    xp = np.cos(ang) * rad
    zp = np.sin(ang) * rad
    yp = -0.30 + 0.42 * (u ** 1.6) - 0.06 * (v * v) + (k_idx % 2) * 0.08
    rgb_p = np.outer(np.ones(n_petals), accent) * (0.65 + 0.45 * u[:, None])
    sz_p = rng.uniform(1.3, 2.4, n_petals)

    xyz = np.vstack([np.stack([xk, yk, zk], axis=-1), np.stack([xp, yp, zp], axis=-1)]).astype(np.float32)
    rgb = np.clip(np.vstack([rgb_k, rgb_p]), 0.0, 1.0).astype(np.float32)
    size = np.concatenate([sz_k, sz_p]).astype(np.float32)
    return xyz, rgb, size


def _gen_double_helix(n: int, rng, accent: np.ndarray):
    """3D twin glowing light-and-shadow cosmic spirals with rungs."""
    n_s = int(n * 0.80)
    n_r = n - n_s
    strand = rng.integers(0, 2, n_s)
    t = rng.uniform(-1.0, 1.0, n_s)
    ang = t * 5.2 + strand * math.pi
    rad = 0.46 + rng.normal(0, 0.03, n_s)
    xs = np.cos(ang) * rad
    zs = np.sin(ang) * rad
    ys = t * 0.88 + rng.normal(0, 0.015, n_s)
    rgb_s = np.where(strand[:, None] == 0, np.array([1.0, 0.82, 0.30]), np.array([0.32, 0.76, 0.98]))
    sz_s = rng.uniform(1.6, 2.8, n_s)

    # Connecting rungs
    rung_k = rng.integers(0, 18, n_r)
    tr = -0.92 + rung_k * (1.84 / 17.0)
    ar = tr * 5.2
    frac = rng.uniform(-1.0, 1.0, n_r)
    xr = np.cos(ar) * 0.46 * frac
    zr = np.sin(ar) * 0.46 * frac
    yr = tr * 0.88
    rgb_r = np.outer(np.ones(n_r), np.array([0.92, 0.95, 1.0]))
    sz_r = rng.uniform(1.1, 1.8, n_r)

    xyz = np.vstack([np.stack([xs, ys, zs], axis=-1), np.stack([xr, yr, zr], axis=-1)]).astype(np.float32)
    rgb = np.clip(np.vstack([rgb_s, rgb_r]), 0.0, 1.0).astype(np.float32)
    size = np.concatenate([sz_s, sz_r]).astype(np.float32)
    return xyz, rgb, size


def _gen_faravahar_3d(n: int, rng, accent: np.ndarray):
    """3D sculpted Zoroastrian Faravahar winged solar disc."""
    n_ring = int(n * 0.28)
    n_wings = int(n * 0.52)
    n_tail = n - n_ring - n_wings

    # Central solar torus ring
    th = rng.uniform(0, math.tau, n_ring)
    ph = rng.uniform(0, math.tau, n_ring)
    R, r = 0.24, 0.045
    xr = (R + r * np.cos(ph)) * np.cos(th)
    yr = (R + r * np.cos(ph)) * np.sin(th)
    zr = r * np.sin(ph)
    rgb_r = np.outer(np.ones(n_ring), np.array([1.0, 0.90, 0.45]))
    sz_r = rng.uniform(1.7, 3.0, n_ring)

    # Sweeping 3-tier feathered wings (left & right)
    side = rng.choice([-1.0, 1.0], n_wings)
    tier = rng.integers(0, 3, n_wings)
    u = rng.uniform(0.0, 1.0, n_wings)
    span = 0.24 + u * (1.05 - tier * 0.14)
    xw = side * span
    yw = 0.16 - tier * 0.14 - 0.12 * (u ** 1.8) + rng.normal(0, 0.015, n_wings)
    zw = 0.16 * np.sin(u * math.pi) + (tier - 1) * 0.04 + rng.normal(0, 0.015, n_wings)
    rgb_w = np.outer(np.ones(n_wings), accent) * rng.uniform(0.8, 1.15, (n_wings, 1))
    sz_w = rng.uniform(1.4, 2.5, n_wings)

    # Tail feathers fanning downward
    ut = rng.uniform(0.0, 1.0, n_tail)
    vt = rng.uniform(-1.0, 1.0, n_tail)
    xt = vt * (0.12 + ut * 0.28)
    yt = -0.22 - ut * 0.48
    zt = 0.06 * np.cos(vt * math.pi * 0.5) + rng.normal(0, 0.015, n_tail)
    rgb_t = np.outer(np.ones(n_tail), np.array([0.98, 0.78, 0.30]))
    sz_t = rng.uniform(1.3, 2.2, n_tail)

    xyz = np.vstack([
        np.stack([xr, yr, zr], axis=-1),
        np.stack([xw, yw, zw], axis=-1),
        np.stack([xt, yt, zt], axis=-1),
    ]).astype(np.float32)
    rgb = np.clip(np.vstack([rgb_r, rgb_w, rgb_t]), 0.0, 1.0).astype(np.float32)
    size = np.concatenate([sz_r, sz_w, sz_t]).astype(np.float32)
    return xyz, rgb, size


_GEN_MAP = {
    "temple_arch": _gen_temple_arch,
    "sacred_flame": _gen_sacred_flame,
    "cosmic_astrolabe": _gen_cosmic_astrolabe,
    "sailing_ship": _gen_sailing_ship,
    "mountain_terrain": _gen_mountain_terrain,
    "lotus_mandala": _gen_lotus_mandala,
    "double_helix": _gen_double_helix,
    "faravahar_3d": _gen_faravahar_3d,
}


def generate_procedural_cloud(preset: str = "sacred_flame", num_points: int = 16000, accent_hex: str = "#F59E0B", seed: int = 42):
    """Generate a cached 3D procedural point cloud by preset name."""
    preset = preset if preset in _GEN_MAP else "sacred_flame"
    key = (preset, int(num_points), accent_hex, int(seed))
    if key in _PROC_CACHE:
        return _PROC_CACHE[key]
    rng = np.random.default_rng(seed)
    accent = _hex_to_rgb01(accent_hex)
    xyz, rgb, size = _GEN_MAP[preset](int(num_points), rng, accent)
    cloud = {"xyz": xyz, "rgb": rgb, "size": size}
    _PROC_CACHE[key] = cloud
    return cloud
