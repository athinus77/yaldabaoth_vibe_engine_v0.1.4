#!/usr/bin/env python3
"""
Reusable 3D Voxel Diorama Model Library (Grid-Snapped 3D Voxel Sculptures).
Each generator returns {"xyz": (N,3) float32, "rgb": (N,3) float32, "size": (N,) float32}
snapped to a clean 3D voxel lattice (~1,800–3,200 crisp shaded voxel cubes per model).
"""
import math
import numpy as np

_VOXEL_CACHE = {}
GRID_STEP = 0.048  # Crisp 3D voxel lattice spacing

GOLD = np.array([0.98, 0.76, 0.24], dtype=np.float32)
AMBER = np.array([0.98, 0.56, 0.14], dtype=np.float32)
CRIMSON = np.array([0.92, 0.24, 0.22], dtype=np.float32)
OBSIDIAN = np.array([0.28, 0.18, 0.34], dtype=np.float32)
CYAN = np.array([0.28, 0.78, 0.98], dtype=np.float32)
EMERALD = np.array([0.16, 0.80, 0.52], dtype=np.float32)
IVORY = np.array([0.96, 0.94, 0.88], dtype=np.float32)
SILVER = np.array([0.74, 0.82, 0.92], dtype=np.float32)
EARTH = np.array([0.76, 0.52, 0.28], dtype=np.float32)
VIOLET = np.array([0.58, 0.52, 0.96], dtype=np.float32)


def _hex_rgb(h: str):
    h = (h or "#F59E0B").lstrip("#")
    if len(h) != 6:
        return GOLD.copy()
    return np.array([int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0], dtype=np.float32)


def _voxelize(xyz: np.ndarray, rgb: np.ndarray, step: float = GRID_STEP, max_voxels: int = 3000, seed: int = 42):
    """Snap continuous 3D coordinates onto an exact integer voxel lattice and deduplicate."""
    if len(xyz) == 0:
        return {"xyz": np.zeros((1, 3), np.float32), "rgb": np.ones((1, 3), np.float32), "size": np.ones((1,), np.float32)}
    q = np.round(xyz / step).astype(np.int32)
    _, uniq_idx = np.unique(q, axis=0, return_index=True)
    q = q[uniq_idx]
    c = rgb[uniq_idx]
    if len(q) > max_voxels:
        rng = np.random.default_rng(seed)
        sel = rng.choice(len(q), size=max_voxels, replace=False)
        q = q[sel]
        c = c[sel]
    v_xyz = (q.astype(np.float32) * step)
    # Subtle per-voxel shade variation so adjacent cubes read distinctly
    rng = np.random.default_rng(seed + 13)
    jitter = rng.uniform(0.90, 1.08, size=(len(v_xyz), 1)).astype(np.float32)
    v_rgb = np.clip(c * jitter, 0.0, 1.0).astype(np.float32)
    v_sz = np.full((len(v_xyz),), 1.0, dtype=np.float32)
    return {"xyz": v_xyz, "rgb": v_rgb, "size": v_sz}


def _box(x0, x1, y0, y1, z0, z1, col, step=GRID_STEP, hollow=False):
    xs = np.arange(x0, x1 + step * 0.5, step)
    ys = np.arange(y0, y1 + step * 0.5, step)
    zs = np.arange(z0, z1 + step * 0.5, step)
    gx, gy, gz = np.meshgrid(xs, ys, zs, indexing="ij")
    if hollow and len(xs) > 2 and len(ys) > 2 and len(zs) > 2:
        mask = (
            (gx <= x0 + step * 0.6) | (gx >= x1 - step * 0.6)
            | (gy <= y0 + step * 0.6) | (gy >= y1 - step * 0.6)
            | (gz <= z0 + step * 0.6) | (gz >= z1 - step * 0.6)
        )
        gx, gy, gz = gx[mask], gy[mask], gz[mask]
    pts = np.stack([gx.ravel(), gy.ravel(), gz.ravel()], axis=-1).astype(np.float32)
    cols = np.broadcast_to(col, pts.shape).copy()
    return pts, cols


def _ring(cx, cy, cz, radius, thickness, col, n=900, tilt_x=0.0, tilt_z=0.0, rng=None):
    rng = rng or np.random.default_rng(7)
    th = rng.uniform(0, math.tau, n)
    r = radius + rng.uniform(-thickness, thickness, n)
    x = r * np.cos(th)
    y = rng.uniform(-thickness * 0.6, thickness * 0.6, n)
    z = r * np.sin(th)
    if tilt_x:
        y1 = y * math.cos(tilt_x) - z * math.sin(tilt_x)
        z1 = y * math.sin(tilt_x) + z * math.cos(tilt_x)
        y, z = y1, z1
    if tilt_z:
        x1 = x * math.cos(tilt_z) - y * math.sin(tilt_z)
        y1 = x * math.sin(tilt_z) + y * math.cos(tilt_z)
        x, y = x1, y1
    pts = np.stack([x + cx, y + cy, z + cz], axis=-1).astype(np.float32)
    cols = np.broadcast_to(col, pts.shape).copy()
    return pts, cols


def _sphere(cx, cy, cz, radius, col, n=900, shell=True, rng=None):
    rng = rng or np.random.default_rng(11)
    u = rng.uniform(-1, 1, n)
    th = rng.uniform(0, math.tau, n)
    r = radius * (rng.uniform(0.88, 1.0, n) if shell else (rng.uniform(0.0, 1.0, n) ** (1.0 / 3.0)))
    s = np.sqrt(np.maximum(0.0, 1.0 - u * u))
    pts = np.stack([cx + r * s * np.cos(th), cy + r * u, cz + r * s * np.sin(th)], axis=-1).astype(np.float32)
    cols = np.broadcast_to(col, pts.shape).copy()
    return pts, cols


