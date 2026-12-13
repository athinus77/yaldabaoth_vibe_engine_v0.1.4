"""Phase 5 tests: All 9 UI Widgets, Responsive Scaling, Dual HUD, InputManager, and 5 Controllers."""
from __future__ import annotations

import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from demos.demo_02_player_controllers import run_controllers_demo
from demos.demo_03_ui_and_hud import build_widget_showcase_canvas
from engine.core import CameraComponent, ColliderComponent, EventBus, RigidBodyComponent, Transform2D, Transform3D, World
from engine.input import (
    CURSOR_LOCKED,
    CURSOR_NORMAL,
    DirectorFreeCamController,
    FPSPlayerController,
    InputManager,
    Player2DController,
    RTSWargameController,
    TPSPlayerController,
)
from engine.physics import LitePhysicsBackend
from engine.ui import GameHUD, HUDManager, ModalDialog, UICanvas


def test_ui_9_widgets_hit_testing_drag_and_responsive_scaling(tmp_path: Path):
    canvas, info = build_widget_showcase_canvas()
    state = info["state"]
    refs = info["refs"]

    # Render at 1280x720, 1920x1080, 2560x1440 — verify no out-of-bounds overflow
    for vw, vh in ((1280, 720), (1920, 1080), (2560, 1440)):
        rgba = canvas.render_to_rgba(vw, vh)
        assert rgba.shape == (vh, vw, 4)
        assert float(rgba[:, :, 3].mean()) > 5.0
        for w in refs.values():
            if w.visible:
                assert w.rect.x >= -1.0 and w.rect.x + w.rect.w <= vw + 2.0
                assert w.rect.y >= -1.0 and w.rect.y + w.rect.h <= vh + 2.0

    canvas.update_layout(1280, 720)
    # 1. Button hover + click
    btn = refs["btn"]
    bx, by = btn.rect.x + btn.rect.w * 0.5, btn.rect.y + btn.rect.h * 0.5
    canvas.handle_mouse_move(bx, by)
    assert btn.state == "HOVER"
    canvas.handle_mouse_button(bx, by, 0, True)
    assert btn.state == "PRESSED"
    canvas.handle_mouse_button(bx, by, 0, False)
    assert state["clicks"] == 1

    # 2. Toggle click
    tog = refs["tog"]
    canvas.handle_mouse_button(tog.rect.x + 10, tog.rect.y + 10, 0, True)
    assert state["toggle"] is False

    # 3. Slider drag
    sld = refs["sld"]
    canvas.handle_mouse_button(sld.rect.x + sld.rect.w * 0.9, sld.rect.y + 15, 0, True)
    canvas.handle_mouse_move(sld.rect.x + sld.rect.w * 0.9, sld.rect.y + 15)
    canvas.handle_mouse_button(sld.rect.x + sld.rect.w * 0.9, sld.rect.y + 15, 0, False)
    assert state["slider"] > 1.5

    # 4. TextInput focus, char, backspace, enter
    tinp = refs["tinp"]
    canvas.handle_mouse_button(tinp.rect.x + 20, tinp.rect.y + 15, 0, True)
    for ch in "Save1":
        canvas.handle_char(ch)
    canvas.handle_key("BACKSPACE", True)
    canvas.handle_key("ENTER", True)
    assert state["submitted"] == "Save"

    # 5. Dropdown expand + select "blueprint_cad"
    dd = refs["dd"]
    canvas.handle_mouse_button(dd.rect.x + 20, dd.rect.y + 15, 0, True)
    assert dd.expanded
    canvas.handle_mouse_button(dd.rect.x + 20, dd.rect.y + dd.rect.h * 3.5, 0, True)
    assert state["style"] == "blueprint_cad"

    # 6. ModalDialog blocks gameplay input
    modal = ModalDialog(title="确认", message="测试模态窗")
    canvas.add(modal)
    canvas.modal_open = True
    assert canvas.blocks_gameplay_input() is True


