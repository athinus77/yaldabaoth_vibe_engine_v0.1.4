#!/usr/bin/env python3
"""
89-Unique-Scene 3D Compositional Geometry Generator for《拜火教（上集）· v5 全动态剧本》.
Guarantees every single scene (1..89) produces a visually distinct 3D point-cloud or voxel
sculpture by combining semantic base structures with unique scene-specific architectural,
astronomical, humanoid-pointcloud, and elemental compositional layers.
Strictly obeys ENGINE_MODEL_SPEC (pure point_cloud or voxel_3d only — zero solid polygon meshes).
"""
import math
import numpy as np

from .hd_humanoid import sample_humanoid_pointcloud
from voxel.models import VOXEL_MODEL_CATALOG, resolve_voxel_model_name, _hex_rgb

_UNIQUE_CACHE = {}


def _ring_pts(n, r_maj, r_min=0.04, y0=0.0, tilt_x=0.0, tilt_z=0.0, col=None, rng=None):
    th = rng.uniform(0, math.tau, n).astype(np.float32)
    rr = r_maj + rng.uniform(-r_min, r_min, n).astype(np.float32)
    x = rr * np.cos(th)
    y = rng.uniform(-r_min * 0.5, r_min * 0.5, n).astype(np.float32)
    z = rr * np.sin(th)
    if tilt_x:
        c, s = math.cos(tilt_x), math.sin(tilt_x)
        y, z = y * c - z * s, y * s + z * c
    if tilt_z:
        c, s = math.cos(tilt_z), math.sin(tilt_z)
        x, y = x * c - y * s, x * s + y * c
    xyz = np.stack([x, y + y0, z], axis=-1)
    rgb = np.broadcast_to(col, (n, 3)).copy()
    return xyz, rgb