def _flame_voxels(cx, cy, cz, h=0.72, r_base=0.28, n=1200, rng=None):
    rng = rng or np.random.default_rng(19)
    u = rng.uniform(0, 1, n) ** 1.1
    ang = rng.uniform(0, math.tau, n) + u * 5.0
    r = np.sin(u * math.pi) * r_base * (1.0 - 0.35 * u) * rng.uniform(0.25, 1.0, n)
    x = cx + np.cos(ang) * r
    z = cz + np.sin(ang) * r
    y = cy + u * h
    rgb = np.stack([np.ones(n), np.clip(0.96 - u * 0.62, 0.25, 1.0), np.clip(0.68 - u * 0.80, 0.04, 0.78)], axis=-1)
    return np.stack([x, y, z], axis=-1).astype(np.float32), rgb.astype(np.float32)


def _altar_voxels(cx, cy, cz, scale=1.0, rng=None):
    rng = rng or np.random.default_rng(23)
    parts_p, parts_c = [], []
    # Stepped pedestal
    p1, c1 = _box(cx - 0.34 * scale, cx + 0.34 * scale, cy - 0.52 * scale, cy - 0.42 * scale, cz - 0.34 * scale, cz + 0.34 * scale, GOLD * 0.85, hollow=True)
    p2, c2 = _box(cx - 0.14 * scale, cx + 0.14 * scale, cy - 0.42 * scale, cy - 0.12 * scale, cz - 0.14 * scale, cz + 0.14 * scale, GOLD * 0.92, hollow=True)
    p3, c3 = _box(cx - 0.30 * scale, cx + 0.30 * scale, cy - 0.12 * scale, cy + 0.02 * scale, cz - 0.30 * scale, cz + 0.30 * scale, GOLD, hollow=True)
    pf, cf = _flame_voxels(cx, cy + 0.02 * scale, cz, h=0.68 * scale, r_base=0.26 * scale, n=1100, rng=rng)
    parts_p.extend([p1, p2, p3, pf])
    parts_c.extend([c1, c2, c3, cf])
    return np.vstack(parts_p), np.vstack(parts_c)


# ======================== 32+ SCULPTED VOXEL DIORAMAS ========================

def m_sacred_flame(rng, accent):
    p, c = _altar_voxels(0, -0.05, 0, 1.18, rng)
    pr, cr = _ring(0, -0.58, 0, 0.78, 0.04, accent, 500, rng=rng)
    return np.vstack([p, pr]), np.vstack([c, cr])


def m_tri_emblem(rng, accent):
    ps, cs = [], []
    for idx, (dx, col) in enumerate(((-0.78, GOLD), (0.0, AMBER), (0.78, CYAN))):
        p, c = _box(dx - 0.22, dx + 0.22, -0.45, 0.48, -0.10, 0.10, col, hollow=True)
        ps.append(p); cs.append(c)
        sp, sc = _sphere(dx, 0.62, 0, 0.14, IVORY, 220, rng=rng)
        ps.append(sp); cs.append(sc)
    return np.vstack(ps), np.vstack(cs)


def m_avesta_scroll(rng, accent):
    # Open curved parchment voxel scroll + rising golden soundwave bars
    xs = np.linspace(-0.95, 0.95, 42)
    zs = np.linspace(-0.42, 0.42, 18)
    gx, gz = np.meshgrid(xs, zs)
    gy = -0.15 + 0.14 * np.cos(gx * 2.4)
    p1 = np.stack([gx.ravel(), gy.ravel(), gz.ravel()], axis=-1).astype(np.float32)
    c1 = np.broadcast_to(GOLD, p1.shape).copy()
    # Roll rods
    p2, c2 = _box(-1.02, -0.92, -0.22, -0.04, -0.48, 0.48, AMBER)
    p3, c3 = _box(0.92, 1.02, -0.22, -0.04, -0.48, 0.48, AMBER)
    # Floating soundwave bars above scroll
    ps, cs = [p1, p2, p3], [c1, c2, c3]
    for k in range(-6, 7):
        bh = 0.15 + 0.35 * math.cos(k * 0.45) ** 2
        pb, cb = _box(k * 0.12 - 0.02, k * 0.12 + 0.02, 0.08, 0.08 + bh, -0.04, 0.04, IVORY)
        ps.append(pb); cs.append(cb)
    return np.vstack(ps), np.vstack(cs)


def m_light_abyss_split(rng, accent):
    # Upper pure white-gold floating voxel dome vs lower jagged obsidian-crimson abyss
    p_top, c_top = _box(-1.05, 1.05, 0.28, 0.56, -0.65, 0.65, IVORY, hollow=True)
    psun, csun = _sphere(0, 0.58, 0, 0.24, GOLD, 450, rng=rng)
    p_bot, c_bot = _box(-1.05, 1.05, -0.64, -0.36, -0.65, 0.65, OBSIDIAN, hollow=True)
    # Jagged crimson spikes rising from bottom
    ps, cs = [p_top, psun, p_bot], [c_top, csun, c_bot]
    for sx, sz, sh in ((-0.65, 0.1, 0.28), (-0.15, -0.2, 0.34), (0.35, 0.15, 0.30), (0.72, -0.1, 0.24)):
        pk, ck = _box(sx - 0.08, sx + 0.08, -0.36, -0.36 + sh, sz - 0.08, sz + 0.08, CRIMSON)
        ps.append(pk); cs.append(ck)
    return np.vstack(ps), np.vstack(cs)


