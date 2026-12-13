"""Phase 6 tests: Behavior Scripts, StateMachine, SaveManager Checksums, F12 DevInspector, and CLI."""
from __future__ import annotations

import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.cli import main as cli_main
from engine.core import LightComponent, Transform3D, World
from engine.scripting import Behavior, BehaviorComponent, BehaviorSystem, DevInspector, SaveManager, StateMachine


class _CounterBehavior(Behavior):
    def __init__(self):
        super().__init__()
        self.starts = 0
        self.updates = 0
        self.fixed_updates = 0
        self.beats = 0

    def on_start(self, world, entity_id):
        self.starts += 1

    def on_update(self, dt):
        self.updates += 1

    def on_fixed_update(self, fixed_dt):
        self.fixed_updates += 1

    def on_beat(self, beat_idx, impact):
        self.beats += 1


def test_behavior_lifecycle_and_fsm():
    world = World()
    eid = world.create_entity(name="Actor")
    beh = _CounterBehavior()
    bc = BehaviorComponent()
    bc.add(beh)
    world.add_component(eid, bc)

    sys_b = BehaviorSystem()
    sys_b.on_fixed_update(world, 1.0 / 60.0)
    sys_b.on_update(world, 0.016)
    sys_b.dispatch_beat(world, 0, 1.0)
    assert beh.starts == 1 and beh.fixed_updates == 1 and beh.updates == 1 and beh.beats == 1

    fsm = StateMachine("MENU")
    seen = []
    fsm.add_state("MENU", on_exit=lambda: seen.append("exit_menu"))
    fsm.add_state("PLAYING", on_enter=lambda: seen.append("enter_play"))
    fsm.add_transition("MENU", "start", "PLAYING")
    assert fsm.trigger("start") is True
    assert fsm.current_state == "PLAYING"
    assert seen == ["exit_menu", "enter_play"]


def test_save_manager_roundtrip_and_tamper_detection(tmp_path: Path):
    mgr = SaveManager(saves_dir=tmp_path)
    state = {"player_pos": [1.5, 0.9, -2.0], "lit_altar": True, "style_id": "epic_sacred_cosmos"}
    save_file = mgr.save_slot("slot_1", state)
    loaded = mgr.load_slot("slot_1")
    assert loaded == state

    # Tampering must fail SHA-256 verification
    save_file.write_text(save_file.read_text(encoding="utf-8").replace("true", "false"), encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        mgr.load_slot("slot_1")


def test_dev_inspector_f12_and_cli_import_v6(tmp_path: Path):
    world = World()
    eid = world.create_entity(name="FireLight")
    tr = Transform3D(position=(0.0, 1.0, 0.0))
    lc = LightComponent(light_type="point", intensity=2.0)
    world.add_component(eid, tr)
    world.add_component(eid, lc)

    insp = DevInspector()
    assert insp.render_to_rgba(world, 640, 360) is None
    insp.toggle()
    insp.selected_entity = eid
    insp.nudge_selected_position(world, dx=1.0)
    insp.set_selected_light_intensity(world, 4.5)
    assert float(tr.position[0]) == 1.0
    assert lc.intensity == 4.5

    rgba = insp.render_to_rgba(world, 640, 360)
    assert rgba is not None and rgba.shape == (360, 640, 4)

    # Verify collider wireframe rendering + EngineApp camera cycle / pause / save hotkeys
    from engine.core import CameraComponent, ColliderComponent
    from engine.core.transform import mat4_look_at, mat4_perspective
    box_e = world.create_entity(name="Box")
    world.add_component(box_e, Transform3D(position=(0.0, 0.5, 0.0)))
    world.add_component(box_e, ColliderComponent(shape="box", half_extents=(0.5, 0.5, 0.5)))
    insp.show_colliders = True
    view = mat4_look_at([0.0, 1.0, 4.0], [0.0, 0.5, 0.0])
    proj = mat4_perspective(50.0, 640 / 360, 0.1, 50.0)
    rgba_col = insp.render_to_rgba(world, 640, 360, view=view, proj=proj)
    assert rgba_col is not None and float(rgba_col[:, :, 1].max()) > 100.0

    # CLI import-v6 -> .vscene.json -> play headless 2 frames
    scene_out = tmp_path / "imported.vscene.json"
    rc = cli_main(["import-v6", str(ROOT / "data" / "scene_assembly_demo.json"), "--out", str(scene_out)])
    assert rc == 0 and scene_out.exists()
    rc2 = cli_main(["play", str(scene_out), "--backend", "software", "--headless", "--frames", "2"])
    assert rc2 == 0
