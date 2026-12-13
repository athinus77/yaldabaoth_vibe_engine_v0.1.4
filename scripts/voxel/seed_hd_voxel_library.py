#!/usr/bin/env python3
"""
Build & persist the complete v6.2 HD Watertight Voxel Asset Library (*_hdvox)
into `assets/elements/` using `HDVoxelGrid` (Minecraft / MagicaVoxel Standard).

All assets are strictly 6-connected integer-lattice solid models (voxel_size=0.025,
0 gaps, automatic interior culling + crevice AO) so every voxel_3d scene looks like
crisp, solid, high-definition MagicaVoxel / Minecraft architecture & artifacts.
"""
import math
import sys
from pathlib import Path
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

from voxel.hd_grid import HDVoxelGrid
from scene_graph.asset_store import ElementAssetStore

VS = 0.025  # HD voxel_size (40 voxels per 1.0 unit -> crisp HD + blazing render speed)


def _save_grid(store: ElementAssetStore, eid: str, g: HDVoxelGrid, category: str, motion: str, pivot: str, desc: str, tags: list):
    surf = g.extract_surface(pivot=pivot)
    store.save_element(
        eid, surf["xyz"], surf["rgb"],
        category=category, default_motion=motion, pivot=pivot,
        description=desc, tags=tags + ["hd_voxel", "watertight"],
    )
    return surf["surface_voxels"]


