"""Demo 01: Unified 3D & 2D Render Showcase (PBR Mesh + HD Voxel + PointCloud + 2D Wargame)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.compat import V6AssetAdapter
from engine.core import (
    CameraComponent,
    MeshComponent,
    Sprite2DComponent,
    Transform2D,
    Transform3D,
    World,
    sync_transform_hierarchy,
)
from engine.paths import DATA_DIR, OUT_DIR
from engine.render.backend import create_render_backend
from engine.render.lighting import (
    spawn_directional_light,
    spawn_hemisphere_light,
    spawn_point_light,
)
from engine.render.pipeline import RenderPipeline


def build_showcase_world() -> World:
    world = World()
    adapter = V6AssetAdapter()

    cam_id = world.create_entity(name="MainCamera", tag="camera")
    world.add_component(cam_id, Transform3D(position=(0.0, 1.35, 3.8)))
    world.add_component(cam_id, CameraComponent(fov_deg=48.0, is_main=True))

    spawn_directional_light(world, direction=(-0.4, -0.8, -0.35), intensity=1.35, cast_shadow=True)
    spawn_hemisphere_light(world, intensity=0.55)
    spawn_point_light(world, name="SacredFlameLight", position=(0.0, 1.3, 0.0), color=(1.0, 0.6, 0.14), intensity=3.2, radius=8.0, flicker=True)

    # 1. PBR Floor Plane
    floor_id = world.create_entity(name="TempleFloor")
    world.add_component(floor_id, Transform3D(position=(0.0, 0.0, 0.0)))
    world.add_component(floor_id, MeshComponent(mesh_type="plane", albedo=(0.14, 0.17, 0.22, 1.0), roughness=0.75))

    # 2. PBR Sphere Pillar Accent
    orb_id = world.create_entity(name="GoldSphere")
    world.add_component(orb_id, Transform3D(position=(-1.6, 0.65, -0.4), scale=(0.45, 0.45, 0.45)))
    world.add_component(orb_id, MeshComponent(mesh_type="sphere", albedo=(0.95, 0.72, 0.22, 1.0), metallic=0.85, roughness=0.2))

    # 3. HD Watertight Voxel Altar
    adapter.spawn_element(world, "hd_sacred_fire_altar_voxel", position=(0.0, 0.0, 0.0))

    # 4. Feathered Luminous Point Cloud Halo
    adapter.spawn_element(world, "ahura_mazda_sun_core", position=(1.65, 1.05, -0.3), scale=0.65)

    # 5. 2D Wargame Minimap inset (bottom-right)
    wg_data = json.loads((DATA_DIR / "wargame_demo.json").read_text(encoding="utf-8"))
    wg_cfg = wg_data["scenes"][0]["visual_params"]["wargame"]
    mini_id = world.create_entity(name="WargameInset")
    world.add_component(mini_id, Transform2D(position=(920.0, 470.0), scale=(0.26, 0.26), z_index=20))
    world.add_component(mini_id, Sprite2DComponent(kind="wargame", width=1280.0, height=720.0, payload=wg_cfg))

    sync_transform_hierarchy(world)
    return world


def run_showcase(backend_mode: str = "auto", headless: bool = True, output_png: Optional[Path] = None, style_id: str = "epic_sacred_cosmos") -> np.ndarray:
    backend = create_render_backend(backend=backend_mode, width=1280, height=720, headless=headless, title="Demo 01 - Render Showcase")
    pipeline = RenderPipeline(backend)
    world = build_showcase_world()

    try:
        pipeline.render_world(world, style_id=style_id, t_sec=1.2, impact=0.4, beat_f=4.0)
        rgba = backend.end_frame_to_rgba()
        if output_png is not None:
            output_png.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(rgba, mode="RGBA").save(output_png)
        return rgba
    finally:
        backend.release()


def main() -> None:
    parser = argparse.ArgumentParser(description="Demo 01: Unified 3D/2D Render Showcase")
    parser.add_argument("--backend", default="auto", choices=["auto", "gpu", "software"])
    parser.add_argument("--style", default="epic_sacred_cosmos")
    parser.add_argument("--headless", action="store_true", default=True)
    parser.add_argument("--output", default=str(OUT_DIR / "demo_01_showcase.png"))
    args = parser.parse_args()
    rgba = run_showcase(backend_mode=args.backend, headless=args.headless, output_png=Path(args.output), style_id=args.style)
    print(f"[demo_01] rendered {rgba.shape} via backend={args.backend} -> {args.output}")


if __name__ == "__main__":
    main()