def m_mazda_sun(rng, accent):
    ps, cs = [], []
    p0, c0 = _sphere(0, 0.05, 0, 0.34, GOLD, 900, shell=True, rng=rng)
    ps.append(p0); cs.append(c0)
    # 12 3D golden solar rays
    for k in range(12):
        ang = k * (math.tau / 12.0)
        rs = np.linspace(0.38, 0.96, 14)
        rx = np.cos(ang) * rs; ry = 0.05 + np.sin(ang) * rs; rz = np.zeros_like(rs)
        ps.append(np.stack([rx, ry, rz], axis=-1).astype(np.float32))
        cs.append(np.broadcast_to(IVORY if k % 2 == 0 else GOLD, (len(rs), 3)).copy())
    pr1, cr1 = _ring(0, 0.05, 0, 0.72, 0.03, accent, 550, tilt_x=0.55, rng=rng)
    pr2, cr2 = _ring(0, 0.05, 0, 0.88, 0.03, CYAN, 550, tilt_x=-0.55, tilt_z=0.35, rng=rng)
    ps.extend([pr1, pr2]); cs.extend([cr1, cr2])
    return np.vstack(ps), np.vstack(cs)


def m_ahriman_vortex(rng, accent):
    n = 2400
    u = rng.uniform(0, 1, n)
    ang = u * 14.0 + rng.uniform(0, 1.2, n)
    r = 0.18 + u * 0.95
    x = np.cos(ang) * r
    z = np.sin(ang) * r
    y = -0.55 + u * 1.15 + rng.normal(0, 0.07, n)
    col = np.where((rng.uniform(0, 1, n) > 0.45)[:, None], CRIMSON, OBSIDIAN)
    return np.stack([x, y, z], axis=-1).astype(np.float32), col.astype(np.float32)


def m_cosmic_clock(rng, accent):
    ps, cs = [], []
    # 4 colored quadrant arcs for the 4 x 3,000-year epochs
    q_cols = [CYAN, EMERALD, CRIMSON, GOLD]
    for q in range(4):
        n = 480
        a0 = q * (math.pi / 2) + 0.08
        a1 = (q + 1) * (math.pi / 2) - 0.08
        ang = rng.uniform(a0, a1, n)
        r = rng.uniform(0.54, 0.92, n)
        x = np.cos(ang) * r; z = np.sin(ang) * r; y = rng.uniform(-0.04, 0.04, n)
        ps.append(np.stack([x, y, z], axis=-1).astype(np.float32))
        cs.append(np.broadcast_to(q_cols[q], (n, 3)).copy())
    # Central gnomon spire
    pg, cg = _box(-0.06, 0.06, -0.15, 0.55, -0.06, 0.06, GOLD)
    ps.append(pg); cs.append(cg)
    return np.vstack(ps), np.vstack(cs)


def m_menog_blueprint(rng, accent):
    # Translucent cyan crystal voxel wireframe dome + miniature floating grid island
    p1, c1 = _sphere(0, 0.05, 0, 0.85, CYAN, 1100, shell=True, rng=rng)
    p2, c2 = _box(-0.62, 0.62, -0.32, -0.22, -0.62, 0.62, CYAN * 0.85, hollow=True)
    p3, c3 = _box(-0.22, 0.22, -0.22, 0.24, -0.22, 0.22, IVORY, hollow=True)
    return np.vstack([p1, p2, p3]), np.vstack([c1, c2, c3])


def m_hourglass_pact(rng, accent):
    n = 2200
    t = rng.uniform(-1.0, 1.0, n)
    ang = rng.uniform(0, math.tau, n)
    r = 0.06 + 0.56 * (t * t)
    x = np.cos(ang) * r; z = np.sin(ang) * r; y = t * 0.72
    col = np.where((t >= 0)[:, None], GOLD, CRIMSON)
    p_top, c_top = _box(-0.62, 0.62, 0.70, 0.78, -0.62, 0.62, GOLD, hollow=True)
    p_bot, c_bot = _box(-0.62, 0.62, -0.78, -0.70, -0.62, 0.62, GOLD, hollow=True)
    return np.vstack([np.stack([x, y, z], axis=-1).astype(np.float32), p_top, p_bot]), np.vstack([col.astype(np.float32), c_top, c_bot])


def m_ahuna_wave(rng, accent):
    ps, cs = [], []
    for k in range(5):
        pr, cr = _ring(0, 0.0, 0, 0.22 + k * 0.19, 0.03, GOLD if k % 2 == 0 else IVORY, 380, tilt_x=0.30, rng=rng)
        ps.append(pr); cs.append(cr)
    p0, c0 = _sphere(0, 0, 0, 0.16, IVORY, 300, rng=rng)
    ps.append(p0); cs.append(c0)
    return np.vstack(ps), np.vstack(cs)


def m_getig_world(rng, accent):
    # Lush solid 3D voxel island: earth strata, river, emerald trees, golden sun
    ps, cs = [], []
    pe, ce = _box(-0.92, 0.92, -0.46, -0.26, -0.72, 0.72, EARTH, hollow=True)
    pg, cg = _box(-0.92, 0.92, -0.26, -0.18, -0.72, 0.72, EMERALD)
    pw, cw = _box(-0.18, 0.18, -0.25, -0.16, -0.74, 0.74, CYAN)
    ps.extend([pe, pg, pw]); cs.extend([ce, cg, cw])
    # Voxel trees
    for tx, tz in ((-0.58, -0.32), (-0.48, 0.36), (0.56, -0.26), (0.62, 0.34)):
        pt, ct = _box(tx - 0.04, tx + 0.04, -0.18, 0.08, tz - 0.04, tz + 0.04, EARTH)
        pl, cl = _box(tx - 0.16, tx + 0.16, 0.06, 0.28, tz - 0.16, tz + 0.16, EMERALD, hollow=True)
        ps.extend([pt, pl]); cs.extend([ct, cl])
    # Noon golden sun above
    psun, csun = _sphere(0, 0.64, 0, 0.18, GOLD, 360, rng=rng)
    ps.append(psun); cs.append(csun)
    return np.vstack(ps), np.vstack(cs)