def build_all_hd_voxel_assets(store: ElementAssetStore | None = None):
    store = store or ElementAssetStore()
    counts = {}

    # 1. stone_altar_base_hdvox (stepped limestone altar with carved niches & gold cornice)
    g = HDVoxelGrid(VS, 101)
    g.fill_box(-17, 17, 0, 2, -17, 17, "#475569")
    g.fill_box(-13, 13, 3, 5, -13, 13, "#64748B")
    g.fill_box(-9, 9, 6, 14, -9, 9, "#94A3B8")
    g.carve_box(-5, 5, 8, 12, 8, 9)
    g.carve_box(-5, 5, 8, 12, -9, -8)
    g.carve_box(8, 9, 8, 12, -5, 5)
    g.carve_box(-9, -8, 8, 12, -5, 5)
    g.fill_box(-3, 3, 9, 11, 7, 7, "#F59E0B", 0.02)
    g.fill_box(-3, 3, 9, 11, -7, -7, "#F59E0B", 0.02)
    g.fill_box(-12, 12, 15, 16, -12, 12, "#CBD5E1")
    g.fill_box(-13, 13, 17, 17, -13, 13, "#FBBF24", 0.02)
    counts["stone_altar_base_hdvox"] = _save_grid(store, "stone_altar_base_hdvox", g, "architecture", "static", "bottom_center", "高清无缝阶梯石质圣火祭坛底座", ["altar", "stone"])

    # 2. bronze_fire_bowl_hdvox (ornate footed bronze Atashdan chalice)
    g = HDVoxelGrid(VS, 102)
    g.fill_cylinder(0, 0, 0, 1, 7.2, 5.4, "#92400E")
    g.fill_cylinder(0, 0, 2, 4, 3.4, 3.8, "#B45309")
    g.fill_cylinder(0, 0, 3, 3, 4.6, 4.6, "#F59E0B", 0.02)
    g.fill_cylinder(0, 0, 5, 10, 4.4, 10.2, "#B45309")
    g.fill_cylinder(0, 0, 10, 11, 10.4, 11.0, "#FBBF24", 0.02)
    for iy in range(8, 12):
        r_in = 3.6 + (iy - 8) * 1.3
        for ix in range(-10, 11):
            for iz in range(-10, 11):
                if ix * ix + iz * iz <= r_in * r_in:
                    if iy <= 9:
                        g.set_voxel(ix, iy, iz, "#EA580C" if (ix + iz) % 2 == 0 else "#F97316")
                    else:
                        g.clear_voxel(ix, iy, iz)
    counts["bronze_fire_bowl_hdvox"] = _save_grid(store, "bronze_fire_bowl_hdvox", g, "prop", "static", "bottom_center", "高清无缝青铜圣火盆", ["bowl", "bronze"])

    # 3. sacred_flame_core_hdvox (sculpted multi-layered voxel sacred fire tongues)
    g = HDVoxelGrid(VS, 103)
    h_f = 24
    for iy in range(h_f):
        t = iy / float(h_f - 1)
        cx = math.sin(t * 4.0) * 1.5 * t
        cz = math.cos(t * 3.5) * 1.1 * t
        r_out = max(0.8, (1.0 - t ** 1.15) * 6.8 + 0.8 * math.sin(t * 8.0) * (1.0 - t))
        for ix in range(-8, 9):
            for iz in range(-8, 9):
                dx, dz = ix - cx, iz - cz
                lobe = 1.0 + 0.16 * math.sin(math.atan2(dz, dx) * 3.0 + t * 4.5)
                dist = math.sqrt(dx * dx + dz * dz) / lobe
                if dist <= r_out:
                    rn = dist / max(1e-4, r_out)
                    col = "#FEF9C3" if (t < 0.35 and rn < 0.55) else ("#FDE047" if (t < 0.62 and rn < 0.72) else ("#F59E0B" if t < 0.84 else "#EA580C"))
                    g.set_voxel(ix, iy, iz, col)
    counts["sacred_flame_core_hdvox"] = _save_grid(store, "sacred_flame_core_hdvox", g, "fx_fire", "voxel_flame_flicker", "bottom_center", "高清无缝分层体素圣火核心", ["flame", "fire"])

    # 4. persepolis_column_hdvox (fluted Persian stone column + bull-head capital)
    g = HDVoxelGrid(VS, 104)
    g.fill_box(-6, 6, 0, 2, -6, 6, "#475569")
    g.fill_cylinder(0, 0, 3, 5, 5.2, 4.4, "#64748B")
    g.fill_cylinder(0, 0, 6, 36, 3.6, 3.2, "#CBD5E1")
    # Fluted gold capital & twin bull-protome overhang
    g.fill_box(-5, 5, 37, 39, -5, 5, "#D97706")
    g.fill_box(-8, 8, 40, 42, -4, 4, "#FBBF24", 0.02)
    g.fill_box(-6, 6, 43, 44, -3, 3, "#FDE047", 0.02)
    counts["persepolis_column_hdvox"] = _save_grid(store, "persepolis_column_hdvox", g, "architecture", "static", "bottom_center", "高清无缝波斯波利斯双牛柱头石柱", ["column", "persepolis"])

    # 5. obsidian_pedestal_hdvox (beveled dark obsidian pedestal with gold trim)
    g = HDVoxelGrid(VS, 105)
    g.fill_box(-16, 16, 0, 2, -16, 16, "#1E293B")
    g.fill_box(-13, 13, 3, 7, -13, 13, "#334155")
    g.fill_box(-14, 14, 5, 5, -14, 14, "#F59E0B", 0.02)
    g.fill_box(-11, 11, 8, 10, -11, 11, "#475569")
    g.fill_box(-12, 12, 11, 11, -12, 12, "#FBBF24", 0.02)
    counts["obsidian_pedestal_hdvox"] = _save_grid(store, "obsidian_pedestal_hdvox", g, "prop", "static", "bottom_center", "高清无缝黑曜石鎏金展台底座", ["pedestal", "obsidian"])

    # 6. temple_floor_grid_hdvox (slim checkered stone sanctuary floor slab)
    g = HDVoxelGrid(VS, 106)
    for ix in range(-22, 23):
        for iz in range(-22, 23):
            if abs(ix) >= 21 or abs(iz) >= 21:
                g.set_voxel(ix, 0, iz, "#F59E0B", 0.02)
            elif ((ix // 4) + (iz // 4)) % 2 == 0:
                g.set_voxel(ix, 0, iz, "#1E293B", 0.03)
            else:
                g.set_voxel(ix, 0, iz, "#334155", 0.03)
    counts["temple_floor_grid_hdvox"] = _save_grid(store, "temple_floor_grid_hdvox", g, "terrain", "static", "bottom_center", "高清无缝圣殿棋盘石砖地板", ["floor", "terrain"])

    # 7. persian_courtyard_walls_hdvox (crenellated Persian fire-temple courtyard U-walls)
    g = HDVoxelGrid(VS, 107)
    g.fill_box(-22, 22, 0, 14, -18, -14, "#94A3B8")  # back wall
    g.fill_box(-22, -18, 0, 14, -18, 12, "#64748B")  # left wing
    g.fill_box(18, 22, 0, 14, -18, 12, "#64748B")    # right wing
    g.carve_box(-6, 6, 0, 10, -18, -14)              # central sacred portal
    g.fill_box(-7, 7, 11, 12, -18, -13, "#FBBF24", 0.02)
    # Crenellated battlements along top
    for ix in range(-22, 23, 4):
        g.fill_box(ix, min(22, ix + 1), 15, 16, -18, -14, "#CBD5E1")
    counts["persian_courtyard_walls_hdvox"] = _save_grid(store, "persian_courtyard_walls_hdvox", g, "architecture", "static", "bottom_center", "高清无缝古波斯圣火殿城垣院墙", ["courtyard", "wall"])

    # 8. persian_inscription_obelisk_hdvox (tapered obelisk with gilded cuneiform bands)
    g = HDVoxelGrid(VS, 108)
    g.fill_box(-8, 8, 0, 3, -8, 8, "#475569")
    for iy in range(4, 34):
        r = max(3, int(round(6.2 - (iy - 4) * 0.09)))
        g.fill_box(-r, r, iy, iy, -r, r, "#F59E0B" if iy in (12, 18, 24, 30) else "#94A3B8")
    for iy in range(34, 42):
        r = max(0, int(round((41 - iy) * 0.55)))
        g.fill_box(-r, r, iy, iy, -r, r, "#FDE047", 0.02)
    counts["persian_inscription_obelisk_hdvox"] = _save_grid(store, "persian_inscription_obelisk_hdvox", g, "architecture", "static", "bottom_center", "高清无缝波斯鎏金楔形文方尖碑", ["obelisk", "stele"])

    # 9. behistun_cliff_hdvox (stepped limestone Behistun cliff + recessed gilded cuneiform panel)
    g = HDVoxelGrid(VS, 109)
    g.fill_box(-24, 24, 0, 8, -12, 12, "#475569")
    g.fill_box(-20, 21, 9, 20, -10, 8, "#64748B")
    g.fill_box(-16, 17, 21, 33, -9, 6, "#78716C")
    g.fill_box(-12, 11, 34, 42, -7, 3, "#94A3B8")
    # Recessed bronze frame & glowing tri-lingual cuneiform tablet
    g.carve_box(-11, 11, 14, 28, 6, 8)
    g.fill_box(-11, 11, 14, 28, 5, 5, "#B45309")
    for yb in (17, 21, 25):
        g.fill_box(-9, 9, yb, yb + 1, 6, 6, "#FDE047", 0.02)
    counts["behistun_cliff_hdvox"] = _save_grid(store, "behistun_cliff_hdvox", g, "terrain", "static", "bottom_center", "高清无缝贝希斯敦三语铭文绝壁崖体", ["behistun", "cliff"])

    # 10. ctesiphon_giant_arch_hdvox (iconic Taq Kasra parabolic brick arch + palace wings)
    g = HDVoxelGrid(VS, 110)
    g.fill_box(-26, 26, 0, 3, -11, 11, "#64748B")
    g.fill_parabolic_arch(half_span=12, y_base=4, y_crown=36, thickness=5, z0=-9, z1=9, color_hex="#C2410C", rim_hex="#FBBF24")
    for side in (-1, 1):
        xa, xb = (17, 25) if side > 0 else (-25, -17)
        g.fill_box(xa, xb, 4, 32, 3, 9, "#B45309")
        for ny in (8, 20):
            g.carve_box(xa + 2, xb - 2, ny, ny + 6, 7, 9)
        g.fill_box(xa, xb, 16, 17, 3, 10, "#FBBF24", 0.02)
        g.fill_box(xa, xb, 31, 32, 3, 10, "#FDE047", 0.02)
    counts["ctesiphon_giant_arch_hdvox"] = _save_grid(store, "ctesiphon_giant_arch_hdvox", g, "architecture", "static", "bottom_center", "高清无缝萨珊泰西封单跨抛物线巨拱", ["ctesiphon", "arch"])

    # 11. avesta_codex_hdvox (open gilded Avesta sacred codex on carved wooden lectern)
    g = HDVoxelGrid(VS, 111)
    g.fill_box(-12, 12, 0, 2, -8, 8, "#78350F")
    g.fill_box(-5, 5, 3, 12, -4, 4, "#92400E")
    g.fill_box(-2, 2, 13, 15, -10, 10, "#FBBF24", 0.02)  # spine
    for side in (-1, 1):
        for u in range(2, 17):
            ix = side * u
            iy = 13 + int(u * 0.45)
            g.fill_box(ix, ix, iy - 1, iy - 1, -10, 10, "#991B1B")  # crimson leather cover
            g.fill_box(ix, ix, iy, iy + 1, -9, 9, "#FEF3C7")        # parchment pages
            if u in (5, 9, 13):
                g.fill_box(ix, ix, iy + 1, iy + 1, -7, 7, "#D97706", 0.02)
    counts["avesta_codex_hdvox"] = _save_grid(store, "avesta_codex_hdvox", g, "prop", "static", "bottom_center", "高清无缝鎏金《阿维斯塔》经卷典籍", ["avesta", "codex"])

    # 12. xian_character_stele_hdvox (Tang stone stele with embossed glowing gold "祆")
    g = HDVoxelGrid(VS, 112)
    g.fill_box(-16, 16, 0, 4, -9, 9, "#475569")
    g.fill_box(-13, 13, 5, 7, -7, 7, "#64748B")
    g.fill_box(-12, 12, 8, 36, -4, 4, "#334155")
    g.fill_box(-14, 14, 37, 40, -5, 5, "#64748B")
    g.fill_box(-9, 9, 41, 44, -4, 4, "#94A3B8")
    glyph = [
        "....#........",
        "...#...#####.",
        ".####....#...",
        "....#....#...",
        "...#.#######.",
        "..##....#....",
        ".#.#...#.#...",
        "...#..#...#..",
        "...#.#.....#.",
        "...##.......#",
        "...#.........",
    ]
    for r_i, row_s in enumerate(glyph):
        for c_i, ch in enumerate(row_s):
            if ch == "#":
                gx = -9 + int(round(c_i * 1.5))
                gy = 32 - r_i * 2
                g.fill_box(gx, gx + 1, gy, gy + 1, 5, 5, "#FDE047", 0.02)
                g.fill_box(gx, gx + 1, gy, gy + 1, -5, -5, "#FDE047", 0.02)
    counts["xian_character_stele_hdvox"] = _save_grid(store, "xian_character_stele_hdvox", g, "architecture", "static", "bottom_center", "高清无缝盛唐鎏金汉字“祆”石碑", ["xian", "stele"])

    # 13. tang_sabao_seal_hdvox (Tang Dynasty official Sabao bronze/gold square seal)
    g = HDVoxelGrid(VS, 113)
    g.fill_box(-12, 12, 0, 2, -12, 12, "#DC2626")
    g.fill_box(-12, 12, 3, 12, -12, 12, "#D97706")
    g.fill_box(-10, 10, 13, 15, -10, 10, "#FBBF24", 0.02)
    g.fill_box(-7, 7, 16, 22, -4, 4, "#F59E0B")
    g.carve_box(-3, 3, 17, 20, -4, 4)  # handle arch hole
    g.fill_box(-5, 5, 23, 29, -5, 5, "#FDE047", 0.02)
    g.fill_box(-3, 3, 30, 33, -3, 3, "#FEF08A", 0.02)
    counts["tang_sabao_seal_hdvox"] = _save_grid(store, "tang_sabao_seal_hdvox", g, "prop", "static", "bottom_center", "高清无缝盛唐正五品“萨保”青铜官印", ["sabao", "seal"])

    # 14. sogdian_sarcophagus_hdvox (house-shaped Sogdian stone funerary hall)
    g = HDVoxelGrid(VS, 114)
    g.fill_box(-19, 19, 0, 4, -12, 12, "#64748B")
    g.fill_box(-16, 16, 5, 7, -10, 10, "#94A3B8")
    g.fill_box(-15, 15, 8, 22, -9, 9, "#CBD5E1")
    g.fill_box(-11, 11, 11, 19, 10, 10, "#F59E0B", 0.02)
    g.fill_box(-11, 11, 11, 19, -10, -10, "#F59E0B", 0.02)
    for k, (wx, wz, col) in enumerate([(19, 12, "#475569"), (16, 10, "#64748B"), (13, 8, "#94A3B8"), (10, 6, "#CBD5E1"), (8, 3, "#FBBF24")]):
        g.fill_box(-wx, wx, 23 + k * 2, 24 + k * 2, -wz, wz, col)
    counts["sogdian_sarcophagus_hdvox"] = _save_grid(store, "sogdian_sarcophagus_hdvox", g, "prop", "static", "bottom_center", "高清无缝粟特殿堂式石椁文物", ["sogdian", "sarcophagus"])

    # 15. persian_dhow_ship_hdvox (curved wooden Arabian Sea dhow + triangular lateen sail)
    g = HDVoxelGrid(VS, 115)
    for ix in range(-22, 23):
        u = ix / 22.0
        half_w = int(round(7.5 * max(0.0, 1.0 - u * u)))
        y_top = 11 if u < -0.35 else int(round(8 + 2.5 * max(0.0, u)))
        if half_w >= 1:
            g.fill_box(ix, ix, 0, y_top, -half_w, half_w, "#92400E")
            g.fill_box(ix, ix, y_top, y_top, -half_w, half_w, "#D97706")
    g.fill_box(-1, 1, 8, 38, -1, 1, "#78350F")  # mast
    # Billowing lateen sail (solid 2-voxel-thick curved cloth)
    for iy in range(13, 39):
        t = (iy - 13) / 25.0
        x_lo = -12 + int(t * 14)
        x_hi = 17 - int(t * 14)
        for ix in range(x_lo, x_hi + 1):
            u_s = (ix - x_lo) / max(1.0, float(x_hi - x_lo))
            iz = 2 + int(round(3.5 * math.sin(u_s * math.pi) * math.sin(t * math.pi)))
            col = "#F59E0B" if iy <= 15 else "#FEF3C7"
            g.fill_box(ix, ix, iy, iy, iz, iz + 1, col, 0.02)
    counts["persian_dhow_ship_hdvox"] = _save_grid(store, "persian_dhow_ship_hdvox", g, "prop", "static", "bottom_center", "高清无缝阿拉伯海波斯三角帆古船", ["dhow", "ship"])

    # 16. milk_bowl_hdvox (ornate brass Gujarati bowl brimming with ivory milk + golden spoon)
    g = HDVoxelGrid(VS, 116)
    g.fill_cylinder(0, 0, 0, 3, 8.0, 5.5, "#B45309")
    for iy in range(4, 19):
        t = (iy - 4) / 14.0
        r = 5.5 + 10.5 * math.sqrt(t)
        g.fill_cylinder(0, 0, iy, iy, r, r, "#FDE047" if iy >= 17 else "#D97706")
    g.fill_cylinder(0, 0, 15, 17, 14.2, 14.5, "#F8FAFC", 0.01)  # brimming milk
    for k in range(16):
        g.fill_box(3 + k, 3 + k, 17 + k // 2, 18 + k // 2, -1, 1, "#FBBF24", 0.02)  # sugar spoon
    counts["milk_bowl_hdvox"] = _save_grid(store, "milk_bowl_hdvox", g, "prop", "static", "bottom_center", "高清无缝古吉拉特满碗鲜乳与鎏金糖匙", ["milk", "bowl"])

    # 17. rock_mic_stand_hdvox (Freddie Mercury's iconic tilted golden chrome mic stand)
    g = HDVoxelGrid(VS, 117)
    g.fill_cylinder(0, 0, 0, 2, 8.5, 7.5, "#475569")
    g.fill_cylinder(0, 0, 3, 25, 1.4, 1.4, "#E2E8F0")
    for k in range(15):
        g.fill_box(int(k * 0.6), int(k * 0.6) + 1, 25 + k, 26 + k, -1, 1, "#FBBF24", 0.02)
    g.fill_cylinder(9, 0, 39, 44, 2.8, 3.0, "#FEF08A", 0.02)
    counts["rock_mic_stand_hdvox"] = _save_grid(store, "rock_mic_stand_hdvox", g, "prop", "static", "bottom_center", "高清无缝鎏金摇滚立式麦克风架", ["mic", "rock"])

    # 18. faravahar_wings_hdvox (stepped 3-tier golden-cyan Faravahar wings -> voxel_wing_articulate)
    g = HDVoxelGrid(VS, 118)
    for side in (-1, 1):
        for tier, (y0, y1, x_end, col) in enumerate([(2, 5, 24, "#FDE047"), (-2, 1, 21, "#F59E0B"), (-6, -3, 17, "#38BDF8")]):
            g.fill_box(side * 4, side * x_end, y0, y1, -1, 1, col, 0.02)
    counts["faravahar_wings_hdvox"] = _save_grid(store, "faravahar_wings_hdvox", g, "character_part", "voxel_wing_articulate", "center", "高清无缝法拉瓦哈三层羽翼", ["faravahar", "wings"])

    # 19. faravahar_ring_core_hdvox (solid golden central ring & ribbon)
    g = HDVoxelGrid(VS, 119)
    for ang_d in range(0, 360, 6):
        rad = math.radians(ang_d)
        ix, iy = int(round(7.5 * math.cos(rad))), int(round(7.5 * math.sin(rad)))
        g.fill_box(ix - 1, ix + 1, iy - 1, iy + 1, -1, 1, "#FBBF24", 0.02)
    g.fill_box(-3, 3, -13, -7, -1, 1, "#F59E0B")
    counts["faravahar_ring_core_hdvox"] = _save_grid(store, "faravahar_ring_core_hdvox", g, "symbol", "voxel_turntable_gear", "center", "高清无缝法拉瓦哈中心圣环", ["faravahar", "ring"])

    # 20. solar_halo_ring_hdvox (crisp golden sun-wheel halo ring -> voxel_turntable_gear)
    g = HDVoxelGrid(VS, 120)
    for ang_d in range(0, 360, 4):
        rad = math.radians(ang_d)
        ix, iy = int(round(16.0 * math.cos(rad))), int(round(16.0 * math.sin(rad)))
        g.fill_box(ix - 1, ix + 1, iy - 1, iy + 1, -1, 1, "#FDE047" if ang_d % 30 == 0 else "#F59E0B", 0.02)
    counts["solar_halo_ring_hdvox"] = _save_grid(store, "solar_halo_ring_hdvox", g, "fx_energy", "voxel_turntable_gear", "center", "高清无缝太阳光轮星环", ["halo", "solar"])

    # 21. water_cascade_stream_hdvox (stepped turquoise-and-foam voxel water channel -> voxel_column_ripple)
    g = HDVoxelGrid(VS, 121)
    for ix in range(-18, 19):
        for iz in range(-18, 19):
            r = math.sqrt(ix * ix + iz * iz)
            if 10.0 <= r <= 18.0:
                col = "#E0F2FE" if (ix + iz) % 5 == 0 else ("#38BDF8" if r < 14.5 else "#0284C7")
                g.fill_box(ix, ix, 0, 1, iz, iz, col, 0.03)
    counts["water_cascade_stream_hdvox"] = _save_grid(store, "water_cascade_stream_hdvox", g, "fx_fluid", "voxel_column_ripple", "bottom_center", "高清无缝圣水阶梯流瀑环", ["water", "river"])

    # 22 & 23. zarathustra_figure_hdvox & gayomart_figure_hdvox (Minecraft-style HD voxel prophet/figure!)
    def _build_minecraft_figure(seed_v: int, robe_col: str, trim_col: str, crown_col: str):
        gf = HDVoxelGrid(VS, seed_v)
        # Legs / boots
        gf.fill_box(-5, -1, 0, 11, -2, 2, "#334155")
        gf.fill_box(1, 5, 0, 11, -2, 2, "#334155")
        # Robed torso + gold belt sash
        gf.fill_box(-6, 6, 12, 26, -3, 3, robe_col)
        gf.fill_box(-6, 6, 15, 16, -4, 4, trim_col, 0.02)
        # Articulated arms
        gf.fill_box(-10, -7, 14, 26, -2, 2, robe_col)
        gf.fill_box(7, 10, 14, 26, -2, 2, robe_col)
        # Head + beard + radiant crown
        gf.fill_box(-4, 4, 27, 35, -4, 4, "#FDE68A")
        gf.fill_box(-4, 4, 27, 29, 4, 5, "#94A3B8")  # beard
        gf.fill_box(-5, 5, 35, 38, -5, 5, crown_col, 0.02)
        return gf

    counts["zarathustra_figure_hdvox"] = _save_grid(store, "zarathustra_figure_hdvox", _build_minecraft_figure(122, "#F8FAFC", "#F59E0B", "#FBBF24"), "character_part", "voxel_figure_march", "bottom_center", "高清无缝我的世界风格白袍祭司/先知体素人物", ["figure", "prophet"])
    counts["gayomart_figure_hdvox"] = _save_grid(store, "gayomart_figure_hdvox", _build_minecraft_figure(123, "#FBBF24", "#FEF08A", "#38BDF8"), "character_part", "voxel_figure_march", "bottom_center", "高清无缝金辉圣王/守护者体素人物", ["figure", "king"])

    # 24. floating_embers_hdvox (crisp floating mini-voxel ember cubes -> voxel_ember_ascend)
    g = HDVoxelGrid(VS, 124)
    rng = np.random.default_rng(124)
    for _ in range(38):
        ang = rng.uniform(0, math.tau)
        rad = rng.uniform(6, 19)
        ix, iz = int(round(rad * math.cos(ang))), int(round(rad * math.sin(ang)))
        iy = int(rng.integers(2, 28))
        g.set_voxel(ix, iy, iz, "#FEF08A" if iy > 16 else "#F59E0B", 0.03)
    counts["floating_embers_hdvox"] = _save_grid(store, "floating_embers_hdvox", g, "fx_particle", "voxel_ember_ascend", "bottom_center", "高清无缝升腾体素火星块层", ["embers", "fx"])

    # 25. armaiti_terraced_island_hdvox (stepped emerald & sandstone terraced oasis mountain)
    g = HDVoxelGrid(VS, 125)
    g.fill_cylinder(0, 0, 0, 3, 20.0, 18.0, "#78716C")
    g.fill_cylinder(0, 0, 4, 7, 16.5, 14.5, "#92400E")
    g.fill_cylinder(0, 0, 8, 10, 13.0, 12.0, "#10B981")
    counts["armaiti_terraced_island_hdvox"] = _save_grid(store, "armaiti_terraced_island_hdvox", g, "terrain", "static", "bottom_center", "高清无缝阶梯绿洲圣山浮岛", ["island", "mountain"])

    # 26. blooming_herb_field_hdvox (emerald voxel botanical garden tufts -> voxel_piston_build)
    g = HDVoxelGrid(VS, 126)
    for ix in range(-14, 15, 4):
        for iz in range(-14, 15, 4):
            if ix * ix + iz * iz <= 15 * 15:
                g.fill_box(ix, ix + 1, 0, 3, iz, iz + 1, "#10B981")
                g.set_voxel(ix, 4, iz, "#FDE047" if (ix + iz) % 8 == 0 else "#34D399")
    counts["blooming_herb_field_hdvox"] = _save_grid(store, "blooming_herb_field_hdvox", g, "fx_fluid", "voxel_piston_build", "bottom_center", "高清无缝生机草木体素丛", ["herbs", "garden"])

    # 27. immortal_tree_canopy_hdvox (lush stepped voxel cypress / sacred tree canopy)
    g = HDVoxelGrid(VS, 127)
    g.fill_box(-2, 2, 0, 14, -2, 2, "#78350F")
    for k, (r, y0, y1, col) in enumerate([(11, 12, 16, "#059669"), (9, 17, 21, "#10B981"), (6, 22, 26, "#34D399"), (3, 27, 30, "#FDE047")]):
        g.fill_cylinder(0, 0, y0, y1, r, max(1, r - 1), col)
    counts["immortal_tree_canopy_hdvox"] = _save_grid(store, "immortal_tree_canopy_hdvox", g, "symbol", "voxel_block_levitate", "bottom_center", "高清无缝不朽圣树冠盖", ["tree", "cypress"])

    # 28. cosmic_hourglass_frame_hdvox (bronze architectural hourglass frame)
    g = HDVoxelGrid(VS, 128)
    g.fill_box(-12, 12, 0, 2, -12, 12, "#B45309")
    g.fill_box(-12, 12, 30, 32, -12, 12, "#FBBF24", 0.02)
    for sx in (-10, 9):
        for sz in (-10, 9):
            g.fill_box(sx, sx + 1, 3, 29, sz, sz + 1, "#D97706")
    for iy in range(3, 30):
        r = max(1.5, abs(iy - 16) * 0.65)
        g.fill_cylinder(0, 0, iy, iy, r, r, "#38BDF8" if iy < 16 else "#FDE047")
    counts["cosmic_hourglass_frame_hdvox"] = _save_grid(store, "cosmic_hourglass_frame_hdvox", g, "prop", "static", "bottom_center", "高清无缝鎏金历史时间沙漏", ["hourglass", "time"])

    # 29. avesta_light_scroll_hdvox (floating open golden parchment scroll -> voxel_block_levitate)
    g = HDVoxelGrid(VS, 129)
    g.fill_cylinder(-13, 0, -6, 6, 2.2, 2.2, "#B45309")
    g.fill_cylinder(13, 0, -6, 6, 2.2, 2.2, "#B45309")
    g.fill_box(-11, 11, -5, 5, -1, 1, "#FEF3C7")
    for yy in (-3, 0, 3):
        g.fill_box(-9, 9, yy, yy, 1, 1, "#D97706", 0.02)
    counts["avesta_light_scroll_hdvox"] = _save_grid(store, "avesta_light_scroll_hdvox", g, "symbol", "voxel_block_levitate", "center", "高清无缝悬浮鎏金圣卷", ["scroll", "avesta"])

    # 30. astrolabe_dial_base_hdvox & seven_creations_ring_hdvox
    g = HDVoxelGrid(VS, 130)
    g.fill_cylinder(0, 0, 0, 2, 15.0, 14.0, "#B45309")
    g.fill_cylinder(0, 0, 3, 3, 12.0, 12.0, "#1E293B")
    g.fill_box(-12, 12, 4, 4, -1, 1, "#FBBF24", 0.02)
    g.fill_box(-1, 1, 4, 4, -12, 12, "#FBBF24", 0.02)
    counts["astrolabe_dial_base_hdvox"] = _save_grid(store, "astrolabe_dial_base_hdvox", g, "prop", "static", "bottom_center", "高清无缝波斯青铜星盘底座", ["astrolabe", "dial"])

    g = HDVoxelGrid(VS, 131)
    for k in range(7):
        a = k * (math.tau / 7.0)
        ix, iz = int(round(13 * math.cos(a))), int(round(13 * math.sin(a)))
        g.fill_box(ix - 2, ix + 2, -2, 2, iz - 2, iz + 2, ["#F59E0B", "#38BDF8", "#10B981", "#FDE047", "#A855F7", "#F97316", "#E2E8F0"][k])
    counts["seven_creations_ring_hdvox"] = _save_grid(store, "seven_creations_ring_hdvox", g, "symbol", "voxel_turntable_gear", "center", "高清无缝七大创造星环", ["seven_creations", "ring"])

    # 31. obsidian_crag_ring_hdvox, shadow_thorn_cluster_hdvox, ahriman_abyss_vortex_hdvox, stardust_vortex_hdvox
    g = HDVoxelGrid(VS, 132)
    for k in range(10):
        a = k * (math.tau / 10.0)
        ix, iz = int(round(16 * math.cos(a))), int(round(16 * math.sin(a)))
        h = 6 + (k % 3) * 4
        g.fill_box(ix - 2, ix + 2, 0, h, iz - 2, iz + 2, "#334155")
    counts["obsidian_crag_ring_hdvox"] = _save_grid(store, "obsidian_crag_ring_hdvox", g, "terrain", "static", "bottom_center", "高清无缝黑曜石断崖石环", ["crag", "terrain"])

    g = HDVoxelGrid(VS, 133)
    for k in range(8):
        a = k * (math.tau / 8.0)
        for s in range(1, 14):
            ix, iz = int(round(s * math.cos(a))), int(round(s * math.sin(a)))
            g.fill_box(ix, ix + 1, 0, max(1, 14 - s), iz, iz + 1, "#DC2626" if s < 6 else "#7F1D1D")
    counts["shadow_thorn_cluster_hdvox"] = _save_grid(store, "shadow_thorn_cluster_hdvox", g, "fx_energy", "voxel_quake_shift", "bottom_center", "高清无缝暗红荆棘裂隙体素簇", ["shadow", "thorn"])

    g = HDVoxelGrid(VS, 134)
    for k in range(36):
        a = k * 0.42
        r = 3.0 + k * 0.38
        ix, iz = int(round(r * math.cos(a))), int(round(r * math.sin(a)))
        g.fill_box(ix - 1, ix + 1, -1, 1, iz - 1, iz + 1, "#DC2626" if k < 18 else "#991B1B")
    counts["ahriman_abyss_vortex_hdvox"] = _save_grid(store, "ahriman_abyss_vortex_hdvox", g, "fx_energy", "voxel_quake_shift", "center", "高清无缝深渊暗红旋涡体素核", ["abyss", "vortex"])

    g = HDVoxelGrid(VS, 135)
    for k in range(32):
        a = k * 0.45
        r = 4.0 + k * 0.40
        ix, iz = int(round(r * math.cos(a))), int(round(r * math.sin(a)))
        g.fill_box(ix - 1, ix + 1, -1, 1, iz - 1, iz + 1, "#FDE047" if k % 2 == 0 else "#38BDF8")
    counts["stardust_vortex_hdvox"] = _save_grid(store, "stardust_vortex_hdvox", g, "fx_energy", "voxel_turntable_gear", "center", "高清无缝星尘金色旋涡环", ["stardust", "vortex"])

    print(f"[ok] Built & saved {len(counts)} HD watertight Minecraft/MagicaVoxel assets into {store.store_dir}!")
    print(f"     Avg surface voxels/asset: {sum(counts.values())/len(counts):.0f} | Max: {max(counts.values())}")


if __name__ == "__main__":
    build_all_hd_voxel_assets()