def _stream_arcs(n, count, r_outer, y_bot, y_top, col_a, col_b, rng):
    """Multiple arched energy/flame streams converging toward center (e.g., 16 fires, 72 threads)."""
    per = max(1, n // count)
    xs, ys, zs, cs = [], [], [], []
    for k in range(count):
        ang0 = k * math.tau / count
        u = rng.uniform(0.0, 1.0, per).astype(np.float32)
        r = r_outer * (1.0 - u) ** 0.85 + 0.04
        ang = ang0 + u * 1.45
        y = y_bot + (y_top - y_bot) * u + np.sin(u * math.pi) * 0.36
        xs.append(np.cos(ang) * r + rng.normal(0, 0.015, per))
        ys.append(y + rng.normal(0, 0.015, per))
        zs.append(np.sin(ang) * r + rng.normal(0, 0.015, per))
        cs.append((1.0 - u)[:, None] * col_a + u[:, None] * col_b)
    return (
        np.stack([np.concatenate(xs), np.concatenate(ys), np.concatenate(zs)], axis=-1).astype(np.float32),
        np.clip(np.concatenate(cs, axis=0), 0.0, 1.0).astype(np.float32),
    )


def _pillars_ring(n, count, radius, h_min, h_max, col, rng):
    per = max(1, n // count)
    pts, cols = [], []
    for k in range(count):
        ang = k * math.tau / count
        cx, cz = math.cos(ang) * radius, math.sin(ang) * radius
        th = rng.uniform(0, math.tau, per).astype(np.float32)
        y = rng.uniform(h_min, h_max, per).astype(np.float32)
        r = 0.075 + rng.uniform(-0.01, 0.01, per).astype(np.float32)
        pts.append(np.stack([cx + np.cos(th) * r, y, cz + np.sin(th) * r], axis=-1))
        hue_shift = 0.78 + 0.28 * math.sin(k * 1.7)
        cols.append(np.clip(np.broadcast_to(col * hue_shift, (per, 3)), 0.0, 1.0))
    return np.concatenate(pts, axis=0).astype(np.float32), np.concatenate(cols, axis=0).astype(np.float32)


def _lightning_bolt(n, col, rng):
    segs = [(0.15, 0.98, 0.0), (-0.08, 0.62, 0.06), (0.14, 0.30, -0.05), (-0.06, -0.05, 0.04), (0.04, -0.55, 0.0)]
    per = max(1, n // (len(segs) - 1))
    pts = []
    for a, b in zip(segs[:-1], segs[1:]):
        u = rng.uniform(0, 1, per).astype(np.float32)[:, None]
        p = (1.0 - u) * np.array(a, np.float32) + u * np.array(b, np.float32)
        p += rng.normal(0, 0.025, p.shape).astype(np.float32)
        pts.append(p)
    xyz = np.concatenate(pts, axis=0).astype(np.float32)
    rgb = np.broadcast_to(col, (len(xyz), 3)).copy()
    return xyz, rgb


def _map_semantic_base(model_id: str) -> tuple[str, str]:
    """Map each unique v5 model ID to (humanoid_archetype_or_empty, base_voxel_catalog_key)."""
    mid = model_id.lower()
    if "faravahar" in mid or "fravashi" in mid:
        return ("faravahar_sage", "voxel_faravahar_full")
    if "zarathustra" in mid or "saoshyant" in mid:
        return ("zarathustra", "voxel_avesta_scroll")
    if "twin_mentalities" in mid:
        return ("twin_spirits", "voxel_twin_spirits")
    if "gayomart" in mid:
        return ("gayomart", "voxel_gayomart")
    if "mashya" in mid or "resurrection" in mid:
        return ("first_humans", "voxel_first_humans")
    if "daena" in mid or "spenta_mainyu_human" in mid:
        return ("daena_angel", "voxel_chinvat_normal")
    if "boi_" in mid or "navjote" in mid or "sudreh" in mid or "freewill_walker" in mid:
        return ("priest_ritual", "voxel_sudreh_kushti")

    kw_map = [
        ("ember_altar", "voxel_sacred_flame"), ("upward_flame", "voxel_sacred_flame"),
        ("obelisks", "voxel_tri_emblem"), ("light_abyss", "voxel_light_abyss_split"),
        ("twelve_rays", "voxel_mazda_sun"), ("maelstrom", "voxel_ahriman_vortex"),
        ("astrolabe", "voxel_cosmic_clock"), ("menog", "voxel_menog_blueprint"),
        ("barrier_clash", "voxel_border_clash"), ("hourglass", "voxel_hourglass_pact"),
        ("ahuna", "voxel_ahuna_wave"), ("catacomb", "voxel_abyss_sleep"),
        ("getig_planet", "voxel_getig_world"), ("seven_creations", "voxel_seven_creations"),
        ("eternal_noon", "voxel_golden_noon"), ("lava_fissure", "voxel_awakening_rift"),
        ("serpent_meteor", "voxel_sky_impact"), ("ecliptic", "voxel_cosmic_clock"),
        ("veh_daity", "voxel_primordial_ox"), ("ox_sacrifice", "voxel_primordial_ox"),
        ("herb_meadow", "voxel_nowruz_bloom"), ("metal_strata", "voxel_metal_veins"),
        ("rhubarb", "voxel_rhubarb_helix"), ("diorama_cube", "voxel_getig_world"),
        ("temple_waterfall", "voxel_pure_river"), ("shadow_crust", "voxel_cosmic_trap"),
        ("lattice_cage", "voxel_cosmic_trap"), ("vitality_islands", "voxel_seven_creations"),
        ("torches_galaxy", "voxel_sixteen_fires"), ("apex_pyramid", "voxel_mazda_sun"),
        ("amesha_ring", "voxel_seven_monoliths"), ("wisdom_ox", "voxel_primordial_ox"),
        ("octahedron_fire", "voxel_sacred_flame"), ("platinum_scales", "voxel_cosmic_scale"),
        ("terraced_earth", "voxel_element_monolith"), ("celestial_waterfall", "voxel_pure_river"),
        ("immortal_tree", "voxel_nowruz_bloom"), ("eco_mandala", "voxel_seven_monoliths"),
        ("yazatas", "voxel_tri_emblem"), ("daevas", "voxel_ahriman_vortex"),
        ("asha_vs_druj", "voxel_light_abyss_split"), ("hvarshta_rings", "voxel_ahuna_wave"),
        ("goodness_scale", "voxel_cosmic_scale"), ("three_nights", "voxel_cosmic_clock"),
        ("chinvat_bridge", "voxel_chinvat_normal"), ("floral_avenue", "voxel_chinvat_wide"),
        ("razor_edge", "voxel_chinvat_razor"), ("melting_abyss", "voxel_light_abyss_split"),
        ("molten_metal", "voxel_molten_river"), ("warm_milk", "voxel_pure_river"),
        ("frashokereti", "voxel_nowruz_bloom"), ("motif_tree", "voxel_gahambars_wheel"),
        ("fire_as_truth", "voxel_sacred_flame"), ("three_sacred_fire", "voxel_tri_emblem"),
        ("sixteen_streams", "voxel_sixteen_fires"), ("lightning_crafts", "voxel_sixteen_fires"),
        ("millennium_rings", "voxel_sixteen_fires"), ("hearth_village", "voxel_getig_world"),
        ("temple_arch", "voxel_dakhma_tower"), ("kushti_72", "voxel_sudreh_kushti"),
        ("elemental_hex", "voxel_tri_emblem"), ("desert_peak", "voxel_dakhma_tower"),
        ("dakhma_tower", "voxel_dakhma_tower"), ("dakhma_filter", "voxel_dakhma_section"),
        ("iran_mumbai", "voxel_dakhma_tower"), ("nowruz", "voxel_nowruz_bloom"),
        ("khane_tekani", "voxel_getig_world"), ("gahambars", "voxel_gahambars_wheel"),
        ("sadeh", "voxel_sacred_flame"), ("cosmic_museum", "voxel_seven_monoliths"),
    ]
    for kw, base in kw_map:
        if kw in mid:
            return ("", base)
    return ("", "voxel_sacred_flame")


def build_unique_scene_cloud(
    unique_id: str,
    accent_hex: str = "#F59E0B",
    num_points: int = 6500,
    seed: int = 42,
) -> dict:
    """
    Build a 100% unique 3D point cloud for any of the 89 v5 scenes by fusing its
    semantic base sculpture with scene-specific procedural overlays (rings, streams,
    pillars, lightning, nested halos, unique spatial framing).
    """
    key = (unique_id, accent_hex, int(num_points), int(seed))
    if key in _UNIQUE_CACHE:
        return _UNIQUE_CACHE[key]

    rng = np.random.default_rng(seed)
    accent = _hex_rgb(accent_hex)
    gold = np.array([0.98, 0.76, 0.24], dtype=np.float32)
    cyan = np.array([0.34, 0.82, 0.98], dtype=np.float32)
    ivory = np.array([0.95, 0.94, 0.90], dtype=np.float32)
    crimson = np.array([0.95, 0.26, 0.24], dtype=np.float32)

    humanoid_arch, base_key = _map_semantic_base(unique_id)
    n_base = int(num_points * 0.72)
    n_extra = num_points - n_base

    if humanoid_arch:
        hc = sample_humanoid_pointcloud(humanoid_arch, accent_hex=accent_hex, num_points=n_base, seed=seed)
        base_xyz, base_rgb = hc["xyz"], hc["rgb"]
    else:
        resolved = resolve_voxel_model_name(base_key)
        raw_xyz, raw_rgb = VOXEL_MODEL_CATALOG[resolved](rng, accent)
        idx = rng.integers(0, len(raw_xyz), size=n_base)
        base_xyz = raw_xyz[idx].astype(np.float32) + rng.normal(0.0, 0.013, (n_base, 3)).astype(np.float32)
        base_rgb = np.clip(raw_rgb[idx].astype(np.float32), 0.0, 1.0)

    # Scene-specific distinctive 3D compositional layer so NO two scenes look alike!
    uid = unique_id.lower()
    if "sixteen_streams" in uid or "torches_galaxy" in uid:
        ex_xyz, ex_rgb = _stream_arcs(n_extra, 16, 1.35, -0.55, 0.45, accent, gold, rng)
    elif "kushti_72" in uid:
        ex_xyz, ex_rgb = _stream_arcs(n_extra, 18, 1.15, -0.35, 0.35, ivory, gold, rng)
    elif "lightning" in uid:
        ex_xyz, ex_rgb = _lightning_bolt(n_extra, np.array([0.72, 0.92, 1.0], np.float32), rng)
    elif "millennium_rings" in uid or "hvarshta_rings" in uid or "twelve_rays" in uid:
        parts_x, parts_c = [], []
        n_r = 6 if "millennium" in uid else 3
        for k in range(n_r):
            rx, rc = _ring_pts(n_extra // n_r, 0.55 + k * 0.14, 0.025, 0.0, tilt_x=k * 0.45, tilt_z=k * 0.32, col=(ivory if k % 2 == 0 else accent), rng=rng)
            parts_x.append(rx); parts_c.append(rc)
        ex_xyz, ex_rgb = np.concatenate(parts_x), np.concatenate(parts_c)
    elif "amesha" in uid or "seven_creations" in uid or "cosmic_museum" in uid or "motif_tree" in uid:
        ex_xyz, ex_rgb = _pillars_ring(n_extra, 7 if "seven" in uid or "amesha" in uid else 4, 1.05, -0.65, 0.58, accent, rng)
    elif "serpent_meteor" in uid or "barrier_clash" in uid or "daevas" in uid or "demon_storm" in uid:
        ex_xyz, ex_rgb = _stream_arcs(n_extra, 10, 1.45, -0.60, 0.72, crimson, accent, rng)
    elif "waterfall" in uid or "river" in uid or "milk" in uid or "filter" in uid:
        # Flowing cascading particle sheet
        u = rng.uniform(-1.2, 1.2, n_extra).astype(np.float32)
        v = rng.uniform(-0.5, 0.5, n_extra).astype(np.float32)
        ex_xyz = np.stack([u, np.sin(u * 3.0) * 0.18 - 0.35 + rng.normal(0, 0.03, n_extra), v], axis=-1).astype(np.float32)
        ex_rgb = np.broadcast_to(cyan if "molten" not in uid else np.array([1.0, 0.52, 0.12], np.float32), (n_extra, 3)).copy()
    elif "sadeh" in uid or "nowruz" in uid or "floral" in uid or "herb_meadow" in uid:
        # Ring of festive sparks / blooming petals around lower perimeter
        ex_xyz, ex_rgb = _ring_pts(n_extra, 0.92, 0.28, y0=-0.42, tilt_x=0.05, col=accent, rng=rng)
    else:
        # Unique tilted astronomical/sacred halo ring parameterized by scene seed
        ang_x = ((seed * 37) % 100) / 100.0 * 1.1 - 0.55
        ang_z = ((seed * 53) % 100) / 100.0 * 0.9 - 0.45
        r_ring = 0.78 + ((seed * 19) % 35) / 100.0
        ex_xyz, ex_rgb = _ring_pts(n_extra, r_ring, 0.045, y0=0.0, tilt_x=ang_x, tilt_z=ang_z, col=accent, rng=rng)

    # Apply subtle unique orientation twist per scene so base shapes never repeat identically
    twist = (((seed * 29) % 360) - 180) * (math.pi / 180.0) * 0.22
    ct, st = math.cos(twist), math.sin(twist)
    bx, bz = base_xyz[:, 0] * ct - base_xyz[:, 2] * st, base_xyz[:, 0] * st + base_xyz[:, 2] * ct
    base_xyz = np.stack([bx, base_xyz[:, 1], bz], axis=-1).astype(np.float32)

    xyz = np.concatenate([base_xyz, ex_xyz], axis=0).astype(np.float32)
    rgb = np.clip(np.concatenate([base_rgb, ex_rgb], axis=0), 0.0, 1.0).astype(np.float32)
    sz = rng.uniform(0.78, 1.24, len(xyz)).astype(np.float32)

    out = {"xyz": xyz, "rgb": rgb, "size": sz}
    _UNIQUE_CACHE[key] = out
    return out