def m_sky_impact(rng, accent):
    # Shattered cyan sky dome + diagonal crimson meteor/serpent streak
    p_sky, c_sky = _sphere(0, 0.15, 0, 0.85, CYAN, 950, shell=True, rng=rng)
    # Remove top-right impact hole
    keep = (p_sky[:, 0] < 0.25) | (p_sky[:, 1] < 0.25)
    p_sky, c_sky = p_sky[keep], c_sky[keep]
    n = 1100
    t = rng.uniform(0, 1, n)
    x = 0.95 - t * 1.35 + rng.normal(0, 0.06, n)
    y = 0.85 - t * 1.25 + rng.normal(0, 0.06, n)
    z = rng.normal(0, 0.09, n)
    c_m = np.where((rng.uniform(0, 1, n) > 0.35)[:, None], CRIMSON, OBSIDIAN)
    return np.vstack([p_sky, np.stack([x, y, z], axis=-1).astype(np.float32)]), np.vstack([c_sky, c_m.astype(np.float32)])


def m_primordial_ox(rng, accent):
    # Sculpted white-jade voxel ox on river bank
    ps, cs = [], []
    # Body
    pb, cb = _box(-0.48, 0.42, -0.18, 0.24, -0.20, 0.20, IVORY, hollow=True)
    # Head + horns
    ph, ch = _box(0.40, 0.68, 0.04, 0.34, -0.15, 0.15, IVORY, hollow=True)
    ph1, ch1 = _box(0.48, 0.56, 0.34, 0.54, -0.22, -0.14, GOLD)
    ph2, ch2 = _box(0.48, 0.56, 0.34, 0.54, 0.14, 0.22, GOLD)
    ps.extend([pb, ph, ph1, ph2]); cs.extend([cb, ch, ch1, ch2])
    # 4 legs
    for lx, lz in ((-0.38, -0.12), (-0.38, 0.12), (0.30, -0.12), (0.30, 0.12)):
        pl, cl = _box(lx - 0.05, lx + 0.05, -0.52, -0.18, lz - 0.05, lz + 0.05, IVORY * 0.9)
        ps.append(pl); cs.append(cl)
    # Moon soul orb floating above
    pm, cm = _sphere(0, 0.66, 0, 0.16, CYAN, 320, rng=rng)
    ps.append(pm); cs.append(cm)
    return np.vstack(ps), np.vstack(cs)


def m_gayomart(rng, accent):
    # Luminous golden voxel giant figure with burning fire heart
    ps, cs = [], []
    p_legs1, c_l1 = _box(-0.18, -0.05, -0.68, -0.08, -0.08, 0.08, IVORY)
    p_legs2, c_l2 = _box(0.05, 0.18, -0.68, -0.08, -0.08, 0.08, IVORY)
    p_torso, c_to = _box(-0.24, 0.24, -0.08, 0.44, -0.14, 0.14, GOLD, hollow=True)
    p_arms, c_ar = _box(-0.56, 0.56, 0.24, 0.38, -0.08, 0.08, IVORY)
    p_head, c_he = _sphere(0, 0.62, 0, 0.16, IVORY, 340, rng=rng)
    p_heart, c_ht = _sphere(0, 0.22, 0.04, 0.11, AMBER, 260, shell=False, rng=rng)
    ps.extend([p_legs1, p_legs2, p_torso, p_arms, p_head, p_heart])
    cs.extend([c_l1, c_l2, c_to, c_ar, c_he, c_ht])
    return np.vstack(ps), np.vstack(cs)


def m_metal_veins(rng, accent):
    # Cross-section earth cube with 8 glowing metallic veins + golden seed at center bottom
    p_earth, c_earth = _box(-0.95, 0.95, -0.56, 0.22, -0.45, 0.45, EARTH * 0.65, hollow=True)
    ps, cs = [p_earth], [c_earth]
    vein_cols = [GOLD, SILVER, AMBER, CYAN, EMERALD, IVORY]
    for k, vc in enumerate(vein_cols):
        y0 = -0.44 + k * 0.11
        pv, cv = _box(-0.85, 0.85, y0, y0 + 0.04, -0.35 + (k % 3) * 0.28, -0.25 + (k % 3) * 0.28, vc)
        ps.append(pv); cs.append(cv)
    p_seed, c_seed = _sphere(0, -0.32, 0, 0.18, GOLD, 400, rng=rng)
    ps.append(p_seed); cs.append(c_seed)
    return np.vstack(ps), np.vstack(cs)


def m_rhubarb_helix(rng, accent):
    # Twin emerald-and-gold double helix sacred rhubarb rising from soil
    n = 1800
    t = rng.uniform(0, 1, n)
    strand = rng.integers(0, 2, n)
    ang = t * 6.5 + strand * math.pi
    r = 0.26 * (1.0 - 0.35 * t) + 0.06
    x = np.cos(ang) * r; z = np.sin(ang) * r; y = -0.58 + t * 1.28
    col = np.where(strand[:, None] == 0, EMERALD, GOLD)
    pg, cg = _box(-0.72, 0.72, -0.64, -0.54, -0.72, 0.72, EARTH, hollow=True)
    return np.vstack([np.stack([x, y, z], axis=-1).astype(np.float32), pg]), np.vstack([col.astype(np.float32), cg])


