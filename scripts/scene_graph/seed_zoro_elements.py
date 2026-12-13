#!/usr/bin/env python3
"""
Build & persist all 28 reusable atomic 3D elements required by the v6.0 composable script
into assets/elements/ (strictly obeying Y-up pivot & single-responsibility rules).
"""
import math
import sys
from pathlib import Path
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

from scene_graph.asset_store import ElementAssetStore, _hex_rgb, _sample_box_shell, _sample_cylinder_shell
from pointcloud.hd_humanoid import sample_humanoid_pointcloud


def _align_bottom_center(xyz: np.ndarray, target_h: float = 1.0) -> np.ndarray:
    xyz = xyz.astype(np.float32)
    bmin = xyz.min(axis=0)
    bmax = xyz.max(axis=0)
    cx = 0.5 * (bmin[0] + bmax[0])
    cz = 0.5 * (bmin[2] + bmax[2])
    h = max(1e-4, float(bmax[1] - bmin[1]))
    out = xyz.copy()
    out[:, 0] = (out[:, 0] - cx) * (target_h / h)
    out[:, 1] = (out[:, 1] - bmin[1]) * (target_h / h)
    out[:, 2] = (out[:, 2] - cz) * (target_h / h)
    return out


def build_all_28_elements(store: ElementAssetStore | None = None, seed: int = 2027):
    store = store or ElementAssetStore()
    rng = np.random.default_rng(seed)

    # 1. zarathustra_figure (sculpted pure point-cloud prophet, bottom_center, h=1.05)
    c_z = sample_humanoid_pointcloud("zarathustra", accent_hex="#FBBF24", num_points=2600, seed=seed + 1)
    store.save_element(
        "zarathustra_figure", _align_bottom_center(c_z["xyz"], 1.05), c_z["rgb"],
        category="character_part", default_motion="figure_walk_sway", pivot="bottom_center",
        description="先知/祭司/行者雕塑级纯点云人物主体", tags=["figure", "prophet", "humanoid", "point_cloud"]
    )

    # 2. gayomart_figure (sculpted pure point-cloud radiant giant, bottom_center, h=1.15)
    c_g = sample_humanoid_pointcloud("gayomart", accent_hex="#FDE047", num_points=2600, seed=seed + 2)
    store.save_element(
        "gayomart_figure", _align_bottom_center(c_g["xyz"], 1.15), c_g["rgb"],
        category="character_part", default_motion="figure_walk_sway", pivot="bottom_center",
        description="光之原人/救世主雕塑级纯点云人物主体", tags=["figure", "gayomart", "humanoid", "point_cloud"]
    )

    # 3. persian_inscription_obelisk (STATIC, bottom_center, h=1.15)
    p1, c1 = _sample_box_shell(rng, 1300, 0.16, 0.50, 0.14, 0.50, _hex_rgb("#CBD5E1"))
    # Tapered pyramidion top
    u = rng.uniform(0, 1, 350).astype(np.float32)
    ang = rng.uniform(0, math.tau, 350).astype(np.float32)
    r = 0.18 * (1.0 - u)
    p2 = np.stack([r * np.cos(ang), 1.0 + u * 0.18, r * np.sin(ang)], axis=-1)
    c2 = np.tile(_hex_rgb("#FBBF24"), (350, 1))
    # Glowing cuneiform band
    p3, c3 = _sample_box_shell(rng, 300, 0.165, 0.28, 0.145, 0.58, _hex_rgb("#F59E0B"))
    store.save_element(
        "persian_inscription_obelisk", np.concatenate([p1, p2, p3]), np.concatenate([c1, c2, c3]),
        category="architecture", default_motion="static", pivot="bottom_center",
        description="古波斯鎏金楔形文铭文碑（静态建筑）", tags=["obelisk", "static", "architecture"]
    )

    # 4. avesta_light_scroll (DYNAMIC ribbon_flow, center)
    n = 1400
    u = rng.uniform(-0.45, 0.45, n).astype(np.float32)
    v = rng.uniform(-0.22, 0.22, n).astype(np.float32)
    z = 0.08 * np.sin(u * 7.5)
    col = _hex_rgb("#FEF08A")[None, :] * (0.7 + 0.3 * np.cos(u * 4.0)[:, None])
    store.save_element(
        "avesta_light_scroll", np.stack([u, v, z], axis=-1), np.clip(col, 0, 1).astype(np.float32),
        category="symbol", default_motion="ribbon_flow", pivot="center",
        description="悬浮展开的《阿维斯塔》发光圣卷", tags=["scroll", "avesta", "dynamic"]
    )

    # 5. crystal_horizon_plane (STATIC or harmonic_wave, center)
    n = 1400
    x = rng.uniform(-1.35, 1.35, n).astype(np.float32)
    z = rng.uniform(-1.35, 1.35, n).astype(np.float32)
    y = rng.normal(0, 0.008, n).astype(np.float32)
    col = np.where((np.abs(x) < 0.04)[:, None] | (np.abs(z) < 0.04)[:, None], _hex_rgb("#E0F2FE"), _hex_rgb("#38BDF8") * 0.72).astype(np.float32)
    store.save_element(
        "crystal_horizon_plane", np.stack([x, y, z], axis=-1), col,
        category="terrain", default_motion="static", pivot="center",
        description="光暗两界透明真空晶界平面", tags=["plane", "crystal", "horizon"]
    )

    # 6. infinite_light_canopy (DYNAMIC ascend_shimmer, center)
    n = 1800
    ang = rng.uniform(0, math.tau, n).astype(np.float32)
    rad = rng.uniform(0.1, 1.25, n).astype(np.float32)
    y = 0.35 * np.cos(rad * 1.1) + rng.normal(0, 0.04, n).astype(np.float32)
    col = np.clip(_hex_rgb("#FEF9C3")[None, :] * rng.uniform(0.8, 1.1, (n, 1)).astype(np.float32), 0, 1)
    store.save_element(
        "infinite_light_canopy", np.stack([rad * np.cos(ang), y, rad * np.sin(ang)], axis=-1), col,
        category="fx_energy", default_motion="ascend_shimmer", pivot="center",
        description="至高无尽光明白金星穹穹顶", tags=["light", "canopy", "dynamic"]
    )

    # 7. ahriman_abyss_vortex (DYNAMIC magnetic_swirl / seismic_tremor, center)
    n = 1900
    t = rng.uniform(0.12, 1.0, n).astype(np.float32)
    ang = t * 7.0 + rng.integers(0, 4, n).astype(np.float32) * (math.tau / 4.0) + rng.normal(0, 0.22, n).astype(np.float32)
    r = t * 1.05
    y = -0.35 * (1.0 - t) + rng.normal(0, 0.06, n).astype(np.float32)
    col = _hex_rgb("#DC2626")[None, :] * (1.0 - t[:, None] * 0.55) + _hex_rgb("#450A0A")[None, :] * (t[:, None] * 0.55)
    store.save_element(
        "ahriman_abyss_vortex", np.stack([r * np.cos(ang), y, r * np.sin(ang)], axis=-1), np.clip(col, 0, 1).astype(np.float32),
        category="fx_energy", default_motion="seismic_tremor", pivot="center",
        description="安格拉·曼纽暗红深渊黑洞漩涡核", tags=["abyss", "ahriman", "vortex", "dynamic"]
    )

    # 8. ahura_mazda_sun_core (DYNAMIC heartbeat_pulse, center)
    n1 = 1200
    u = rng.uniform(-1, 1, n1).astype(np.float32)
    th = rng.uniform(0, math.tau, n1).astype(np.float32)
    s = np.sqrt(np.maximum(0, 1 - u * u))
    r = 0.34 * rng.uniform(0.75, 1.0, n1).astype(np.float32)
    p_core = np.stack([r * s * np.cos(th), r * u, r * s * np.sin(th)], axis=-1)
    c_core = np.tile(_hex_rgb("#FEF08A"), (n1, 1))
    # 12 rays
    n2 = 1000
    ray_i = rng.integers(0, 12, n2).astype(np.float32)
    ang_r = ray_i * (math.tau / 12.0)
    dist = rng.uniform(0.32, 0.92, n2).astype(np.float32)
    p_ray = np.stack([dist * np.cos(ang_r) + rng.normal(0, 0.02, n2), dist * np.sin(ang_r) + rng.normal(0, 0.02, n2), rng.normal(0, 0.025, n2)], axis=-1).astype(np.float32)
    c_ray = np.tile(_hex_rgb("#F59E0B"), (n2, 1))
    store.save_element(
        "ahura_mazda_sun_core", np.concatenate([p_core, p_ray]), np.concatenate([c_core, c_ray]),
        category="fx_energy", default_motion="heartbeat_pulse", pivot="center",
        description="阿胡拉·马兹达十二芒至高太阳光核", tags=["sun", "mazda", "dynamic"]
    )

    # 9. obsidian_crag_ring (STATIC terrain, bottom_center)
    n = 1800
    ang = rng.uniform(0, math.tau, n).astype(np.float32)
    r = rng.uniform(0.55, 1.18, n).astype(np.float32)
    peak = np.abs(np.sin(ang * 5.0)) * 0.42 + np.abs(np.cos(ang * 3.0)) * 0.22
    y = rng.uniform(0.0, 1.0, n).astype(np.float32) * peak
    col = _hex_rgb("#334155")[None, :] * (0.55 + 0.45 * (y[:, None] / 0.65)) + _hex_rgb("#7F1D1D")[None, :] * 0.22
    store.save_element(
        "obsidian_crag_ring", np.stack([r * np.cos(ang), y, r * np.sin(ang)], axis=-1), np.clip(col, 0, 1).astype(np.float32),
        category="terrain", default_motion="static", pivot="bottom_center",
        description="深渊与荒漠锯齿状黑曜石环形岩脊（静态地形）", tags=["crag", "mountain", "static", "terrain"]
    )

    # 10. astrolabe_dial_base (STATIC prop, bottom_center)
    n = 1500
    ang = rng.uniform(0, math.tau, n).astype(np.float32)
    ring_sel = rng.choice([0.35, 0.68, 0.98], size=n).astype(np.float32) + rng.normal(0, 0.02, n).astype(np.float32)
    y = rng.uniform(0.0, 0.05, n).astype(np.float32)
    col = np.where((ring_sel > 0.85)[:, None], _hex_rgb("#F59E0B"), _hex_rgb("#94A3B8")).astype(np.float32)
    store.save_element(
        "astrolabe_dial_base", np.stack([ring_sel * np.cos(ang), y, ring_sel * np.sin(ang)], axis=-1), col,
        category="prop", default_motion="static", pivot="bottom_center",
        description="四象限/六季节宇宙星盘静态刻度基盘", tags=["astrolabe", "clock", "static", "prop"]
    )

    # 11. menog_crystal_landscape (STATIC terrain, bottom_center)
    n = 1900
    x = rng.uniform(-1.15, 1.15, n).astype(np.float32)
    z = rng.uniform(-1.15, 1.15, n).astype(np.float32)
    y = np.maximum(0.0, 0.28 * np.sin(x * 2.2) * np.cos(z * 2.0) + 0.18 * np.exp(-(x * x + z * z) * 1.4) + 0.15)
    col = _hex_rgb("#38BDF8")[None, :] * (0.55 + 0.45 * y[:, None]) + _hex_rgb("#10B981")[None, :] * 0.25
    store.save_element(
        "menog_crystal_landscape", np.stack([x, y, z], axis=-1), np.clip(col, 0, 1).astype(np.float32),
        category="terrain", default_motion="static", pivot="bottom_center",
        description="灵界水晶山河与翡翠山谷静态地形基底", tags=["landscape", "valley", "static", "terrain"]
    )

    # 12. hex_energy_shield_dome (STATIC architecture or heartbeat_pulse, center)
    n = 1700
    u = rng.uniform(0.0, 1.0, n).astype(np.float32)
    th = rng.uniform(0, math.tau, n).astype(np.float32)
    s = np.sqrt(np.maximum(0, 1 - u * u))
    r = 0.88
    col = _hex_rgb("#38BDF8")[None, :] * (0.7 + 0.3 * u[:, None])
    store.save_element(
        "hex_energy_shield_dome", np.stack([r * s * np.cos(th), r * u - 0.22, r * s * np.sin(th)], axis=-1), np.clip(col, 0, 1).astype(np.float32),
        category="architecture", default_motion="static", pivot="center",
        description="六边形冰蓝能量护盾与真理晶格穹顶", tags=["shield", "dome", "hex", "architecture"]
    )

    # 13. shadow_thorn_cluster (DYNAMIC seismic_tremor, center)
    n = 1700
    spike = rng.integers(0, 14, n)
    s_ang = spike * (math.tau / 14.0)
    t = rng.uniform(0, 1, n).astype(np.float32)
    rad = (1.0 - t) * 0.14
    ang = rng.uniform(0, math.tau, n).astype(np.float32)
    x = np.cos(s_ang) * (0.25 + t * 0.65) + rad * np.cos(ang)
    z = np.sin(s_ang) * (0.25 + t * 0.65) + rad * np.sin(ang)
    y = t * 0.72 - 0.25
    col = _hex_rgb("#EF4444")[None, :] * (0.4 + 0.6 * t[:, None]) + _hex_rgb("#1E1B4B")[None, :] * 0.2
    store.save_element(
        "shadow_thorn_cluster", np.stack([x, y, z], axis=-1).astype(np.float32), np.clip(col, 0, 1).astype(np.float32),
        category="fx_energy", default_motion="seismic_tremor", pivot="center",
        description="暗红毒刺军团、群魔与天雷尖刺簇", tags=["shadow", "thorns", "daeva", "dynamic"]
    )

    # 14. cosmic_hourglass_frame (STATIC prop, bottom_center, h=1.2)
    p1, c1 = _sample_cylinder_shell(rng, 750, 0.42, 0.06, 0.05, 0.60, _hex_rgb("#D97706"), _hex_rgb("#FDE047"))
    p2, c2 = _sample_cylinder_shell(rng, 750, 0.06, 0.42, 0.60, 1.15, _hex_rgb("#FDE047"), _hex_rgb("#D97706"))
    p3, c3 = _sample_box_shell(rng, 250, 0.46, 0.03, 0.46, 0.03, _hex_rgb("#94A3B8"))
    p4, c4 = _sample_box_shell(rng, 250, 0.46, 0.03, 0.46, 1.17, _hex_rgb("#94A3B8"))
    store.save_element(
        "cosmic_hourglass_frame", np.concatenate([p1, p2, p3, p4]), np.concatenate([c1, c2, c3, c4]),
        category="prop", default_motion="static", pivot="bottom_center",
        description="九千年契约双锥宇宙沙漏静态外壳", tags=["hourglass", "static", "prop"]
    )

    # 15. getig_voxel_planet (STATIC terrain sphere, center)
    n = 2100
    u = rng.uniform(-1, 1, n).astype(np.float32)
    th = rng.uniform(0, math.tau, n).astype(np.float32)
    s = np.sqrt(np.maximum(0, 1 - u * u))
    r = 0.62
    is_land = (np.sin(th * 3.0) * np.cos(u * 3.5)) > 0.08
    col = np.where(is_land[:, None], _hex_rgb("#10B981"), _hex_rgb("#38BDF8")).astype(np.float32)
    store.save_element(
        "getig_voxel_planet", np.stack([r * s * np.cos(th), r * u, r * s * np.sin(th)], axis=-1), col,
        category="terrain", default_motion="static", pivot="center",
        description="物质创世翡翠山河与海洋星球主体", tags=["planet", "getig", "static", "terrain"]
    )

    # 16. seven_creations_ring (DYNAMIC vortex_spin, center)
    n = 2100
    idx = rng.integers(0, 7, n)
    palette = np.array([_hex_rgb(h) for h in ("#38BDF8", "#60A5FA", "#D97706", "#10B981", "#E2E8F0", "#FBBF24", "#F97316")], dtype=np.float32)
    ang_c = idx * (math.tau / 7.0)
    cx, cz = 0.82 * np.cos(ang_c), 0.82 * np.sin(ang_c)
    xyz = np.stack([cx + rng.normal(0, 0.11, n), rng.normal(0, 0.11, n), cz + rng.normal(0, 0.11, n)], axis=-1).astype(np.float32)
    store.save_element(
        "seven_creations_ring", xyz, palette[idx],
        category="symbol", default_motion="vortex_spin", pivot="center",
        description="七大原初善造与七圣灵七色星座公转环", tags=["seven", "mandala", "amesha", "dynamic"]
    )

    # 17. primordial_ox_figure (DYNAMIC levitate_orbit, bottom_center)
    # Sculpted ox silhouette: torso + neck/head + 4 legs + twin curved horns
    p_body, c_body = _sample_box_shell(rng, 900, 0.36, 0.18, 0.16, 0.42, _hex_rgb("#F8FAFC"))
    p_head, c_head = _sample_box_shell(rng, 350, 0.14, 0.12, 0.12, 0.56, _hex_rgb("#E2E8F0"))
    p_head[:, 0] += 0.40
    legs_p, legs_c = [], []
    for lx, lz in ((-0.26, -0.10), (-0.26, 0.10), (0.26, -0.10), (0.26, 0.10)):
        lp, lc = _sample_cylinder_shell(rng, 140, 0.045, 0.04, 0.0, 0.26, _hex_rgb("#CBD5E1"), _hex_rgb("#F8FAFC"))
        lp[:, 0] += lx; lp[:, 2] += lz
        legs_p.append(lp); legs_c.append(lc)
    # Horns
    t = rng.uniform(0, 1, 240).astype(np.float32)
    side = rng.choice([-1.0, 1.0], 240).astype(np.float32)
    p_horn = np.stack([0.46 + 0.08 * t, 0.66 + 0.16 * np.sin(t * 2.2), side * (0.08 + 0.14 * t)], axis=-1)
    c_horn = np.tile(_hex_rgb("#FDE047"), (240, 1))
    store.save_element(
        "primordial_ox_figure", np.concatenate([p_body, p_head, p_horn] + legs_p), np.concatenate([c_body, c_head, c_horn] + legs_c),
        category="character_part", default_motion="levitate_orbit", pivot="bottom_center",
        description="白玉点云原初神牛雕像主体", tags=["ox", "gavaevodata", "dynamic"]
    )

    # 18. blooming_herb_field (DYNAMIC harmonic_wave, bottom_center)
    n = 1800
    x = rng.uniform(-1.05, 1.05, n).astype(np.float32)
    z = rng.uniform(-1.05, 1.05, n).astype(np.float32)
    h = rng.uniform(0.02, 0.34, n).astype(np.float32)
    is_bloom = h > 0.26
    col = np.where(is_bloom[:, None], _hex_rgb("#FDE047"), _hex_rgb("#10B981")).astype(np.float32)
    store.save_element(
        "blooming_herb_field", np.stack([x, h, z], axis=-1), col,
        category="fx_fluid", default_motion="harmonic_wave", pivot="bottom_center",
        description="随风起伏摇曳的百草药植、麦浪与春分花海", tags=["herbs", "wheat", "flowers", "dynamic"]
    )

    # 19. eight_metal_strata_block (STATIC terrain, bottom_center)
    strata_cols = ["#FACC15", "#E2E8F0", "#F97316", "#94A3B8", "#38BDF8", "#A855F7", "#64748B", "#D97706"]
    pts_s, cols_s = [], []
    for i, hx in enumerate(strata_cols):
        p, c = _sample_box_shell(rng, 240, 0.92, 0.055, 0.65, 0.06 + i * 0.11, _hex_rgb(hx))
        pts_s.append(p); cols_s.append(c)
    store.save_element(
        "eight_metal_strata_block", np.concatenate(pts_s), np.concatenate(cols_s),
        category="terrain", default_motion="static", pivot="bottom_center",
        description="八大金属彩色矿脉立体地质剖面（静态岩层）", tags=["strata", "metals", "static", "terrain"]
    )

    # 20. double_helix_rhubarb (DYNAMIC vortex_spin, bottom_center)
    n = 1700
    u = rng.uniform(0, 1, n).astype(np.float32)
    strand = rng.choice([0.0, math.pi], n).astype(np.float32)
    ang = u * 8.5 + strand
    r = 0.22 * (1.0 - 0.35 * u) + rng.normal(0, 0.025, n).astype(np.float32)
    xyz = np.stack([r * np.cos(ang), u * 1.15, r * np.sin(ang)], axis=-1).astype(np.float32)
    col = _hex_rgb("#10B981")[None, :] * (1.0 - u[:, None] * 0.4) + _hex_rgb("#FDE047")[None, :] * (u[:, None] * 0.5)
    store.save_element(
        "double_helix_rhubarb", xyz, np.clip(col, 0, 1).astype(np.float32),
        category="symbol", default_motion="vortex_spin", pivot="bottom_center",
        description="双茎缠绕破土而出的神圣大黄草", tags=["rhubarb", "helix", "dynamic"]
    )

    # 21. living_diorama_cube (STATIC terrain, bottom_center)
    p1, c1 = _sample_box_shell(rng, 1000, 0.52, 0.24, 0.52, 0.24, _hex_rgb("#78716C"))
    p2, c2 = _sample_box_shell(rng, 800, 0.52, 0.08, 0.52, 0.54, _hex_rgb("#10B981"))
    store.save_element(
        "living_diorama_cube", np.concatenate([p1, p2]), np.concatenate([c1, c2]),
        category="terrain", default_motion="static", pivot="bottom_center",
        description="丰饶立体生态体素微缩世界立方体", tags=["diorama", "cube", "static", "terrain"]
    )

    # 22. cosmic_scales_beam (DYNAMIC levitate_orbit / heartbeat_pulse, center)
    p1, c1 = _sample_box_shell(rng, 600, 0.78, 0.035, 0.04, 0.22, _hex_rgb("#E2E8F0"))
    p2, c2 = _sample_cylinder_shell(rng, 450, 0.22, 0.14, -0.18, -0.08, _hex_rgb("#FACC15"), _hex_rgb("#FEF08A"))
    p2[:, 0] -= 0.72
    p3, c3 = _sample_cylinder_shell(rng, 450, 0.22, 0.14, -0.18, -0.08, _hex_rgb("#94A3B8"), _hex_rgb("#CBD5E1"))
    p3[:, 0] += 0.72
    store.save_element(
        "cosmic_scales_beam", np.concatenate([p1, p2, p3]), np.concatenate([c1, c2, c3]),
        category="symbol", default_motion="levitate_orbit", pivot="center",
        description="宇宙正义与善恶天平横梁及双托盘", tags=["scales", "justice", "dynamic"]
    )

    # 23. armaiti_terraced_island (STATIC terrain, bottom_center)
    pts_t, cols_t = [], []
    for lvl, (rad, y0, hx) in enumerate([(0.95, 0.0, "#92400E"), (0.72, 0.14, "#B45309"), (0.50, 0.28, "#D97706"), (0.30, 0.42, "#10B981")]):
        p, c = _sample_cylinder_shell(rng, 420, rad, rad * 0.96, y0, y0 + 0.13, _hex_rgb(hx), _hex_rgb("#FDE68A"))
        pts_t.append(p); cols_t.append(c)
    store.save_element(
        "armaiti_terraced_island", np.concatenate(pts_t), np.concatenate(cols_t),
        category="terrain", default_motion="static", pivot="bottom_center",
        description="层叠沃土梯田与永恒乐园浮岛（静态地形）", tags=["terrace", "earth", "static", "terrain"]
    )

    # 24. immortal_tree_canopy (DYNAMIC harmonic_wave / vortex_spin, bottom_center)
    p1, c1 = _sample_cylinder_shell(rng, 600, 0.14, 0.08, 0.0, 0.62, _hex_rgb("#92400E"), _hex_rgb("#D97706"))
    n2 = 1400
    u = rng.uniform(-1, 1, n2).astype(np.float32)
    th = rng.uniform(0, math.tau, n2).astype(np.float32)
    s = np.sqrt(np.maximum(0, 1 - u * u))
    r = rng.uniform(0.28, 0.65, n2).astype(np.float32)
    p2 = np.stack([r * s * np.cos(th), 0.78 + r * u * 0.58, r * s * np.sin(th)], axis=-1)
    c2 = _hex_rgb("#10B981")[None, :] * rng.uniform(0.75, 1.15, (n2, 1)).astype(np.float32)
    store.save_element(
        "immortal_tree_canopy", np.concatenate([p1, p2]), np.concatenate([c1, np.clip(c2, 0, 1)]),
        category="symbol", default_motion="harmonic_wave", pivot="bottom_center",
        description="枝繁叶茂的翡翠不朽生命之树与文明之树", tags=["tree", "immortal", "dynamic"]
    )

    # 25. chinvat_bridge_span (STATIC architecture, bottom_center)
    p1, c1 = _sample_box_shell(rng, 1400, 0.34, 0.04, 1.25, 0.04, _hex_rgb("#38BDF8"))
    p2, c2 = _sample_box_shell(rng, 300, 0.03, 0.12, 1.25, 0.12, _hex_rgb("#F59E0B"))
    p2[:, 0] -= 0.34
    p3, c3 = _sample_box_shell(rng, 300, 0.03, 0.12, 1.25, 0.12, _hex_rgb("#F59E0B"))
    p3[:, 0] += 0.34
    store.save_element(
        "chinvat_bridge_span", np.concatenate([p1, p2, p3]), np.concatenate([c1, c2, c3]),
        category="architecture", default_motion="static", pivot="bottom_center",
        description="横跨无底深渊的青金钦瓦特清算长桥（静态建筑）", tags=["bridge", "chinvat", "static", "architecture"]
    )

    # 26. razor_bridge_blade (STATIC architecture, bottom_center)
    p1, c1 = _sample_box_shell(rng, 1300, 0.025, 0.14, 1.25, 0.14, _hex_rgb("#EF4444"))
    store.save_element(
        "razor_bridge_blade", p1, c1,
        category="architecture", default_motion="static", pivot="bottom_center",
        description="侧翻收窄如剃刀锋刃的单列赤红断桥（静态建筑）", tags=["razor", "bridge", "static", "architecture"]
    )

    # 27. dakhma_stone_tower (STATIC architecture, bottom_center)
    p1, c1 = _sample_cylinder_shell(rng, 1100, 0.72, 0.72, 0.0, 0.44, _hex_rgb("#A8A29E"), _hex_rgb("#D97706"))
    p2, c2 = _sample_cylinder_shell(rng, 450, 0.48, 0.48, 0.0, 0.36, _hex_rgb("#CBD5E1"), _hex_rgb("#E2E8F0"))
    p3, c3 = _sample_cylinder_shell(rng, 300, 0.18, 0.18, 0.0, 0.30, _hex_rgb("#64748B"), _hex_rgb("#94A3B8"))
    store.save_element(
        "dakhma_stone_tower", np.concatenate([p1, p2, p3]), np.concatenate([c1, c2, c3]),
        category="architecture", default_motion="static", pivot="bottom_center",
        description="三层同心圆露天砂岩寂静塔本体（静态建筑）", tags=["dakhma", "tower", "static", "architecture"]
    )

    # 28. persian_courtyard_walls (STATIC architecture, bottom_center)
    p1, c1 = _sample_box_shell(rng, 600, 0.85, 0.24, 0.08, 0.24, _hex_rgb("#D6D3D1"))
    p1[:, 2] -= 0.72
    p2, c2 = _sample_box_shell(rng, 500, 0.08, 0.24, 0.75, 0.24, _hex_rgb("#E7E5E4"))
    p2[:, 0] -= 0.78
    p3, c3 = _sample_box_shell(rng, 500, 0.08, 0.24, 0.75, 0.24, _hex_rgb("#E7E5E4"))
    p3[:, 0] += 0.78
    p4, c4 = _sample_box_shell(rng, 350, 0.35, 0.03, 0.35, 0.03, _hex_rgb("#38BDF8"))
    store.save_element(
        "persian_courtyard_walls", np.concatenate([p1, p2, p3, p4]), np.concatenate([c1, c2, c3, c4]),
        category="architecture", default_motion="static", pivot="bottom_center",
        description="波斯传统雕花中庭宅院与中央水池（静态建筑）", tags=["courtyard", "persian", "static", "architecture"]
    )
    print(f"[ok] Built & saved all 28 new reusable atomic elements! Total in store: {len(store.list_elements())}")


if __name__ == "__main__":
    build_all_28_elements()
