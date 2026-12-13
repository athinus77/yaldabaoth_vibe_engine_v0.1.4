"""
Demo 04: Dual-Mode Sacred Fire Temple (Playable 3D Game + Deterministic 24fps Beat Video).

Features:
  - Playable 3D temple with HD Voxel Sacred Fire Altar, Persian columns, PBR floor, and luminous halo
  - Interactive trigger zone ("按 E 点燃圣火") lighting up PointLight, ParticleEmitter, & 3D spatial audio
  - Style SDK dropdown & 1~5 hotkeys, F9 real-time MP4 recording, F12 DevInspector
  - Supports `--mode video` for deterministic 24fps beat-synced MP4 output
  - Exports reusable `.vgame.json` IR for Phase 7 Web/Windows/Linux publishing
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.app import EngineApp
from engine.compat import V6AssetAdapter
from engine.core import (
    AudioListenerComponent,
    AudioSource3DComponent,
    CameraComponent,
    ColliderComponent,
    DEFAULT_PREFABS,
    LightComponent,
    MeshComponent,
    RigidBodyComponent,
    RuntimeMode,
    Transform3D,
    World,
    sync_transform_hierarchy,
)
from engine.input import FPSPlayerController
from engine.paths import OUT_DIR
from engine.physics import ParticleEmitterComponent
from engine.render.lighting import spawn_directional_light, spawn_hemisphere_light
from engine.scripting import Behavior, BehaviorComponent, StateMachine
from engine.video import VideoCapturePipeline


class SacredFlameBehavior(Behavior):
    """Pulses flame light intensity on every musical beat."""

    def __init__(self, initial_lit: bool = False) -> None:
        super().__init__()
        self.lit = initial_lit
        self.pulse = 0.0

    def ignite(self) -> None:
        self.lit = True
        self.pulse = 1.0

    def on_beat(self, beat_idx: int, impact: float) -> None:
        if self.lit:
            self.pulse = max(self.pulse, impact)

    def on_update(self, dt: float) -> None:
        if self.world is None or self.entity_id is None:
            return
        lc = self.world.get_component(self.entity_id, LightComponent)
        if lc is not None:
            self.pulse = max(0.0, self.pulse - dt * 1.8)
            lc.intensity = (3.4 + self.pulse * 1.6) if self.lit else 0.15


def build_sacred_temple_world(start_lit: bool = False) -> tuple[World, dict]:
    world = World()
    adapter = V6AssetAdapter()

    spawn_directional_light(world, direction=(-0.45, -0.85, -0.35), intensity=1.15, cast_shadow=True)
    spawn_hemisphere_light(world, intensity=0.48)

    floor = world.create_entity(name="TempleFloor", tag="terrain")
    world.add_component(floor, Transform3D(position=(0.0, 0.0, 0.0)))
    world.add_component(floor, MeshComponent(mesh_type="plane", albedo=(0.14, 0.16, 0.22, 1.0), roughness=0.78))
    world.add_component(floor, ColliderComponent(shape="plane", normal=(0.0, 1.0, 0.0)))
    world.add_component(floor, RigidBodyComponent(body_type="static"))

    # Sacred Fire Altar prefab (voxel mesh + voxel collider + light + trigger zone)
    altar_id = DEFAULT_PREFABS.spawn("sacred_fire_altar", world, position=(0.0, 0.0, 0.0), lit=start_lit)
    flame_light_id = world.find_by_name("SacredAltarLight")
    flame_beh = SacredFlameBehavior(initial_lit=start_lit)
    if flame_light_id is not None:
        bc = BehaviorComponent()
        bc.add(flame_beh)
        world.add_component(flame_light_id, bc)
        world.add_component(flame_light_id, AudioSource3DComponent(clip_id="fire_crackle", bus="SFX", volume=0.9, min_dist=1.2, max_dist=14.0, loop=True, playing=start_lit))
        world.add_component(flame_light_id, ParticleEmitterComponent(rate=28.0 if start_lit else 2.0, beat_burst=16, ground_y=0.0))

    # 4 surrounding Persian pillars
    for idx, (px, pz) in enumerate(((-2.2, -2.2), (2.2, -2.2), (-2.2, 2.2), (2.2, 2.2))):
        adapter.spawn_element(world, "persepolis_column_hdvox", position=(px, 0.0, pz), add_collider=True)

    # Overhead Ahura Mazda luminous point-cloud halo
    adapter.spawn_element(world, "ahura_mazda_sun_core", position=(0.0, 2.8, -1.5), scale=0.75)

    # Player & FPS Camera
    player_id = world.create_entity(name="Player", tag="player")
    world.add_component(player_id, Transform3D(position=(0.0, 0.9, 3.6)))
    world.add_component(player_id, RigidBodyComponent(body_type="dynamic", mass=1.0))
    world.add_component(player_id, ColliderComponent(shape="capsule", radius=0.35, height=1.3))
    world.add_component(player_id, CameraComponent(fov_deg=52.0, is_main=True))
    world.add_component(player_id, AudioListenerComponent(active=True))

    sync_transform_hierarchy(world)
    return world, {
        "altar_id": altar_id,
        "flame_light_id": flame_light_id,
        "flame_beh": flame_beh,
        "player_id": player_id,
    }


def build_sacred_temple_vgame_ir() -> dict:
    """Create platform-agnostic .vgame.json Game IR for Phase 7 cross-platform export."""
    return {
        "schema_version": "7.0",
        "title": "Sacred Fire Temple 3D (圣火神殿)",
        "style_id": "epic_sacred_cosmos",
        "controller": "FPS",
        "bpm": 80.0,
        "player": {"position": [0.0, 0.9, 3.8], "speed": 4.2, "jump_speed": 5.2},
        "lights": {
            "directional": {"direction": [-0.45, -0.85, -0.35], "color": [1.0, 0.95, 0.88], "intensity": 1.15},
            "point": [{"id": "sacred_flame", "position": [0.0, 1.35, 0.0], "color": [1.0, 0.6, 0.14], "intensity": 3.5, "radius": 9.0, "flicker": True}],
        },
        "entities": [
            {"id": "altar", "element_id": "hd_sacred_fire_altar_voxel", "kind": "voxel", "position": [0.0, 0.0, 0.0], "collider": True, "interact_prompt": "按 E 点燃圣火"},
            {"id": "pillar_nw", "element_id": "persepolis_column_hdvox", "kind": "voxel", "position": [-2.2, 0.0, -2.2], "collider": True},
            {"id": "pillar_ne", "element_id": "persepolis_column_hdvox", "kind": "voxel", "position": [2.2, 0.0, -2.2], "collider": True},
            {"id": "pillar_sw", "element_id": "persepolis_column_hdvox", "kind": "voxel", "position": [-2.2, 0.0, 2.2], "collider": True},
            {"id": "pillar_se", "element_id": "persepolis_column_hdvox", "kind": "voxel", "position": [2.2, 0.0, 2.2], "collider": True},
            {"id": "sun_halo", "element_id": "ahura_mazda_sun_core", "kind": "point_cloud", "position": [0.0, 2.8, -1.5], "scale": 0.75},
        ],
        "ui": {
            "title": "圣火神殿 · Sacred Fire Temple",
            "buttons": [
                {"id": "btn_ignite", "label": "点燃圣火 (E)", "action": "ignite_altar"},
                {"id": "btn_style", "label": "切换风格", "action": "cycle_style"},
            ],
            "dialogue": {"speaker": "祭司", "text": "走近圣火祭坛，按下 E 键点燃永恒之火！"},
        },
    }


def run_demo_04(
    mode: str = "game",
    backend_mode: str = "auto",
    frames: int = 24,
    output_mp4: Path | None = None,
    headless: bool = True,
) -> dict:
    world, refs = build_sacred_temple_world(start_lit=(mode == "video"))
    rt_mode = RuntimeMode.OFFLINE_VIDEO if mode == "video" else RuntimeMode.REALTIME_GAME
    app = EngineApp(
        world,
        mode=rt_mode,
        fps=24,
        bpm=80.0,
        style_id="epic_sacred_cosmos",
        backend_mode=backend_mode,
        headless=headless,
        title="Demo 04 - Sacred Fire Temple",
    )

    fsm = StateMachine("PLAYING")
    fsm.add_state("PLAYING")
    fsm.add_state("LIT_TEMPLE")
    fsm.add_transition("PLAYING", "ignite", "LIT_TEMPLE")

    fps_ctrl = FPSPlayerController(refs["player_id"])

    def _on_trigger_enter(ev):
        if ev.get("tag") == "altar_zone":
            app.hud.game_hud.set_interact_prompt("按 E 点燃圣火")

    def _on_interact(ev):
        refs["flame_beh"].ignite()
        fsm.trigger("ignite")
        fl_id = refs["flame_light_id"]
        if fl_id is not None:
            em = world.get_component(fl_id, ParticleEmitterComponent)
            if em is not None:
                em.rate = 32.0
                em.spawn_burst(world.get_component(fl_id, Transform3D).get_world_position(world), 24)

    app.event_bus.subscribe("on_trigger_enter", _on_trigger_enter)
    app.event_bus.subscribe("player_interact", _on_interact)

    def _tick(dt: float, elapsed: float) -> None:
        fps_ctrl.update(world, app.input, dt, app.physics, app.event_bus)
        if mode == "video":
            # Gentle cinematic camera orbit in offline video mode
            import math
            ptr = world.get_component(refs["player_id"], Transform3D)
            if ptr is not None:
                ang = elapsed * 0.45
                ptr.set_position(math.sin(ang) * 3.8, 1.35, math.cos(ang) * 3.8, world=world)
                fps_ctrl.yaw_deg = math.degrees(ang)
                fps_ctrl.pitch_deg = -10.0

    app.on_frame_hook = _tick

    if mode == "video" and output_mp4 is not None:
        app.toggle_recording(output_mp4)

    app.run(max_frames=frames)
    return {
        "mode": mode,
        "frames": frames,
        "fsm_state": fsm.current_state,
        "lit": refs["flame_beh"].lit,
        "audio_mix": dict(app.audio.source_mix_state),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Demo 04: Sacred Fire Temple Playable & Video")
    parser.add_argument("--mode", default="video", choices=["game", "video"])
    parser.add_argument("--backend", default="auto", choices=["auto", "gpu", "software"])
    parser.add_argument("--frames", type=int, default=24)
    parser.add_argument("--output", default=str(OUT_DIR / "demo_04_sacred_temple.mp4"))
    parser.add_argument("--export-vgame", default=None, help="Optional path to write sacred_temple.vgame.json")
    parser.add_argument("--windowed", action="store_true")
    args = parser.parse_args()

    if args.export_vgame:
        p = Path(args.export_vgame)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(build_sacred_temple_vgame_ir(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[demo_04] wrote Game IR -> {p}")

    res = run_demo_04(
        mode=args.mode,
        backend_mode=args.backend,
        frames=args.frames,
        output_mp4=Path(args.output),
        headless=(not args.windowed),
    )
    print(f"[demo_04] finished: {res}")


if __name__ == "__main__":
    main()