def m_first_humans(rng, accent):
    ps, cs = [], []
    for sgn, col in ((-1, GOLD), (1, IVORY)):
        dx = sgn * 0.36
        p1, c1 = _box(dx - 0.14, dx + 0.14, -0.45, 0.24, -0.10, 0.10, col, hollow=True)
        p2, c2 = _sphere(dx, 0.42, 0, 0.14, col, 260, rng=rng)
        ps.extend([p1, p2]); cs.extend([c1, c2])
    pb, cb = _box(-0.85, 0.85, -0.55, -0.45, -0.55, 0.55, EMERALD, hollow=True)
    ps.append(pb); cs.append(cb)
    return np.vstack(ps), np.vstack(cs)


def m_cosmic_trap(rng, accent):
    # Outer golden lattice cage sphere trapping crimson dark core
    p_cage, c_cage = _sphere(0, 0, 0, 0.92, GOLD, 1200, shell=True, rng=rng)
    # Keep lattice meridian/latitude bands
    lat_m = np.abs(np.sin(p_cage[:, 1] * 8.0)) < 0.28
    lon_m = np.abs(np.sin(np.arctan2(p_cage[:, 2], p_cage[:, 0]) * 6.0)) < 0.28
    keep = lat_m | lon_m
    p_cage, c_cage = p_cage[keep], c_cage[keep]
    p_core, c_core = _sphere(0, 0, 0, 0.32, CRIMSON, 650, shell=False, rng=rng)
    return np.vstack([p_cage, p_core]), np.vstack([c_cage, c_core])


def m_seven_monoliths(rng, accent):
    ps, cs = [], []
    cols = [GOLD, CYAN, AMBER, SILVER, EARTH, CYAN, EMERALD]
    for k in range(7):
        ang = k * (math.tau / 7.0)
        mx, mz = math.cos(ang) * 0.78, math.sin(ang) * 0.78
        pm, cm = _box(mx - 0.11, mx + 0.11, -0.45, 0.38, mz - 0.11, mz + 0.11, cols[k], hollow=True)
        ps.append(pm); cs.append(cm)
    p0, c0 = _sphere(0, 0.12, 0, 0.22, IVORY, 360, rng=rng)
    ps.append(p0); cs.append(c0)
    return np.vstack(ps), np.vstack(cs)


def m_twin_spirits(rng, accent):
    # Left orderly crystal tower vs right jagged crimson shards
    pl, cl = _box(-0.78, -0.24, -0.52, 0.52, -0.24, 0.24, CYAN, hollow=True)
    pr, cr = _box(0.24, 0.78, -0.52, 0.52, -0.24, 0.24, CRIMSON, hollow=True)
    # Jitter right side to look chaotic
    pr = pr + rng.normal(0, 0.08, pr.shape).astype(np.float32)
    return np.vstack([pl, pr]), np.vstack([cl, cr])


def m_element_monolith(rng, accent):
    p_base, c_base = _box(-0.52, 0.52, -0.56, -0.36, -0.52, 0.52, accent * 0.75, hollow=True)
    p_pil, c_pil = _box(-0.22, 0.22, -0.36, 0.38, -0.22, 0.22, accent, hollow=True)
    p_orb, c_orb = _sphere(0, 0.58, 0, 0.18, IVORY, 360, rng=rng)
    pr, cr = _ring(0, 0.05, 0, 0.62, 0.03, accent, 420, tilt_x=0.35, rng=rng)
    return np.vstack([p_base, p_pil, p_orb, pr]), np.vstack([c_base, c_pil, c_orb, cr])


def m_cosmic_scale(rng, accent):
    ps, cs = [], []
    # Central pillar & beam
    ps.append(_box(-0.06, 0.06, -0.56, 0.45, -0.06, 0.06, GOLD)[0]); cs.append(_box(-0.06, 0.06, -0.56, 0.45, -0.06, 0.06, GOLD)[1])
    # Tilted beam (left light pan slightly lower/weightier)
    xs = np.linspace(-0.82, 0.82, 34)
    ys = 0.42 - xs * 0.12
    pb = np.stack([xs, ys, np.zeros_like(xs)], axis=-1).astype(np.float32)
    ps.append(pb); cs.append(np.broadcast_to(GOLD, pb.shape).copy())
    # Left golden pan + glowing light orb
    p1, c1 = _box(-1.02, -0.62, -0.04, 0.04, -0.22, 0.22, GOLD)
    p1o, c1o = _sphere(-0.82, 0.18, 0, 0.18, IVORY, 340, rng=rng)
    # Right dark pan
    p2, c2 = _box(0.62, 1.02, 0.12, 0.20, -0.22, 0.22, SILVER)
    p2o, c2o = _sphere(0.82, 0.32, 0, 0.13, CRIMSON, 240, rng=rng)
    ps.extend([p1, p1o, p2, p2o]); cs.extend([c1, c1o, c2, c2o])
    return np.vstack(ps), np.vstack(cs)


