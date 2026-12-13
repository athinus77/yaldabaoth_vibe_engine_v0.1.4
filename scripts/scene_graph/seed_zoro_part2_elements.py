#!/usr/bin/env python3
"""
Build & persist the 9 reusable atomic 3D elements introduced in
《拜火教（下集）v6.0》 into `assets/elements/` using smooth, high-density
sculpted point-cloud surface sampling (ideal for 4.0/2.0/0.4 feathered glowing
point-cloud rendering, while remaining compatible with voxel mode too).

All elements obey v6.0 rules:
  - Y-up, bottom_center pivot (min_y == 0.0, centered in X/Z)
  - Single-responsibility static architecture/terrain/prop geometry (default_motion='static')
"""
import math
import sys
from pathlib import Path
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

from scene_graph.asset_store import ElementAssetStore, _hex_rgb, _sample_box_shell, _sample_cylinder_shell


def _smooth_box(rng, n: int, x0, x1, y0, y1, z0, z1, col_hex: str, bright_top: float = 0.22):
    """Sample smooth continuous points across all 6 faces of an arbitrary axis-aligned box."""
    dx, dy, dz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    pts, _ = _sample_box_shell(rng, n, dx * 0.5, dy * 0.5, dz * 0.5, cy, _hex_rgb(col_hex))
    pts[:, 0] += cx
    pts[:, 2] += cz
    # Subtle micro-jitter for organic glowing point-cloud feel
    pts += rng.normal(0.0, 0.004, pts.shape).astype(np.float32)
    y_norm = np.clip((pts[:, 1] - y0) / dy, 0.0, 1.0)
    shade = (0.82 + bright_top * y_norm) * rng.uniform(0.92, 1.08, len(pts)).astype(np.float32)
    cols = np.clip(_hex_rgb(col_hex)[None, :] * shade[:, None], 0.0, 1.0).astype(np.float32)
    return pts.astype(np.float32), cols


def _finalize_pc(parts_xyz, parts_rgb, target_h: float = 1.0, max_pts: int = 2800):
    xyz = np.concatenate(parts_xyz, axis=0).astype(np.float32)
    rgb = np.concatenate(parts_rgb, axis=0).astype(np.float32)
    bmin = xyz.min(axis=0)
    bmax = xyz.max(axis=0)
    cx = 0.5 * (bmin[0] + bmax[0])
    cz = 0.5 * (bmin[2] + bmax[2])
    h = max(1e-4, float(bmax[1] - bmin[1]))
    s = target_h / h
    xyz[:, 0] = (xyz[:, 0] - cx) * s
    xyz[:, 1] = (xyz[:, 1] - bmin[1]) * s
    xyz[:, 2] = (xyz[:, 2] - cz) * s
    if len(xyz) > max_pts:
        idx = np.linspace(0, len(xyz) - 1, max_pts).astype(np.int32)
        xyz = xyz[idx]
        rgb = rgb[idx]
    return xyz, rgb


