#!/usr/bin/env python3
"""
v6.1 HD Watertight Voxel Demo: Zoroastrian Sacred Fire Altar (Minecraft / MagicaVoxel Standard).

Demonstrates:
  - Separate atomic HDVoxelGrid assets (static stepped stone altar + static ornate bronze bowl + dynamic sacred flame)
  - Strict integer-lattice 6-connected watertight geometry (zero gaps, HD voxel_size=0.018)
  - True 3D 3-face directional shaded solid cube projection + ambient occlusion + warm firelight bloom
"""
import math
import sys
import time
from pathlib import Path
import cv2
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

from voxel.hd_grid import HDVoxelGrid
from voxel.renderer import _draw_watertight_3d_cubes, _draw_3d_grid


def build_hd_sacred_fire_scene(voxel_size: float = 0.018):
    # 1. Static Stepped Persian Stone Altar Base (56 x 26 x 56 HD grid)
    altar = HDVoxelGrid(voxel_size=voxel_size, seed=101)
    # Tier 1 broad stone plinth
    altar.fill_box(-26, 26, 0, 3, -26, 26, "#475569", jitter=0.04)
    # Tier 2 stepped limestone slab
    altar.fill_box(-21, 21, 4, 7, -21, 21, "#64748B", jitter=0.04)
    # Tier 3 carved altar pedestal shaft with recessed side niches
    altar.fill_box(-14, 14, 8, 21, -14, 14, "#94A3B8", jitter=0.04)
    # Carve 4 recessed ornamental niches on all 4 vertical faces
    altar.carve_box(-8, 8, 11, 18, 12, 14)
    altar.carve_box(-8, 8, 11, 18, -14, -12)
    altar.carve_box(12, 14, 11, 18, -8, 8)
    altar.carve_box(-14, -12, 11, 18, -8, 8)
    # Golden inlaid relief core inside each niche
    altar.fill_box(-5, 5, 13, 16, 11, 11, "#F59E0B", jitter=0.02)
    altar.fill_box(-5, 5, 13, 16, -11, -11, "#F59E0B", jitter=0.02)
    altar.fill_box(11, 11, 13, 16, -5, 5, "#F59E0B", jitter=0.02)
    altar.fill_box(-11, -11, 13, 16, -5, 5, "#F59E0B", jitter=0.02)
    # Tier 4 overhanging stone cornice cap with gold trim
    altar.fill_box(-18, 18, 22, 24, -18, 18, "#CBD5E1", jitter=0.03)
    altar.fill_box(-19, 19, 25, 25, -19, 19, "#FBBF24", jitter=0.02)
    # Corner merlon finials on the altar table
    for sx in (-17, 15):
        for sz in (-17, 15):
            altar.fill_box(sx, sx + 2, 26, 28, sz, sz + 2, "#E2E8F0", jitter=0.03)

    # 2. Static Ornate Bronze Fire Bowl (Atashdan chalice) sitting seamlessly on altar top (y=26..42)
    bowl = HDVoxelGrid(voxel_size=voxel_size, seed=202)
    # Chalice foot & ringed stem
    bowl.fill_cylinder(0.0, 0.0, 0, 2, 10.5, 8.0, "#92400E", jitter=0.03)
    bowl.fill_cylinder(0.0, 0.0, 3, 6, 4.8, 5.2, "#B45309", jitter=0.03)
    bowl.fill_cylinder(0.0, 0.0, 4, 5, 6.4, 6.4, "#F59E0B", jitter=0.02)  # golden collar ring
    # Flared bronze cauldron cup
    bowl.fill_cylinder(0.0, 0.0, 7, 15, 6.0, 14.5, "#B45309", jitter=0.04)
    bowl.fill_cylinder(0.0, 0.0, 14, 16, 14.8, 15.6, "#FBBF24", jitter=0.02)  # gilded rim
    # Hollow inner basin filled with glowing ember bed
    for iy in range(11, 17):
        r_in = 4.5 + (iy - 11) * 1.45
        for ix in range(-14, 15):
            for iz in range(-14, 15):
                if ix * ix + iz * iz <= r_in * r_in:
                    if iy <= 14:
                        bowl.set_voxel(ix, iy, iz, "#EA580C" if (ix + iz) % 2 == 0 else "#F97316", jitter=0.05)
                    else:
                        bowl.clear_voxel(ix, iy, iz)

    # 3. Dynamic Sculpted Voxel Sacred Flame (multi-layered incandescent core + outer dancing tongues)
    flame = HDVoxelGrid(voxel_size=voxel_size, seed=303)
    h_flame = 34
    for iy in range(0, h_flame):
        t = iy / float(h_flame - 1)
        # Organic helical flame taper + graceful S-sway
        cx = math.sin(t * 4.2) * 2.2 * (t ** 0.7)
        cz = math.cos(t * 3.6) * 1.6 * (t ** 0.8)
        r_outer = (1.0 - t ** 1.15) * 9.8 + 1.1 * math.sin(t * 9.0) * (1.0 - t)
        r_outer = max(0.9, r_outer)
        for ix in range(-12, 13):
            for iz in range(-12, 13):
                dx = ix - cx
                dz = iz - cz
                ang = math.atan2(dz, dx)
                # 3-lobe undulating flame silhouette
                lobe = 1.0 + 0.18 * math.sin(ang * 3.0 + t * 5.0)
                dist = math.sqrt(dx * dx + dz * dz) / lobe
                if dist <= r_outer:
                    rn = dist / max(1e-4, r_outer)
                    if t < 0.35 and rn < 0.55:
                        col = "#FEF9C3"  # white-hot incandescent core
                    elif t < 0.62 and rn < 0.72:
                        col = "#FDE047"  # radiant solar gold
                    elif t < 0.84:
                        col = "#F59E0B" if rn < 0.78 else "#EA580C"  # amber & deep orange
                    else:
                        col = "#DC2626" if rn > 0.45 else "#F97316"  # crimson-orange flame tips
                    flame.set_voxel(ix, iy, iz, col, jitter=0.04)

    # Validate watertightness of all 3 atomic HD elements
    v_altar = altar.validate_watertight(min_longest_axis=32)
    v_bowl = bowl.validate_watertight(min_longest_axis=24)
    v_flame = flame.validate_watertight(min_longest_axis=24)

    s_altar = altar.extract_surface(pivot="bottom_center")
    s_bowl = bowl.extract_surface(pivot="bottom_center")
    s_flame = flame.extract_surface(pivot="bottom_center")

    # Assemble layers seamlessly using exact integer-voxel heights
    y_altar_top = float(s_altar["xyz"][:, 1].max()) + voxel_size * 0.5
    bowl_xyz = s_bowl["xyz"].copy()
    bowl_xyz[:, 1] += y_altar_top

    y_ember_bed = y_altar_top + 14.0 * voxel_size
    flame_xyz = s_flame["xyz"].copy()
    flame_xyz[:, 1] += y_ember_bed

    # Add a few tiny crisp floating voxel sparks high above the flame
    rng = np.random.default_rng(777)
    spark_xyz, spark_rgb = [], []
    for k in range(28):
        ang = rng.uniform(0, math.tau)
        rad = rng.uniform(0.10, 0.46)
        sy = y_ember_bed + rng.uniform(0.12, 0.78)
        spark_xyz.append([rad * math.cos(ang), sy, rad * math.sin(ang)])
        spark_rgb.append([1.0, rng.uniform(0.75, 0.96), rng.uniform(0.25, 0.65)])
    spark_xyz = np.array(spark_xyz, dtype=np.float32)
    spark_rgb = np.array(spark_rgb, dtype=np.float32)

    all_xyz = np.concatenate([s_altar["xyz"], bowl_xyz, flame_xyz, spark_xyz], axis=0)
    all_rgb = np.concatenate([s_altar["rgb"], s_bowl["rgb"], s_flame["rgb"], spark_rgb], axis=0)
    # Center vertically in viewport
    all_xyz[:, 1] -= 0.72

    stats = {
        "altar": {"val": v_altar, "filled": s_altar["total_filled"], "surface": s_altar["surface_voxels"]},
        "bowl": {"val": v_bowl, "filled": s_bowl["total_filled"], "surface": s_bowl["surface_voxels"]},
        "flame": {"val": v_flame, "filled": s_flame["total_filled"], "surface": s_flame["surface_voxels"]},
        "total_surface_voxels": len(all_xyz),
    }
    return all_xyz, all_rgb, stats