def m_chinvat_bridge(rng, accent, mode="normal"):
    ps, cs = [], []
    if mode == "wide":
        w = 0.56; col = GOLD
    elif mode == "razor":
        w = 0.04; col = CRIMSON
    else:
        w = 0.22; col = CYAN
    # Bridge deck spanning Z from -1.05 to +1.05
    p_deck, c_deck = _box(-w, w, -0.06, 0.04, -1.05, 1.05, col)
    ps.append(p_deck); cs.append(c_deck)
    # Far cliff gate of light
    p_g1, c_g1 = _box(-0.55, -0.38, -0.10, 0.65, -1.12, -0.95, GOLD if mode != "razor" else CRIMSON)
    p_g2, c_g2 = _box(0.38, 0.55, -0.10, 0.65, -1.12, -0.95, GOLD if mode != "razor" else CRIMSON)
    p_gt, c_gt = _box(-0.55, 0.55, 0.55, 0.68, -1.12, -0.95, IVORY if mode != "razor" else CRIMSON)
    ps.extend([p_g1, p_g2, p_gt]); cs.extend([c_g1, c_g2, c_gt])
    # Abyss below
    p_ab, c_ab = _box(-1.0, 1.0, -0.68, -0.60, -1.0, 1.0, OBSIDIAN if mode != "wide" else EMERALD * 0.6, hollow=True)
    ps.append(p_ab); cs.append(c_ab)
    return np.vstack(ps), np.vstack(cs)


def m_molten_river(rng, accent, pure=False):
    ps, cs = [], []
    # Flanking mountains melting into central glowing river
    for sgn in (-1, 1):
        pm, cm = _box(sgn * 0.42 if sgn > 0 else -1.05, 1.05 if sgn > 0 else -0.42, -0.45, 0.35, -0.82, 0.82, AMBER * 0.7 if not pure else GOLD * 0.8, hollow=True)
        ps.append(pm); cs.append(cm)
    # Glowing molten iron / warm milk river
    xs = np.linspace(-0.42, 0.42, 18)
    zs = np.linspace(-0.95, 0.95, 40)
    gx, gz = np.meshgrid(xs, zs)
    gy = -0.38 + 0.05 * np.sin(gz * 6.0 + gx * 4.0)
    pr = np.stack([gx.ravel(), gy.ravel(), gz.ravel()], axis=-1).astype(np.float32)
    cr = np.broadcast_to(IVORY if pure else AMBER, pr.shape).copy()
    ps.append(pr); cs.append(cr)
    return np.vstack(ps), np.vstack(cs)


def m_faravahar(rng, accent, highlight="full"):
    ps, cs = [], []
    dim = 0.28
    # Central eternal ring
    c_ring = GOLD if highlight in ("full", "ring") else GOLD * dim
    pr, cr = _ring(0, 0.05, 0, 0.24, 0.04, c_ring, 480, tilt_x=math.pi / 2, rng=rng)
    ps.append(pr); cs.append(cr)
    # Central elder torso & head
    c_eld = IVORY if highlight in ("full", "elder") else IVORY * dim
    pe1, ce1 = _box(-0.08, 0.08, 0.05, 0.42, -0.06, 0.06, c_eld)
    pe2, ce2 = _sphere(0, 0.50, 0, 0.10, c_eld, 180, rng=rng)
    ps.extend([pe1, pe2]); cs.extend([ce1, ce2])
    # 3-tier sweeping wings (Good Thoughts, Good Words, Good Deeds)
    c_wing = GOLD if highlight in ("full", "wings") else GOLD * dim
    for tier in range(3):
        span = 0.98 - tier * 0.14
        yy = 0.18 - tier * 0.13
        for sgn in (-1, 1):
            x0, x1 = (0.24, span) if sgn > 0 else (-span, -0.24)
            pw, cw = _box(x0, x1, yy - 0.03, yy + 0.03, -0.05, 0.05, c_wing if tier != 1 else (IVORY if highlight in ("full", "wings") else IVORY * dim))
            ps.append(pw); cs.append(cw)
    # 3-tier tail feathers
    c_tail = CYAN if highlight == "wings" else (GOLD if highlight == "full" else GOLD * dim)
    for tier in range(3):
        tw = 0.16 + tier * 0.08
        yt = -0.22 - tier * 0.13
        pt, ct = _box(-tw, tw, yt - 0.03, yt + 0.03, -0.04, 0.04, c_tail)
        ps.append(pt); cs.append(ct)
    return np.vstack(ps), np.vstack(cs)


def m_sixteen_fires(rng, accent):
    ps, cs = [], []
    # Central huge Atash Behram
    pc, cc = _altar_voxels(0, -0.05, 0, 1.05, rng)
    ps.append(pc); cs.append(cc)
    # 16 surrounding miniature fire beacons
    for k in range(16):
        ang = k * (math.tau / 16.0)
        fx, fz = math.cos(ang) * 0.92, math.sin(ang) * 0.92
        pf, cf = _flame_voxels(fx, -0.36, fz, h=0.26, r_base=0.07, n=75, rng=rng)
        ps.append(pf); cs.append(cf)
    return np.vstack(ps), np.vstack(cs)


def m_dakhma_tower(rng, accent, cross_section=False):
    ps, cs = [], []
    # 3 concentric circular stone tiers + central lime pit
    for rad, h_top, col in ((0.90, 0.28, IVORY * 0.85), (0.62, 0.12, EARTH * 0.95), (0.34, 0.04, SILVER)):
        n = 680
        ang = rng.uniform(0, math.pi if cross_section else math.tau, n)
        y = rng.uniform(-0.46, h_top, n)
        x = np.cos(ang) * rad; z = np.sin(ang) * rad
        ps.append(np.stack([x, y, z], axis=-1).astype(np.float32))
        cs.append(np.broadcast_to(col, (n, 3)).copy())
    # Central sun shaft & lime well
    pw, cw = _box(-0.14, 0.14, -0.52, 0.04, -0.14, 0.14, CYAN, hollow=True)
    ps.append(pw); cs.append(cw)
    return np.vstack(ps), np.vstack(cs)


