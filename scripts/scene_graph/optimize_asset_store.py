#!/usr/bin/env python3
"""
Vibe Engine v7.3 — Asset Store Optimizer & Pleroma Deity Variant Refactoring
============================================================================
1. Refactors the 4 Pleroma Luminaries (luminary_harmozel, luminary_oroiael,
   luminary_daveithai, luminary_eleleth) to share ONE base geometry
   (`luminary_base_deity`) + palette_remap + lightweight unique addons
   (eliminating 100% of recolor duplication!).
2. Converts all remaining float32 .npz files in assets/elements/ to compact
   q16_u8 quantized encoding (~3.5x smaller on disk with zero visible loss).
3. Verifies every single element in assets/elements/index.json loads cleanly.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

PROJ_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJ_ROOT / "scripts"))

from scene_graph.asset_store import ElementAssetStore
from scene_graph.seed_character_library import PointCloudBuilder
from scene_graph.seed_gnostic_pantheon import _add_wings, _add_tilted_ring


def refactor_pleroma_luminaries(store: ElementAssetStore):
    """Extract shared winged deity base + 4 lightweight unique addons, then convert 4 Luminaries to variant_ref."""
    # 1. Shared base winged Luminary deity (gold reference palette)
    b = PointCloudBuilder(seed=9100)
    b.frustum(0.14, 1.02, 0.42, 0.32, 0.18, 0.15, 980, "#F59E0B", pleats=12, pleat_amp=0.06, color_top="#FFFBEB")
    b.frustum(1.02, 1.54, 0.18, 0.15, 0.25, 0.16, 620, "#FFFBEB", color_top="#FFFFFF")
    b.ellipsoid((0.0, 1.76, 0.0), (0.13, 0.16, 0.13), 380, "#FFFFFF", size=1.18)
    b.tube((-0.24, 1.48, 0.0), (-0.58, 1.38, 0.18), 0.06, 0.04, 190, "#FFFBEB")
    b.tube((0.24, 1.48, 0.0), (0.58, 1.38, 0.18), 0.06, 0.04, 190, "#FFFBEB")
    _add_wings(b, 1.44, 0.76, 0.70, "#FFFFFF", "#F59E0B", 440)
    xyz, rgb, sz = b.build()
    store.save_element(
        element_id="luminary_base_deity",
        xyz=xyz, rgb=rgb, size=sz,
        category="character_part",
        default_motion="levitate_orbit",
        pivot="bottom_center",
        description="诺斯替发光体共享基础骨架（供四发光体及未来发光神明变体复用）",
        tags=["gnostic", "pleroma_deities", "base_template", "reusable"],
        author="vibe_v7_3_optimizer",
        compact=True,
        rebuild_index=False,
    )

    # 2. Four tiny unique accessory addons (~300-450 pts each => ~3 KB each!)
    # Harmozel addon: solar halo + crystal scepter
    b1 = PointCloudBuilder(seed=9101)
    b1.torus((0.0, 1.76, -0.16), 0.44, 0.022, 220, "#FDE047", axis="z", size=1.25)
    b1.tube((0.58, 0.20, 0.18), (0.58, 2.12, 0.18), 0.022, 0.018, 180, "#FDE047", size=1.2)
    x1, r1, s1 = b1.build()
    store.save_element("addon_harmozel_scepter", x1, r1, category="symbol", default_motion="static", pivot="bottom_center", description="哈莫泽尔太阳光环与权杖配件", tags=["addon", "gnostic"], compact=True, rebuild_index=False)

    # Oroiael addon: dual tilted astrolabe rings
    b2 = PointCloudBuilder(seed=9102)
    _add_tilted_ring(b2, (0.0, 1.68, -0.16), 0.52, 0.022, 220, "#7DD3FC", 35, 25, 0, size=1.2)
    _add_tilted_ring(b2, (0.0, 1.68, -0.16), 0.52, 0.022, 220, "#E0F2FE", -35, 25, 0, size=1.2)
    x2, r2, s2 = b2.build()
    store.save_element("addon_oroiael_astrolabe", x2, r2, category="symbol", default_motion="static", pivot="bottom_center", description="奥罗伊艾尔双星盘光环配件", tags=["addon", "gnostic"], compact=True, rebuild_index=False)

    # Daveithai addon: glowing Seth seed orb + halo
    b3 = PointCloudBuilder(seed=9103)
    b3.ellipsoid((0.0, 1.15, 0.24), (0.14, 0.14, 0.14), 190, "#FFFFFF", size=1.35)
    b3.torus((0.0, 1.76, -0.16), 0.42, 0.02, 200, "#6EE7B7", axis="z", size=1.2)
    x3, r3, s3 = b3.build()
    store.save_element("addon_daveithai_seed", x3, r3, category="symbol", default_motion="static", pivot="bottom_center", description="达维泰塞特光种与光环配件", tags=["addon", "gnostic"], compact=True, rebuild_index=False)

    # Eleleth addon: border halo + Sophia wisdom star
    b4 = PointCloudBuilder(seed=9104)
    b4.torus((0.0, 1.76, -0.16), 0.48, 0.024, 200, "#FDE68A", axis="z", size=1.25)
    b4.ellipsoid((0.0, 2.26, 0.0), (0.10, 0.10, 0.10), 130, "#FEF08A", size=1.4)
    x4, r4, s4 = b4.build()
    store.save_element("addon_eleleth_star", x4, r4, category="symbol", default_motion="static", pivot="bottom_center", description="埃莱莱斯智慧之星与光环配件", tags=["addon", "gnostic"], compact=True, rebuild_index=False)

    # 3. Convert the 4 Luminaries into zero-.npz parametric variants!
    variants = [
        ("luminary_harmozel", "圆满界太一与诺斯替发光体：第一发光体·哈莫泽尔 (Luminary Harmozel)", None, "addon_harmozel_scepter", [0.0, 0.0, 0.0]),
        ("luminary_oroiael", "圆满界太一与诺斯替发光体：第二发光体·奥罗伊艾尔 (Luminary Oroiael)", {"pairs": [["#F59E0B", "#0284C7"], ["#FFFBEB", "#E0F2FE"]], "preserve_white": True}, "addon_oroiael_astrolabe", [0.0, 1.05, 0.0]),
        ("luminary_daveithai", "圆满界太一与诺斯替发光体：第三发光体·达维泰 (Luminary Daveithai)", {"pairs": [["#F59E0B", "#059669"], ["#FFFBEB", "#ECFDF5"]], "preserve_white": True}, "addon_daveithai_seed", [0.0, 0.92, 0.0]),
        ("luminary_eleleth", "圆满界太一与诺斯替发光体：第四发光体·埃莱莱斯 (Luminary Eleleth)", {"pairs": [["#F59E0B", "#7C3AED"], ["#FFFBEB", "#FDE68A"]], "preserve_white": True}, "addon_eleleth_star", [0.0, 1.24, 0.0]),
    ]
    for vid, desc, remap, addon_id, ad_off in variants:
        store.save_variant(
            element_id=vid,
            variant_of="luminary_base_deity",
            category="character_part",
            default_motion="levitate_orbit",
            pivot="bottom_center",
            description=desc,
            tags=["gnostic", "pleroma_deities", "variant_reuse", vid],
            palette_remap=remap,
            addons=[{"element_id": addon_id, "offset": ad_off, "scale": 1.0}],
            author="vibe_v7_3_optimizer",
            rebuild_index=False,
        )
    print("[optimize] Refactored 4 Pleroma Luminaries to variant_of='luminary_base_deity' (zero duplicate .npz!)")


def quantize_all_npz(store: ElementAssetStore):
    """Re-encode all legacy float32 .npz files in assets/elements/ to compact q16_u8."""
    before_bytes = 0
    after_bytes = 0
    converted = 0

    for mp in sorted(store.store_dir.glob("*.meta.json")):
        meta = json.loads(mp.read_text(encoding="utf-8"))
        eid = meta["element_id"]
        if meta.get("variant_of"):
            continue
        npz_p = store._npz_path(eid)
        if not npz_p.exists():
            continue
        before_bytes += npz_p.stat().st_size
        data = np.load(npz_p)
        if "xyz_q" in data:
            after_bytes += npz_p.stat().st_size
            continue

        xyz = data["xyz"].astype(np.float32)
        rgb = np.clip(data["rgb"].astype(np.float32), 0.0, 1.0)
        size = data["size"].astype(np.float32)

        store.save_element(
            element_id=eid,
            xyz=xyz,
            rgb=rgb,
            size=size,
            category=meta.get("category", "prop"),
            model_type=meta.get("model_type", "point_cloud"),
            default_motion=meta.get("default_motion", "static"),
            description=meta.get("description", ""),
            tags=meta.get("tags", []),
            pivot=meta.get("pivot", "bottom_center"),
            author=meta.get("author", "engine"),
            version=meta.get("version", "1.0.0"),
            compact=True,
            rebuild_index=False,
        )
        after_bytes += npz_p.stat().st_size
        converted += 1

    store._rebuild_index()
    print(f"[optimize] Quantized {converted} .npz elements: {before_bytes/1024:.1f} KB -> {after_bytes/1024:.1f} KB (saved {(before_bytes - after_bytes)/1024:.1f} KB)")


def verify_all(store: ElementAssetStore):
    elems = store.list_elements()
    variants = 0
    for e in elems:
        eid = e["element_id"]
        loaded = store.load_element(eid)
        assert loaded["xyz"].ndim == 2 and loaded["xyz"].shape[1] == 3 and len(loaded["xyz"]) > 0
        assert loaded["rgb"].shape == loaded["xyz"].shape
        if e.get("variant_of"):
            variants += 1
    print(f"[verify] All {len(elems)} elements loaded cleanly ({variants} parametric variants, {len(elems)-variants} compact geometry files)!")


def main():
    store = ElementAssetStore()
    refactor_pleroma_luminaries(store)
    quantize_all_npz(store)
    verify_all(store)


if __name__ == "__main__":
    main()