def render_preview(out_png: str):
    t0 = time.time()
    voxel_size = 0.018
    xyz, rgb, stats = build_hd_sacred_fire_scene(voxel_size=voxel_size)

    yaw = math.radians(-28.0)
    pitch = math.radians(19.0)
    cam_z = 2.65
    fov = 820.0
    Ry = np.array([[math.cos(yaw), 0, math.sin(yaw)], [0, 1, 0], [-math.sin(yaw), 0, math.cos(yaw)]], np.float32)
    Rx = np.array([[1, 0, 0], [0, math.cos(pitch), -math.sin(pitch)], [0, math.sin(pitch), math.cos(pitch)]], np.float32)
    R = Rx @ Ry

    pts = xyz @ R.T
    dz = cam_z - pts[:, 2]
    order = np.argsort(-dz)
    pts, rgb, dz = pts[order], rgb[order], dz[order]
    fog = np.clip(1.12 - dz * 0.055, 0.58, 1.05).astype(np.float32)

    # Deep dark cosmic slate background with warm radial firelight glow
    W, H = 1280, 720
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist_c = np.sqrt(((xx - W * 0.5) / (W * 0.42)) ** 2 + ((yy - H * 0.44) / (H * 0.52)) ** 2)
    glow_bg = np.clip(1.0 - dist_c, 0.0, 1.0) ** 2.2
    buf = np.zeros((H, W, 3), dtype=np.uint8)
    buf[:, :, 0] = np.clip(22 + glow_bg * 16, 0, 255).astype(np.uint8)   # B
    buf[:, :, 1] = np.clip(13 + glow_bg * 38, 0, 255).astype(np.uint8)   # G
    buf[:, :, 2] = np.clip(9 + glow_bg * 72, 0, 255).astype(np.uint8)    # R

    mask = np.zeros((H, W), dtype=np.uint8)
    _draw_3d_grid(buf, R, cam_z, fov, y_floor=-0.73, alpha=0.45)
    _draw_watertight_3d_cubes(buf, mask, pts, np.clip(rgb * fog[:, None], 0, 1), R, cam_z, fov, voxel_size=voxel_size)

    # Subtle golden firelight bloom preserving razor-sharp HD voxel edges
    bloom = cv2.GaussianBlur(buf, (0, 0), sigmaX=5.0, sigmaY=5.0)
    out = cv2.addWeighted(buf, 0.96, bloom, 0.24, 0)

    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(out_png, out)
    print(f"[ok] Rendered HD Sacred Fire Voxel Preview in {(time.time()-t0)*1000:.1f} ms -> {out_png}")
    print(f"     Altar: filled={stats['altar']['filled']} -> surf={stats['altar']['surface']} | ok={stats['altar']['val']['ok']} | iso={stats['altar']['val']['isolated_voxels']}")
    print(f"     Bowl : filled={stats['bowl']['filled']} -> surf={stats['bowl']['surface']} | ok={stats['bowl']['val']['ok']} | iso={stats['bowl']['val']['isolated_voxels']}")
    print(f"     Flame: filled={stats['flame']['filled']} -> surf={stats['flame']['surface']} | ok={stats['flame']['val']['ok']} | iso={stats['flame']['val']['isolated_voxels']}")
    print(f"     Total surface voxels drawn: {stats['total_surface_voxels']}")


if __name__ == "__main__":
    out_p = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parents[2] / "out" / "hd_sacred_fire_voxel_preview.png")
    render_preview(out_p)