def m_sudreh_kushti(rng, accent):
    # Pure white Sudreh tunic + golden Gireban pocket + triple-wound Kushti cord
    pt, ct = _box(-0.42, 0.42, -0.52, 0.48, -0.16, 0.16, IVORY, hollow=True)
    pp, cp = _box(-0.08, 0.08, 0.14, 0.28, 0.16, 0.22, GOLD)
    pk, ck = _ring(0, -0.06, 0, 0.46, 0.04, AMBER, 520, rng=rng)
    return np.vstack([pt, pp, pk]), np.vstack([ct, cp, ck])


def m_nowruz_bloom(rng, accent):
    ps, cs = [], []
    # Rising golden vernal sun + lush green Sabzeh sprouts & flowers
    psun, csun = _sphere(0, 0.42, -0.35, 0.32, GOLD, 550, rng=rng)
    pg, cg = _box(-0.95, 0.95, -0.48, -0.36, -0.75, 0.75, EMERALD)
    ps.extend([psun, pg]); cs.extend([csun, cg])
    for i in range(18):
        sx = rng.uniform(-0.82, 0.82); sz = rng.uniform(-0.55, 0.55)
        sh = rng.uniform(0.18, 0.46)
        pb, cb = _box(sx - 0.03, sx + 0.03, -0.36, -0.36 + sh, sz - 0.03, sz + 0.03, EMERALD)
        pf, cf = _box(sx - 0.06, sx + 0.06, -0.36 + sh, -0.28 + sh, sz - 0.06, sz + 0.06, GOLD if i % 2 == 0 else IVORY)
        ps.extend([pb, pf]); cs.extend([cb, cf])
    return np.vstack(ps), np.vstack(cs)


def m_gahambars_wheel(rng, accent):
    ps, cs = [], []
    cols = [CYAN, EMERALD, EARTH, GOLD, IVORY, AMBER]
    for k in range(6):
        ang = k * (math.tau / 6.0)
        mx, mz = math.cos(ang) * 0.72, math.sin(ang) * 0.72
        pb, cb = _box(mx - 0.22, mx + 0.22, -0.35, 0.05, mz - 0.22, mz + 0.22, cols[k], hollow=True)
        ps.append(pb); cs.append(cb)
    pf, cf = _flame_voxels(0, -0.30, 0, h=0.62, r_base=0.22, n=650, rng=rng)
    ps.append(pf); cs.append(cf)
    return np.vstack(ps), np.vstack(cs)


def m_part1_montage(rng, accent):
    # Central sacred fire surrounded by mini Faravahar, Dakhma ring, and cosmic rings
    pc, cc = _altar_voxels(0, -0.15, 0, 0.95, rng)
    pr1, cr1 = _ring(0, 0.15, 0, 0.88, 0.03, GOLD, 550, tilt_x=0.45, rng=rng)
    pr2, cr2 = _ring(0, 0.15, 0, 0.96, 0.03, CYAN, 550, tilt_x=-0.45, rng=rng)
    return np.vstack([pc, pr1, pr2]), np.vstack([cc, cr1, cr2])


VOXEL_MODEL_CATALOG = {
    "voxel_sacred_flame": m_sacred_flame,
    "voxel_tri_emblem": m_tri_emblem,
    "voxel_avesta_scroll": m_avesta_scroll,
    "voxel_light_abyss_split": m_light_abyss_split,
    "voxel_mazda_sun": m_mazda_sun,
    "voxel_ahriman_vortex": m_ahriman_vortex,
    "voxel_cosmic_clock": m_cosmic_clock,
    "voxel_menog_blueprint": m_menog_blueprint,
    "voxel_hourglass_pact": m_hourglass_pact,
    "voxel_ahuna_wave": m_ahuna_wave,
    "voxel_getig_world": m_getig_world,
    "voxel_sky_impact": m_sky_impact,
    "voxel_primordial_ox": m_primordial_ox,
    "voxel_gayomart": m_gayomart,
    "voxel_metal_veins": m_metal_veins,
    "voxel_rhubarb_helix": m_rhubarb_helix,
    "voxel_first_humans": m_first_humans,
    "voxel_cosmic_trap": m_cosmic_trap,
    "voxel_seven_monoliths": m_seven_monoliths,
    "voxel_twin_spirits": m_twin_spirits,
    "voxel_element_monolith": m_element_monolith,
    "voxel_cosmic_scale": m_cosmic_scale,
    "voxel_chinvat_normal": lambda rng, a: m_chinvat_bridge(rng, a, "normal"),
    "voxel_chinvat_wide": lambda rng, a: m_chinvat_bridge(rng, a, "wide"),
    "voxel_chinvat_razor": lambda rng, a: m_chinvat_bridge(rng, a, "razor"),
    "voxel_molten_river": lambda rng, a: m_molten_river(rng, a, False),
    "voxel_pure_river": lambda rng, a: m_molten_river(rng, a, True),
    "voxel_faravahar_full": lambda rng, a: m_faravahar(rng, a, "full"),
    "voxel_faravahar_elder": lambda rng, a: m_faravahar(rng, a, "elder"),
    "voxel_faravahar_wings": lambda rng, a: m_faravahar(rng, a, "wings"),
    "voxel_faravahar_ring": lambda rng, a: m_faravahar(rng, a, "ring"),
    "voxel_sixteen_fires": m_sixteen_fires,
    "voxel_dakhma_tower": lambda rng, a: m_dakhma_tower(rng, a, False),
    "voxel_dakhma_section": lambda rng, a: m_dakhma_tower(rng, a, True),
    "voxel_sudreh_kushti": m_sudreh_kushti,
    "voxel_nowruz_bloom": m_nowruz_bloom,
    "voxel_gahambars_wheel": m_gahambars_wheel,
    "voxel_part1_montage": m_part1_montage,
}


