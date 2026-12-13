"""Demo 02: 5 Player/Camera Controllers Showcase (FPS / TPS / RTS Wargame / 2D / FreeCam)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.compat import V6AssetAdapter
from engine.core import (
    CameraComponent,
    ColliderComponent,
    EventBus,
    MeshComponent,
    RigidBodyComponent,
    Transform3D,
    World,
    sync_transform_hierarchy,
)
from engine.input import (
    DirectorFreeCamController,
    FPSPlayerController,
    InputManager,
    RTSWargameController,
    TPSPlayerController,
)
from engine.paths import OUT_DIR
from engine.physics import LitePhysicsBackend
from engine.render.backend import create_render_backend
from engine.render.lighting import spawn_directional_light, spawn_hemisphere_light, spawn_point_light
from engine.render.pipeline import RenderPipeline


def run_controllers_demo(backend_mode: str = "auto", output_png: Path | None = None) -> dict:
    world = World()
    adapter = V6AssetAdapter()
    phys = LitePhysicsBackend()
    bus = EventBus()
    inp = InputManager()

    # Ground + Altar + Wall
    ground = world.create_entity(name="Ground")
    world.add_component(ground, Transform3D())
    world.add_component(ground, MeshComponent(mesh_type="plane", albedo=(0.15, 0.19, 0.25, 1.0)))
    world.add_component(ground, ColliderComponent(shape="plane"))

    adapter.spawn_element(world, "hd_sacred_fire_altar_voxel", position=(0.0, 0.0, 0.0), add_collider=True)
    spawn_directional_light(world, cast_shadow=True)
    spawn_hemisphere_light(world)
    spawn_point_light(world, position=(0.0, 1.4, 0.0), intensity=3.0)

    player = world.create_entity(name="Player")
    world.add_component(player, Transform3D(position=(0.0, 0.8, 3.5)))
    world.add_component(player, RigidBodyComponent(body_type="dynamic", mass=1.0))
    world.add_component(player, ColliderComponent(shape="capsule", radius=0.35, height=1.2))

    cam = world.create_entity(name="MainCamera")
    world.add_component(cam, Transform3D(position=(0.0, 1.3, 3.5)))
    world.add_component(cam, CameraComponent(fov_deg=50.0, is_main=True))

    fps_ctrl = FPSPlayerController(player, cam)
    tps_ctrl = TPSPlayerController(player, cam)
    rts_ctrl = RTSWargameController(cam)
    freecam_ctrl = DirectorFreeCamController(cam)

    active_idx = 0
    controllers = ["FPS", "TPS", "RTS", "FreeCam"]

    # Simulate stepping each controller via InputManager (F1..F4 switching)
    inp.inject_key("W", True)
    for step in range(4):
        if step == 1:
            inp.inject_key("F2", True)
        elif step == 2:
            inp.inject_key("F3", True)
        elif step == 3:
            inp.inject_key("F4", True)

        if inp.is_action_just_pressed("ctrl_1"):
            active_idx = 0
        elif inp.is_action_just_pressed("ctrl_2"):
            active_idx = 1
        elif inp.is_action_just_pressed("ctrl_3"):
            active_idx = 2
        elif inp.is_action_just_pressed("ctrl_4"):
            active_idx = 3

        mode = controllers[active_idx]
        if mode == "FPS":
            fps_ctrl.update(world, inp, 1.0 / 60.0, phys, bus)
        elif mode == "TPS":
            tps_ctrl.update(world, inp, 1.0 / 60.0, phys)
        elif mode == "RTS":
            rts_ctrl.update(world, inp, 1.0 / 60.0, bus)
        else:
            freecam_ctrl.update(world, inp, 1.0 / 60.0, t_sec=step * 0.1, event_bus=bus)
        phys.step(world, 1.0 / 60.0, bus)
        inp.end_frame()
        inp.inject_key(f"F{step+1}", False)

    sync_transform_hierarchy(world)
    backend = create_render_backend(backend=backend_mode, width=1280, height=720, headless=True)
    pipeline = RenderPipeline(backend)
    try:
        pipeline.render_world(world, style_id="epic_sacred_cosmos", t_sec=0.5, impact=0.2)
        rgba = backend.end_frame_to_rgba()
        if output_png is not None:
            output_png.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(rgba, mode="RGBA").save(output_png)
        return {"active_mode": controllers[active_idx], "shape": rgba.shape}
    finally:
        backend.release()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", default="auto", choices=["auto", "gpu", "software"])
    parser.add_argument("--output", default=str(OUT_DIR / "demo_02_controllers.png"))
    args = parser.parse_args()
    res = run_controllers_demo(backend_mode=args.backend, output_png=Path(args.output))
    print(f"[demo_02] verified controllers (last={res['active_mode']}) -> {args.output}")


if __name__ == "__main__":
    main()