def build_all_9_part2_elements(store: ElementAssetStore | None = None, seed: int = 2028):
    store = store or ElementAssetStore()
    rng = np.random.default_rng(seed)
    built = []

    # 1. behistun_cliff_voxel (terrain, static, h=1.18) — sculpted Behistun mountain cliff + gilded tri-lingual cuneiform relief
    p, c = [], []
    for (n, x0, x1, y0, y1, z0, z1, col) in [
        (750, -0.74, 0.74, 0.00, 0.24, -0.36, 0.36, "#475569"),
        (750, -0.62, 0.64, 0.24, 0.58, -0.32, 0.24, "#64748B"),
        (650, -0.52, 0.54, 0.58, 0.94, -0.28, 0.16, "#78716C"),
        (400, -0.38, 0.36, 0.94, 1.18, -0.24, 0.08, "#94A3B8"),
        (300, -0.36, 0.36, 0.40, 0.78,  0.16, 0.22, "#B45309"),
        (450, -0.30, 0.30, 0.46, 0.72,  0.22, 0.25, "#FBBF24"),
    ]:
        px, cx = _smooth_box(rng, n, x0, x1, y0, y1, z0, z1, col)
        p.append(px); c.append(cx)
    # Three bright glowing cuneiform inscription lines
    for yb in (0.51, 0.59, 0.67):
        px, cx = _smooth_box(rng, 110, -0.26, 0.26, yb, yb + 0.025, 0.25, 0.27, "#FEF08A")
        p.append(px); c.append(cx)
    xyz, rgb = _finalize_pc(p, c, target_h=1.18, max_pts=2800)
    store.save_element(
        "behistun_cliff_voxel", xyz, rgb,
        category="terrain", default_motion="static", pivot="bottom_center",
        description="贝希斯敦三语铭文绝壁点云崖体（含鎏金楔形文浮雕面）",
        tags=["behistun", "cliff", "terrain", "point_cloud", "static"],
    )
    built.append("behistun_cliff_voxel")

    # 2. ctesiphon_giant_arch_voxel (architecture, static, h=1.12) — Taq Kasra parabolic arch + blind-arcade palace facade
    p, c = [], []
    px, cx = _smooth_box(rng, 420, -0.80, 0.80, 0.00, 0.10, -0.34, 0.34, "#78716C")
    p.append(px); c.append(cx)
    # Smooth parametric parabolic arch vault
    n_arch = 1400
    u = rng.uniform(-1.0, 1.0, n_arch).astype(np.float32)
    z = rng.uniform(-0.30, 0.30, n_arch).astype(np.float32)
    thick = rng.uniform(0.0, 1.0, n_arch).astype(np.float32)
    x = u * 0.40
    y_in = 0.88 - 0.78 * (u ** 2)
    y_out = 1.06 - 0.62 * (u ** 2)
    y = y_in + thick * (y_out - y_in)
    apts = np.stack([x, y, z], axis=-1)
    acol = np.clip(_hex_rgb("#D97706")[None, :] * (0.76 + 0.32 * (y / 1.06))[:, None], 0, 1).astype(np.float32)
    # Gilded front arch rim
    rim_m = np.abs(z - 0.30) < 0.04
    acol[rim_m] = _hex_rgb("#FDE047")
    p.append(apts); c.append(acol)
    # Side piers & flanking palace arcade wings
    for side in (-1.0, 1.0):
        xa, xb = (0.32, 0.42) if side > 0 else (-0.42, -0.32)
        px, cx = _smooth_box(rng, 220, xa, xb, 0.10, 0.66, -0.30, 0.30, "#B45309")
        p.append(px); c.append(cx)
        wa, wb = (0.42, 0.78) if side > 0 else (-0.78, -0.42)
        px, cx = _smooth_box(rng, 360, wa, wb, 0.10, 0.84, 0.12, 0.28, "#C2410C")
        p.append(px); c.append(cx)
        px, cx = _smooth_box(rng, 90, wa, wb, 0.46, 0.50, 0.28, 0.30, "#FBBF24")
        p.append(px); c.append(cx)
        px, cx = _smooth_box(rng, 90, wa, wb, 0.80, 0.84, 0.28, 0.30, "#FDE047")
        p.append(px); c.append(cx)
    xyz, rgb = _finalize_pc(p, c, target_h=1.12, max_pts=2800)
    store.save_element(
        "ctesiphon_giant_arch_voxel", xyz, rgb,
        category="architecture", default_motion="static", pivot="bottom_center",
        description="萨珊泰西封王宫单跨抛物线巨拱（Taq Kasra）点云建筑",
        tags=["ctesiphon", "arch", "sasanian", "architecture", "point_cloud", "static"],
    )
    built.append("ctesiphon_giant_arch_voxel")

    # 3. avesta_codex_voxel (prop, static, h=0.84) — open gilded Avesta codex on bronze lectern
    p, c = [], []
    px, cx = _smooth_box(rng, 320, -0.34, 0.34, 0.00, 0.08, -0.24, 0.24, "#78350F")
    p.append(px); c.append(cx)
    px, cx = _smooth_box(rng, 260, -0.14, 0.14, 0.08, 0.36, -0.12, 0.12, "#92400E")
    p.append(px); c.append(cx)
    for side in (-1.0, 1.0):
        n_pg = 750
        u = rng.uniform(0.02, 0.48, n_pg).astype(np.float32)
        v = rng.uniform(-0.30, 0.30, n_pg).astype(np.float32)
        bx = side * u
        by = 0.38 + u * 0.28 + 0.04 * np.sin(u * math.pi * 2.0)
        # Crimson leather cover underneath
        p.append(np.stack([bx, by - 0.04, v], axis=-1).astype(np.float32))
        c.append(np.tile(_hex_rgb("#991B1B"), (n_pg, 1)).astype(np.float32))
        # Cream parchment page with gold illuminated script lines
        p_col = np.tile(_hex_rgb("#FEF3C7"), (n_pg, 1)).astype(np.float32)
        is_line = (np.abs((v * 14.0) % 2.0 - 1.0) < 0.30) & (u > 0.08) & (u < 0.42)
        p_col[is_line] = _hex_rgb("#F59E0B")
        p.append(np.stack([bx, by + 0.02, v], axis=-1).astype(np.float32))
        c.append(p_col)
    px, cx = _smooth_box(rng, 160, -0.035, 0.035, 0.34, 0.44, -0.30, 0.30, "#FDE047")
    p.append(px); c.append(cx)
    xyz, rgb = _finalize_pc(p, c, target_h=0.84, max_pts=2600)
    store.save_element(
        "avesta_codex_voxel", xyz, rgb,
        category="prop", default_motion="static", pivot="bottom_center",
        description="摊开于铜木经架上的鎏金《阿维斯塔》典籍点云道具",
        tags=["avesta", "codex", "book", "prop", "point_cloud", "static"],
    )
    built.append("avesta_codex_voxel")

    # 4. xian_character_stele_voxel (architecture, static, h=1.22) — Tang stone stele with glowing gold "祆" relief
    p, c = [], []
    px, cx = _smooth_box(rng, 320, -0.46, 0.46, 0.00, 0.14, -0.26, 0.26, "#475569")
    p.append(px); c.append(cx)
    px, cx = _smooth_box(rng, 220, -0.38, 0.38, 0.14, 0.22, -0.20, 0.20, "#64748B")
    p.append(px); c.append(cx)
    px, cx = _smooth_box(rng, 950, -0.34, 0.34, 0.22, 1.04, -0.10, 0.10, "#334155")
    p.append(px); c.append(cx)
    px, cx = _smooth_box(rng, 260, -0.38, 0.38, 1.04, 1.14, -0.13, 0.13, "#64748B")
    p.append(px); c.append(cx)
    px, cx = _smooth_box(rng, 180, -0.26, 0.26, 1.14, 1.22, -0.10, 0.10, "#94A3B8")
    p.append(px); c.append(cx)
    # Dense glowing calligraphic strokes for "祆" (示 + 天) on front & back
    strokes = [
        # Left 示 radical
        ((-0.14, 0.89), (-0.11, 0.84)),  # top dot
        ((-0.24, 0.78), (-0.07, 0.78)),  # horiz
        ((-0.07, 0.78), (-0.24, 0.56)),  # diagonal
        ((-0.15, 0.68), (-0.15, 0.36)),  # vertical stem
        ((-0.14, 0.66), (-0.06, 0.58)),  # right dot
        # Right 天 component
        ((0.02, 0.85), (0.24, 0.85)),    # top horiz
        ((-0.01, 0.67), (0.26, 0.67)),   # mid horiz
        ((0.13, 0.85), (0.13, 0.62)),    # upper stem
        ((0.13, 0.62), (0.00, 0.36)),    # left leg
        ((0.13, 0.62), (0.26, 0.36)),    # right leg
    ]
    g_pts = []
    for (x0, y0), (x1, y1) in strokes:
        ts = np.linspace(0.0, 1.0, 42, dtype=np.float32)
        for t in ts:
            gx = x0 + (x1 - x0) * t + rng.normal(0, 0.006)
            gy = y0 + (y1 - y0) * t + rng.normal(0, 0.006)
            g_pts.append([gx, gy, 0.118])
            g_pts.append([gx, gy, -0.118])
    g_arr = np.array(g_pts, dtype=np.float32)
    g_col = np.tile(_hex_rgb("#FDE047"), (len(g_arr), 1)).astype(np.float32)
    p.append(g_arr); c.append(g_col)
    xyz, rgb = _finalize_pc(p, c, target_h=1.22, max_pts=2800)
    store.save_element(
        "xian_character_stele_voxel", xyz, rgb,
        category="architecture", default_motion="static", pivot="bottom_center",
        description="盛唐石碑正面鎏金浮雕汉字“祆”（示+天）点云纪念碑",
        tags=["xian", "stele", "tang", "architecture", "point_cloud", "static"],
    )
    built.append("xian_character_stele_voxel")

    # 5. tang_sabao_seal_voxel (prop, static, h=0.88) — Tang official Sabao bronze/gold seal
    p, c = [], []
    px, cx = _smooth_box(rng, 320, -0.34, 0.34, 0.00, 0.07, -0.34, 0.34, "#DC2626")
    p.append(px); c.append(cx)
    px, cx = _smooth_box(rng, 780, -0.34, 0.34, 0.07, 0.33, -0.34, 0.34, "#D97706")
    p.append(px); c.append(cx)
    px, cx = _smooth_box(rng, 420, -0.28, 0.28, 0.33, 0.41, -0.28, 0.28, "#FBBF24")
    p.append(px); c.append(cx)
    px, cx = _smooth_box(rng, 340, -0.18, 0.18, 0.41, 0.58, -0.10, 0.10, "#F59E0B")
    p.append(px); c.append(cx)
    px, cx = _smooth_box(rng, 340, -0.12, 0.12, 0.58, 0.78, -0.12, 0.12, "#FDE047")
    p.append(px); c.append(cx)
    px, cx = _smooth_box(rng, 180, -0.08, 0.08, 0.78, 0.88, -0.08, 0.08, "#FEF08A")
    p.append(px); c.append(cx)
    xyz, rgb = _finalize_pc(p, c, target_h=0.88, max_pts=2400)
    store.save_element(
        "tang_sabao_seal_voxel", xyz, rgb,
        category="prop", default_motion="static", pivot="bottom_center",
        description="北朝至盛唐“萨保”正五品鎏金青铜官印点云道具",
        tags=["sabao", "seal", "tang", "prop", "point_cloud", "static"],
    )
    built.append("tang_sabao_seal_voxel")

    # 6. sogdian_sarcophagus_voxel (prop, static, h=0.95) — house-shaped Sogdian stone funerary hall
    p, c = [], []
    px, cx = _smooth_box(rng, 360, -0.56, 0.56, 0.00, 0.14, -0.34, 0.34, "#78716C")
    p.append(px); c.append(cx)
    px, cx = _smooth_box(rng, 260, -0.48, 0.48, 0.14, 0.22, -0.28, 0.28, "#A8A29E")
    p.append(px); c.append(cx)
    px, cx = _smooth_box(rng, 720, -0.44, 0.44, 0.22, 0.64, -0.24, 0.24, "#CBD5E1")
    p.append(px); c.append(cx)
    for zf in (0.245, -0.255):
        px, cx = _smooth_box(rng, 220, -0.34, 0.34, 0.32, 0.54, zf, zf + 0.015, "#F59E0B")
        p.append(px); c.append(cx)
    # Smooth pitched Chinese hip-and-gable roof
    n_roof = 800
    ru = rng.uniform(0.0, 1.0, n_roof).astype(np.float32)  # 0=eaves, 1=ridge
    side_x = rng.uniform(-1.0, 1.0, n_roof).astype(np.float32)
    sgn_z = rng.choice([-1.0, 1.0], n_roof).astype(np.float32)
    rx = side_x * (0.58 - 0.32 * ru)
    ry = 0.64 + ru * 0.31
    rz = sgn_z * (0.35 - 0.31 * ru)
    rpts = np.stack([rx, ry, rz], axis=-1).astype(np.float32)
    rcol = np.where((ru > 0.88)[:, None], _hex_rgb("#FDE047"), _hex_rgb("#94A3B8") * (0.85 + 0.25 * ru[:, None])).astype(np.float32)
    p.append(rpts); c.append(np.clip(rcol, 0, 1))
    xyz, rgb = _finalize_pc(p, c, target_h=0.95, max_pts=2600)
    store.save_element(
        "sogdian_sarcophagus_voxel", xyz, rgb,
        category="prop", default_motion="static", pivot="bottom_center",
        description="北周至隋唐粟特殿堂式石椁/围屏石榻（史君/安伽/虞弘墓）点云文物",
        tags=["sogdian", "sarcophagus", "archaeology", "prop", "point_cloud", "static"],
    )
    built.append("sogdian_sarcophagus_voxel")

    # 7. persian_dhow_ship_voxel (prop, static, h=1.18) — graceful curved Persian Dhow sailboat with billowing lateen sail
    p, c = [], []
    n_hull = 1100
    u = rng.uniform(-1.0, 1.0, n_hull).astype(np.float32)  # stern (-1) to bow (+1)
    v = rng.uniform(0.0, 1.0, n_hull).astype(np.float32)   # keel (0) to gunwale (1)
    sgn = rng.choice([-1.0, 1.0], n_hull).astype(np.float32)
    hx = u * 0.68
    beam = 0.23 * np.clip(1.0 - u ** 2, 0.0, 1.0) * (0.30 + 0.70 * np.sqrt(v))
    y_top = np.where(u < -0.35, 0.32, 0.22 + 0.10 * np.maximum(0.0, u))
    hy = v * y_top
    hz = sgn * beam
    hpts = np.stack([hx, hy, hz], axis=-1).astype(np.float32)
    hcol = np.where((v > 0.85)[:, None], _hex_rgb("#D97706"), _hex_rgb("#92400E") * (0.75 + 0.35 * v[:, None])).astype(np.float32)
    p.append(hpts); c.append(np.clip(hcol, 0, 1))
    # Tall mast
    px, cx = _sample_cylinder_shell(rng, 260, 0.034, 0.026, 0.22, 1.12, _hex_rgb("#78350F"), _hex_rgb("#92400E"))
    p.append(px); c.append(cx)
    # Billowing triangular lateen sail
    n_sail = 1100
    a = rng.uniform(0.0, 1.0, n_sail).astype(np.float32)
    b = rng.uniform(0.0, 1.0, n_sail).astype(np.float32)
    flip = (a + b) > 1.0
    a[flip] = 1.0 - a[flip]
    b[flip] = 1.0 - b[flip]
    sx = -0.36 + a * 0.90
    sy = 0.34 + b * 0.82
    sz = 0.05 + 0.12 * np.sin(a * math.pi) * np.sin(b * math.pi)
    spts = np.stack([sx, sy, sz], axis=-1).astype(np.float32)
    scol = np.where((sy < 0.42)[:, None], _hex_rgb("#F59E0B"), _hex_rgb("#FEF3C7") * (0.85 + 0.2 * b[:, None])).astype(np.float32)
    p.append(spts); c.append(np.clip(scol, 0, 1))
    xyz, rgb = _finalize_pc(p, c, target_h=1.18, max_pts=2600)
    store.save_element(
        "persian_dhow_ship_voxel", xyz, rgb,
        category="prop", default_motion="static", pivot="bottom_center",
        description="阿拉伯海波斯传统三角帆木船（Dhow）点云海船",
        tags=["dhow", "ship", "maritime", "prop", "point_cloud", "static"],
    )
    built.append("persian_dhow_ship_voxel")

    # 8. milk_bowl_voxel (prop, static, h=0.68) — ornate brass Gujarati bowl brimming with luminous white milk & golden spoon
    p, c = [], []
    px, cx = _sample_cylinder_shell(rng, 260, 0.24, 0.16, 0.00, 0.10, _hex_rgb("#92400E"), _hex_rgb("#D97706"))
    p.append(px); c.append(cx)
    # Curved hemispherical brass bowl
    n_bowl = 1200
    t = rng.uniform(0.0, 1.0, n_bowl).astype(np.float32)
    ang = rng.uniform(0.0, math.tau, n_bowl).astype(np.float32)
    r_b = 0.17 + 0.30 * np.sqrt(t)
    by = 0.10 + t * 0.44
    bpts = np.stack([r_b * np.cos(ang), by, r_b * np.sin(ang)], axis=-1).astype(np.float32)
    bcol = np.where((t > 0.88)[:, None], _hex_rgb("#FDE047"), _hex_rgb("#D97706") * (0.78 + 0.28 * t[:, None])).astype(np.float32)
    p.append(bpts); c.append(np.clip(bcol, 0, 1))
    # Pure glowing ivory-white brimming milk surface
    n_milk = 750
    rm = 0.44 * np.sqrt(rng.uniform(0.0, 1.0, n_milk).astype(np.float32))
    am = rng.uniform(0.0, math.tau, n_milk).astype(np.float32)
    my = 0.50 + 0.015 * np.cos(rm * 8.0)
    p.append(np.stack([rm * np.cos(am), my, rm * np.sin(am)], axis=-1).astype(np.float32))
    c.append(np.tile(_hex_rgb("#F8FAFC"), (n_milk, 1)).astype(np.float32))
    # Delicate golden sugar spoon resting at rim
    n_sp = 220
    ks = rng.uniform(0.0, 1.0, n_sp).astype(np.float32)
    sp_pts = np.stack([0.08 + ks * 0.44, 0.50 + ks * 0.18, rng.normal(0.0, 0.018, n_sp)], axis=-1).astype(np.float32)
    p.append(sp_pts); c.append(np.tile(_hex_rgb("#FBBF24"), (n_sp, 1)).astype(np.float32))
    xyz, rgb = _finalize_pc(p, c, target_h=0.68, max_pts=2500)
    store.save_element(
        "milk_bowl_voxel", xyz, rgb,
        category="prop", default_motion="static", pivot="bottom_center",
        description="古吉拉特满碗鲜乳与鎏金糖匙（“满碗牛奶与一匙白糖”典故）点云器皿",
        tags=["milk", "bowl", "parsi", "prop", "point_cloud", "static"],
    )
    built.append("milk_bowl_voxel")

    # 9. rock_mic_stand_voxel (prop, static, h=1.22) — Freddie Mercury's iconic golden chrome stage mic & tilted stand
    p, c = [], []
    px, cx = _sample_cylinder_shell(rng, 320, 0.24, 0.21, 0.00, 0.07, _hex_rgb("#475569"), _hex_rgb("#94A3B8"))
    p.append(px); c.append(cx)
    px, cx = _sample_cylinder_shell(rng, 450, 0.030, 0.026, 0.07, 0.72, _hex_rgb("#CBD5E1"), _hex_rgb("#F8FAFC"))
    p.append(px); c.append(cx)
    # Tilted golden boom arm
    n_arm = 420
    ka = rng.uniform(0.0, 1.0, n_arm).astype(np.float32)
    aa = rng.uniform(0.0, math.tau, n_arm).astype(np.float32)
    p.append(np.stack([ka * 0.24 + 0.022 * np.cos(aa), 0.72 + ka * 0.34, 0.022 * np.sin(aa)], axis=-1).astype(np.float32))
    c.append(np.tile(_hex_rgb("#FBBF24"), (n_arm, 1)).astype(np.float32))
    # Classic glowing chrome/gold sphere-mesh mic head
    n_hd = 520
    u = rng.uniform(-1.0, 1.0, n_hd).astype(np.float32)
    th = rng.uniform(0.0, math.tau, n_hd).astype(np.float32)
    rr = 0.085 * np.sqrt(np.maximum(0.0, 1.0 - u ** 2))
    p.append(np.stack([0.25 + rr * np.cos(th), 1.12 + 0.095 * u, rr * np.sin(th)], axis=-1).astype(np.float32))
    c.append(np.tile(_hex_rgb("#FEF08A"), (n_hd, 1)).astype(np.float32))
    xyz, rgb = _finalize_pc(p, c, target_h=1.22, max_pts=2200)
    store.save_element(
        "rock_mic_stand_voxel", xyz, rgb,
        category="prop", default_motion="static", pivot="bottom_center",
        description="弗雷迪·默丘里标志性鎏金摇滚立式麦克风架点云道具",
        tags=["mic", "rock", "freddie", "prop", "point_cloud", "static"],
    )
    built.append("rock_mic_stand_voxel")

    print(f"[ok] Upgraded & saved {len(built)} high-density point-cloud elements into {store.store_dir}:")
    for name in built:
        m = store.get_meta(name)
        print(f"     - {name:28s} | cat={m['category']:12s} | motion={m['default_motion']:8s} | pts={m.get('point_count', '?')}")


if __name__ == "__main__":
    build_all_9_part2_elements()