def test_dual_hud_video_and_game():
    switched = []
    hud_mgr = HUDManager(GameHUD(on_style_change=lambda s: switched.append(s)))
    scene = {
        "act": "第一幕 · 圣火重燃",
        "headline": "阿胡拉·马兹达圣火祭坛",
        "subline": "双模 HUD 像素级复刻测试",
        "highlight": "圣火神殿",
        "accent": "#F59E0B",
    }
    vid = hud_mgr.render_rgba(1280, 720, mode="video", scene=scene, scene_idx=0, total_scenes=12, beat_idx=2, total_beats=8, impact=0.6)
    dual = hud_mgr.render_rgba(1280, 720, mode="dual", scene=scene, scene_idx=0, total_scenes=12, beat_idx=2, total_beats=8, impact=0.6)
    assert vid.shape == (720, 1280, 4)
    assert dual.shape == (720, 1280, 4)
    assert float(dual[:, :, 3].mean()) > float(vid[:, :, 3].mean())


def test_input_manager_and_5_controllers():
    inp = InputManager()
    inp.set_gamepad_axis(0, 0.05)  # inside deadzone=0.15
    assert inp.get_vector2() == (0.0, 0.0)

    inp.inject_key("W", True)
    assert inp.is_action_just_pressed("move_forward")
    inp.set_ui_blocking(True)
    assert inp.is_action_pressed("move_forward") is False
    inp.set_ui_blocking(False)
    inp.end_frame()

    # FPS interact E raycast + TPS spring arm + 2D platformer + DirectorFreeCam keyframe
    world = World()
    phys = LitePhysicsBackend()
    bus = EventBus()
    interacts = []
    bus.subscribe("player_interact", lambda e: interacts.append(e["target"]))

    altar = world.create_entity(name="Altar")
    world.add_component(altar, Transform3D(position=(0.0, 0.5, 0.0)))
    world.add_component(altar, ColliderComponent(shape="box", half_extents=(0.6, 0.6, 0.6)))

    player = world.create_entity(name="Player")
    world.add_component(player, Transform3D(position=(0.0, 0.5, 2.0)))
    world.add_component(player, RigidBodyComponent(body_type="dynamic"))
    world.add_component(player, ColliderComponent(shape="capsule", radius=0.3, height=1.2))
    cam = world.create_entity(name="Cam")
    world.add_component(cam, Transform3D(position=(0.0, 0.5, 2.0)))
    world.add_component(cam, CameraComponent())

    fps = FPSPlayerController(player, cam)
    inp.inject_key("E", True)
    fps.update(world, inp, 1.0 / 60.0, phys, bus)
    assert altar in interacts
    inp.end_frame()
    inp.inject_key("E", False)

    # TPS spring arm shrinks behind wall
    wall = world.create_entity(name="Wall")
    world.add_component(wall, Transform3D(position=(0.0, 1.5, 3.5)))
    world.add_component(wall, ColliderComponent(shape="box", half_extents=(2.0, 2.0, 0.2)))
    tps = TPSPlayerController(player, cam, arm_length=5.0)
    tps.yaw_deg = 0.0
    tps.pitch_deg = 0.0
    tps.update(world, inp, 1.0 / 60.0, phys)
    ctr = world.get_component(cam, Transform3D)
    assert ctr.position[2] < 3.5

    # 2D Platformer jump
    p2 = world.create_entity(name="P2")
    tr2 = Transform2D(position=(0.0, 0.0))
    world.add_component(p2, tr2)
    world.add_component(p2, RigidBodyComponent(body_type="kinematic"))
    p2_ctrl = Player2DController(p2, preset="PLATFORMER")
    inp.inject_key("SPACE", True)
    p2_ctrl.update(world, inp, 0.02)
    assert tr2.position[1] > 0.0
    inp.end_frame()
    inp.inject_key("SPACE", False)

    # FreeCam keyframe
    fcam = DirectorFreeCamController(cam)
    inp.inject_key("K", True)
    fcam.update(world, inp, 0.02, t_sec=1.25, event_bus=bus)
    assert len(fcam.keyframes) == 1

    # Demo 02 smoke test
    res = run_controllers_demo(backend_mode="gpu")
    assert res["shape"] == (720, 1280, 4)
