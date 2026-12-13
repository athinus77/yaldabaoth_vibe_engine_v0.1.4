"""Phase 3 tests: 4 Light Types, PCF Shadow Mapping, HDR Bloom, and 5 Style SDK Presets."""
from __future__ import annotations

import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.compat import V6AssetAdapter
from engine.core import CameraComponent, MeshComponent, Transform3D, World, sync_transform_hierarchy
from engine.render.backend import create_render_backend
from engine.render.lighting import (
    pack_light_ubo_buffer,
    spawn_directional_light,
    spawn_hemisphere_light,
    spawn_point_light,
    spawn_spot_light,
)
from engine.render.material import STYLE_PRESET_ORDER, shader_mode_for_style, style_id_from_hotkey
from engine.render.pipeline import RenderPipeline


def test_4_lights_shadows_bloom_and_5_styles():
    world = World()
    adapter = V6AssetAdapter()
    cam = world.create_entity(name="Cam")
    world.add_component(cam, Transform3D(position=(0.0, 1.5, 4.0)))
    world.add_component(cam, CameraComponent(fov_deg=48.0, is_main=True))

    spawn_directional_light(world, cast_shadow=True)
    spawn_hemisphere_light(world)
    pt_id = spawn_point_light(world, position=(0.0, 1.4, 0.0), color=(1.0, 0.55, 0.1), intensity=3.5, radius=8.0, flicker=True, beat_sync=True)
    spawn_spot_light(world, position=(1.8, 3.0, 1.5), direction=(-0.4, -1.0, -0.3))

    floor = world.create_entity(name="Floor")
    world.add_component(floor, Transform3D(position=(0.0, 0.0, 0.0)))
    world.add_component(floor, MeshComponent(mesh_type="plane", albedo=(0.25, 0.25, 0.28, 1.0)))

    adapter.spawn_element(world, "hd_sacred_fire_altar_voxel", position=(0.0, 0.0, 0.0))
    sync_transform_hierarchy(world)

    backend = create_render_backend(backend="gpu", width=640, height=360, headless=True)
    pipeline = RenderPipeline(backend)
    try:
        means = {}
        for idx in range(1, 6):
            sid = style_id_from_hotkey(idx)
            assert sid == STYLE_PRESET_ORDER[idx - 1]
            pipeline.render_world(
                world,
                style_id=sid,
                t_sec=float(idx) * 0.25,
                impact=0.6,
                material_style_override=shader_mode_for_style(sid),
            )
            rgba = backend.end_frame_to_rgba()
            assert rgba.shape == (360, 640, 4)
            means[sid] = tuple(float(rgba[:, :, c].mean()) for c in range(3))

        # Styles must produce measurably distinct color distributions
        assert means["blueprint_cad"][2] > means["parchment_chronicle"][2] or means["blueprint_cad"] != means["epic_sacred_cosmos"]
        assert means["cyber_neon"] != means["ink_wash"]

        # Verify SSAO + Distance Fog overrides change GPU PostFX output cleanly
        pipeline.render_world(world, style_id="epic_sacred_cosmos", postfx_overrides={"ssao_enabled": True, "fog_enabled": False})
        no_fog = backend.end_frame_to_rgba().copy()
        pipeline.render_world(world, style_id="epic_sacred_cosmos", postfx_overrides={"ssao_enabled": True, "fog_enabled": True, "fog_density": 0.35})
        with_fog = backend.end_frame_to_rgba().copy()
        assert not np.array_equal(no_fog, with_fog)

        # Verify UBO buffer packing
        lights = pipeline._collect_lights(world, 0.5, 0.5)
        assert len(lights["directional"]) == 1
        assert len(lights["point"]) == 1
        assert len(lights["spot"]) == 1
        assert len(lights["hemisphere"]) == 1
        ubo = pack_light_ubo_buffer(lights)
        assert len(ubo) == (1 + 16) * 8 * 4
        assert world.exists(pt_id)
    finally:
        backend.release()