def resolve_voxel_model_name(raw_name: str) -> str:
    """Map any script-declared voxel_* identifier to a sculpted model in VOXEL_MODEL_CATALOG."""
    key = (raw_name or "").split("（")[0].split("(")[0].strip()
    if key in VOXEL_MODEL_CATALOG:
        return key
    aliases = {
        "voxel_border_clash": "voxel_light_abyss_split",
        "voxel_abyss_sleep": "voxel_ahriman_vortex",
        "voxel_seven_creations": "voxel_getig_world",
        "voxel_golden_noon": "voxel_getig_world",
        "voxel_awakening_rift": "voxel_sky_impact",
        "voxel_day_night_orbit": "voxel_cosmic_clock",
        "voxel_river_twins": "voxel_primordial_ox",
        "voxel_ox_bloom": "voxel_nowruz_bloom",
        "voxel_gayomart_siege": "voxel_gayomart",
        "voxel_world_cube": "voxel_getig_world",
        "voxel_good_creation": "voxel_getig_world",
        "voxel_parasite_layer": "voxel_cosmic_trap",
        "voxel_life_pillars": "voxel_getig_world",
        "voxel_allies_of_light": "voxel_sixteen_fires",
        "voxel_hierarchy_apex": "voxel_mazda_sun",
        "voxel_spenta_human": "voxel_element_monolith",
        "voxel_vohu_ox": "voxel_primordial_ox",
        "voxel_asha_fire": "voxel_sacred_flame",
        "voxel_khshathra_sky": "voxel_cosmic_scale",
        "voxel_armaiti_earth": "voxel_element_monolith",
        "voxel_haurvatat_water": "voxel_element_monolith",
        "voxel_ameretat_tree": "voxel_nowruz_bloom",
        "voxel_eco_mandala": "voxel_seven_monoliths",
        "voxel_yazatas_triad": "voxel_tri_emblem",
        "voxel_daevas_swarm": "voxel_ahriman_vortex",
        "voxel_fravashi_wings": "voxel_faravahar_wings",
        "voxel_asha_druj_axis": "voxel_twin_spirits",
        "voxel_freewill_crossroad": "voxel_chinvat_normal",
        "voxel_three_good_rings": "voxel_ahuna_wave",
        "voxel_three_nights": "voxel_cosmic_clock",
        "voxel_chinvat_bridge": "voxel_chinvat_normal",
        "voxel_daena_mirror": "voxel_chinvat_normal",
        "voxel_wide_bridge": "voxel_chinvat_wide",
        "voxel_razor_bridge": "voxel_chinvat_razor",
        "voxel_temporary_abyss": "voxel_light_abyss_split",
        "voxel_saoshyant_dawn": "voxel_mazda_sun",
        "voxel_resurrection": "voxel_first_humans",
        "voxel_purification_wave": "voxel_pure_river",
        "voxel_frashokereti_eden": "voxel_nowruz_bloom",
        "voxel_motif_roots": "voxel_gahambars_wheel",
        "voxel_faravahar_wings_tail": "voxel_faravahar_wings",
        "voxel_faravahar_ring_ribbons": "voxel_faravahar_ring",
        "voxel_fire_mirror": "voxel_sacred_flame",
        "voxel_upward_flame": "voxel_sacred_flame",
        "voxel_three_fire_tiers": "voxel_tri_emblem",
        "voxel_crafts_fires": "voxel_sixteen_fires",
        "voxel_eternal_atash": "voxel_sixteen_fires",
        "voxel_four_classes_fire": "voxel_sacred_flame",
        "voxel_boi_ritual": "voxel_sacred_flame",
        "voxel_pray_to_light": "voxel_mazda_sun",
        "voxel_navjote_gate": "voxel_chinvat_wide",
        "voxel_sudreh_pocket": "voxel_sudreh_kushti",
        "voxel_kushti_knots": "voxel_sudreh_kushti",
        "voxel_element_shields": "voxel_tri_emblem",
        "voxel_three_taboos": "voxel_dakhma_tower",
        "voxel_dakhma_cross_section": "voxel_dakhma_section",
        "voxel_modern_dakhma_split": "voxel_dakhma_tower",
        "voxel_khane_tekani": "voxel_getig_world",
        "voxel_six_gahambars": "voxel_gahambars_wheel",
        "voxel_sadeh_bonfire": "voxel_sacred_flame",
        "voxel_finale_faravahar": "voxel_faravahar_full",
    }
    return aliases.get(key, "voxel_sacred_flame")


def build_voxel_model(model_name: str, accent_hex: str = "#F59E0B", seed: int = 42, max_voxels: int = 2800):
    """Build and cache a grid-snapped 3D voxel model."""
    resolved = resolve_voxel_model_name(model_name)
    cache_key = (resolved, accent_hex, int(seed), int(max_voxels))
    if cache_key in _VOXEL_CACHE:
        return _VOXEL_CACHE[cache_key]
    rng = np.random.default_rng(seed)
    accent = _hex_rgb(accent_hex)
    xyz, rgb = VOXEL_MODEL_CATALOG[resolved](rng, accent)
    vox = _voxelize(xyz, rgb, step=GRID_STEP, max_voxels=max_voxels, seed=seed)
    _VOXEL_CACHE[cache_key] = vox
    return vox
