#!/usr/bin/env python3
"""
Vibe Beat-Sync Engine — Unified 3D Model Builder & Multi-Format Exporter CLI.

Creates and exports BOTH Point-Cloud models (soft feathered glowing orbs) AND
Voxel models (shaded 3D cubes) from:
  - Built-in procedural presets (8 point-cloud presets / 38 voxel presets)
  - Chinese script text (auto-inferred preset)
  - Any user-uploaded image (Image-to-3D Point Cloud or Image-to-3D Voxel Relief)

Outputs all 3 requested formats:
  1. .html      — 100% offline interactive WebGL 3D inspector
  2. .obj+.mtl  — Blender-ready Wavefront 3D mesh + materials
  3. exe_kit/   — Windows one-click PyInstaller .EXE build kit
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pointcloud.image_reconstruct import image_to_pointcloud
from pointcloud.procedural import AVAILABLE_PRESETS as PC_PRESETS, generate_procedural_cloud, infer_preset_from_script
from voxel.models import VOXEL_MODEL_CATALOG, build_voxel_model
from voxel.image_voxelize import image_to_voxels
from exporter.obj_exporter import export_pointcloud_obj, export_voxel_obj
from exporter.html_viewer import export_interactive_html
from exporter.exe_builder import export_windows_exe_kit


def build_and_export(
    kind: str,
    out_dir: str,
    preset: str = "",
    image_path: str = "",
    script_text: str = "",
    title: str = "",
    slug: str = "",
    accent: str = "#F59E0B",
    num_points: int = 16000,
    max_voxels: int = 2800,
    voxel_res: int = 44,
    obj_mode: str = "sparks",
    formats: tuple = ("html", "obj", "exe"),
    seed: int = 42,
) -> dict:
    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    kind = kind.lower().strip()

    if kind == "pointcloud":
        if image_path:
            data = image_to_pointcloud(image_path, num_points=num_points, seed=seed)
            base_slug = slug or f"{Path(image_path).stem}_pointcloud"
            disp_title = title or f"{Path(image_path).stem} · 虚化发光点云"
        else:
            p_name = preset or infer_preset_from_script(script_text, "", "")
            data = generate_procedural_cloud(preset=p_name, num_points=num_points, accent_hex=accent, seed=seed)
            base_slug = slug or f"{p_name}_pointcloud"
            disp_title = title or f"{p_name} · 虚化发光点云"
    elif kind == "voxel":
        if image_path:
            data = image_to_voxels(image_path, grid_res=voxel_res, max_voxels=max_voxels, seed=seed)
            base_slug = slug or f"{Path(image_path).stem}_voxel"
            disp_title = title or f"{Path(image_path).stem} · 3D 体素雕塑"
        else:
            v_name = preset or "voxel_faravahar_full"
            data = build_voxel_model(v_name, accent_hex=accent, seed=seed, max_voxels=max_voxels)
            base_slug = slug or f"{v_name}"
            disp_title = title or f"{v_name} · 3D 体素雕塑"
    else:
        raise ValueError(f"Unsupported kind: {kind!r}. Choose 'pointcloud' or 'voxel'.")

    results = {"kind": kind, "slug": base_slug, "title": disp_title, "outputs": {}}

    html_path = out_p / f"{base_slug}_viewer.html"
    if "html" in formats or "exe" in formats:
        results["outputs"]["html"] = export_interactive_html(
            data,
            str(html_path),
            kind=kind,
            title=disp_title,
            slug=base_slug,
            max_points=num_points,
            seed=seed,
        )

    if "obj" in formats:
        obj_path = out_p / f"{base_slug}_blender.obj"
        if kind == "voxel":
            results["outputs"]["obj"] = export_voxel_obj(
                data, str(obj_path), model_name=base_slug
            )
        else:
            results["outputs"]["obj"] = export_pointcloud_obj(
                data, str(obj_path), model_name=base_slug, mode=obj_mode, seed=seed
            )

    if "exe" in formats:
        kit_dir = out_p / f"{base_slug}_windows_exe_kit"
        results["outputs"]["exe_kit"] = export_windows_exe_kit(
            str(html_path),
            str(kit_dir),
            exe_name=f"{base_slug}_viewer",
            window_title=disp_title,
        )

    return results


def main():
    ap = argparse.ArgumentParser(description="Build & export interactive 3D Point-Cloud / Voxel models (HTML + Blender OBJ + Windows EXE kit)")
    ap.add_argument("--kind", choices=["pointcloud", "voxel"], required=True, help="Model type: pointcloud or voxel")
    ap.add_argument("--preset", default="", help="Preset name (e.g. sacred_flame, faravahar_3d, voxel_faravahar_full)")
    ap.add_argument("--image", default="", help="Optional input image path for Image-to-3D reconstruction")
    ap.add_argument("--script", default="", help="Optional Chinese script text to auto-select a pointcloud preset")
    ap.add_argument("--title", default="", help="Display title inside the interactive viewer")
    ap.add_argument("--slug", default="", help="Output filename prefix")
    ap.add_argument("--accent", default="#F59E0B", help="Accent hex color")
    ap.add_argument("--points", type=int, default=16000, help="Point cloud point count")
    ap.add_argument("--max-voxels", type=int, default=2800, help="Max voxel count")
    ap.add_argument("--voxel-res", type=int, default=44, help="Image-to-voxel grid resolution")
    ap.add_argument("--obj-mode", choices=["sparks", "vertices"], default="sparks", help="Point cloud OBJ mode for Blender")
    ap.add_argument("--formats", default="html,obj,exe", help="Comma-separated formats: html,obj,exe")
    ap.add_argument("--out-dir", required=True, help="Output directory")
    ap.add_argument("--list-presets", action="store_true", help="List available presets and exit")
    args = ap.parse_args()

    if args.list_presets:
        print("Point-Cloud presets:", ", ".join(PC_PRESETS))
        print("Voxel presets:", ", ".join(sorted(VOXEL_MODEL_CATALOG.keys())))
        return

    fmts = tuple(f.strip().lower() for f in args.formats.split(",") if f.strip())
    res = build_and_export(
        kind=args.kind,
        out_dir=args.out_dir,
        preset=args.preset,
        image_path=args.image,
        script_text=args.script,
        title=args.title,
        slug=args.slug,
        accent=args.accent,
        num_points=args.points,
        max_voxels=args.max_voxels,
        voxel_res=args.voxel_res,
        obj_mode=args.obj_mode,
        formats=fmts,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
