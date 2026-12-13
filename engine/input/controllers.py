"""5 Built-in Player & Camera Controllers (FPS, TPS, RTS Wargame, 2D, DirectorFreeCam)."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from engine.core.components import CameraComponent, ColliderComponent, RigidBodyComponent
from engine.core.ecs import EntityId, World
from engine.core.event_bus import EventBus
from engine.core.transform import (
    Transform2D,
    Transform3D,
    quat_from_euler,
    quat_rotate_vec3,
    quat_slerp,
    sync_transform_hierarchy,
)
from engine.physics.backend import IPhysicsBackend
from .input_manager import InputManager


class FPSPlayerController:
    """First-person controller with WASD, sprint, coyote-time jump, clamped look, and E interact."""

    def __init__(
        self,
        player_id: EntityId,
        camera_id: Optional[EntityId] = None,
        move_speed: float = 4.2,
        sprint_mult: float = 1.65,
        jump_speed: float = 5.4,
        sensitivity: float = 0.16,
        coyote_time: float = 0.12,
        interact_dist: float = 3.2,
    ) -> None:
        self.player_id = player_id
        self.camera_id = camera_id if camera_id is not None else player_id
        self.move_speed = move_speed
        self.sprint_mult = sprint_mult
        self.jump_speed = jump_speed
        self.sensitivity = sensitivity
        self.coyote_time = coyote_time
        self.interact_dist = interact_dist
        self.yaw_deg: float = 0.0
        self.pitch_deg: float = 0.0
        self._coyote_timer: float = 0.0

    def update(
        self,
        world: World,
        inp: InputManager,
        dt: float,
        physics: Optional[IPhysicsBackend] = None,
        event_bus: Optional[EventBus] = None,
    ) -> None:
        tr = world.get_component(self.player_id, Transform3D)
        if tr is None:
            return
        rb = world.get_component(self.player_id, RigidBodyComponent)

        if not inp.ui_blocking:
            dx, dy = inp.mouse_delta
            self.yaw_deg -= dx * self.sensitivity
            self.pitch_deg = max(-85.0, min(85.0, self.pitch_deg - dy * self.sensitivity))

        cam_tr = world.get_component(self.camera_id, Transform3D)
        if cam_tr is not None:
            if self.camera_id == self.player_id:
                cam_tr.rotation = quat_from_euler(self.pitch_deg, self.yaw_deg, 0.0, degrees=True)
            else:
                tr.rotation = quat_from_euler(0.0, self.yaw_deg, 0.0, degrees=True)
                cam_tr.rotation = quat_from_euler(self.pitch_deg, 0.0, 0.0, degrees=True)
            cam_tr.mark_dirty(world)

        vx_in, vz_in = inp.get_vector2()
        yaw_rad = math.radians(self.yaw_deg)
        fwd = np.array([-math.sin(yaw_rad), 0.0, -math.cos(yaw_rad)], dtype=np.float32)
        right = np.array([math.cos(yaw_rad), 0.0, -math.sin(yaw_rad)], dtype=np.float32)
        speed = self.move_speed * (self.sprint_mult if inp.is_action_pressed("sprint") else 1.0)
        move_dir = (right * vx_in + fwd * vz_in) * speed

        grounded = rb.is_grounded if rb is not None else (tr.position[1] <= 0.65)
        if physics is not None:
            hit_down = physics.raycast(world, tr.position, (0.0, -1.0, 0.0), max_dist=0.95, ignore_entities={self.player_id})
            if hit_down is not None:
                grounded = True

        if grounded:
            self._coyote_timer = self.coyote_time
        else:
            self._coyote_timer = max(0.0, self._coyote_timer - dt)

        if rb is not None:
            rb.velocity[0] = move_dir[0]
            rb.velocity[2] = move_dir[2]
            if inp.is_action_just_pressed("jump") and self._coyote_timer > 0.0:
                rb.velocity[1] = self.jump_speed
                self._coyote_timer = 0.0
        else:
            tr.position += move_dir * dt
            tr.mark_dirty(world)

        if inp.is_action_just_pressed("interact") and physics is not None and cam_tr is not None:
            sync_transform_hierarchy(world)
            origin = cam_tr.get_world_position(world)
            look_dir = quat_rotate_vec3(
                quat_from_euler(self.pitch_deg, self.yaw_deg, 0.0, degrees=True),
                np.array([0.0, 0.0, -1.0], dtype=np.float32),
            )
            hit = physics.raycast(world, origin, look_dir, max_dist=self.interact_dist, ignore_triggers=False, ignore_entities={self.player_id})
            if hit is not None and event_bus is not None:
                event_bus.emit(
                    "player_interact",
                    player=self.player_id,
                    target=hit.entity_id,
                    point=hit.point.tolist(),
                )


class TPSPlayerController:
    """Third-person controller with SpringArmCamera wall collision avoidance and slerp facing."""

    def __init__(
        self,
        player_id: EntityId,
        camera_id: EntityId,
        move_speed: float = 4.5,
        arm_length: float = 4.2,
        min_arm: float = 1.0,
        max_arm: float = 9.0,
        height_offset: float = 1.3,
        sensitivity: float = 0.18,
    ) -> None:
        self.player_id = player_id
        self.camera_id = camera_id
        self.move_speed = move_speed
        self.arm_length = arm_length
        self.min_arm = min_arm
        self.max_arm = max_arm
        self.height_offset = height_offset
        self.sensitivity = sensitivity
        self.yaw_deg: float = 0.0
        self.pitch_deg: float = -18.0

    def update(
        self,
        world: World,
        inp: InputManager,
        dt: float,
        physics: Optional[IPhysicsBackend] = None,
    ) -> None:
        ptr = world.get_component(self.player_id, Transform3D)
        ctr = world.get_component(self.camera_id, Transform3D)
        if ptr is None or ctr is None:
            return

        if not inp.ui_blocking:
            dx, dy = inp.mouse_delta
            self.yaw_deg -= dx * self.sensitivity
            self.pitch_deg = max(-75.0, min(45.0, self.pitch_deg - dy * self.sensitivity))
            self.arm_length = max(self.min_arm, min(self.max_arm, self.arm_length - inp.scroll_delta[1] * 0.4))

        vx_in, vz_in = inp.get_vector2()
        yaw_rad = math.radians(self.yaw_deg)
        fwd = np.array([-math.sin(yaw_rad), 0.0, -math.cos(yaw_rad)], dtype=np.float32)
        right = np.array([math.cos(yaw_rad), 0.0, -math.sin(yaw_rad)], dtype=np.float32)
        move = right * vx_in + fwd * vz_in
        if float(np.linalg.norm(move)) > 1e-4:
            move_norm = move / float(np.linalg.norm(move))
            rb = world.get_component(self.player_id, RigidBodyComponent)
            if rb is not None:
                rb.velocity[0] = move_norm[0] * self.move_speed
                rb.velocity[2] = move_norm[2] * self.move_speed
            else:
                ptr.position += move_norm * self.move_speed * dt
            target_yaw = math.degrees(math.atan2(-move_norm[0], -move_norm[2]))
            target_q = quat_from_euler(0.0, target_yaw, 0.0, degrees=True)
            ptr.rotation = quat_slerp(ptr.rotation, target_q, min(1.0, dt * 10.0))
            ptr.mark_dirty(world)

        # SpringArmCamera positioning with wall raycast
        pivot = ptr.position + np.array([0.0, self.height_offset, 0.0], dtype=np.float32)
        cam_rot = quat_from_euler(self.pitch_deg, self.yaw_deg, 0.0, degrees=True)
        back_dir = quat_rotate_vec3(cam_rot, np.array([0.0, 0.0, 1.0], dtype=np.float32))
        eff_len = self.arm_length
        if physics is not None:
            hit = physics.raycast(world, pivot, back_dir, max_dist=self.arm_length, ignore_entities={self.player_id})
            if hit is not None:
                eff_len = max(0.45, hit.distance - 0.25)

        ctr.position = pivot + back_dir * eff_len
        ctr.rotation = cam_rot
        ctr.mark_dirty(world)


class RTSWargameController:
    """Top-down tactical/wargame controller (pan, cursor-zoom, Q/E rotate, select/command)."""

    def __init__(
        self,
        camera_id: EntityId,
        pan_speed: float = 8.0,
        zoom_min: float = 2.0,
        zoom_max: float = 24.0,
    ) -> None:
        self.camera_id = camera_id
        self.pan_speed = pan_speed
        self.zoom_min = zoom_min
        self.zoom_max = zoom_max
        self.height: float = 9.0
        self.yaw_deg: float = 0.0
        self.pitch_deg: float = -58.0
        self.selected_units: List[EntityId] = []

    def update(
        self,
        world: World,
        inp: InputManager,
        dt: float,
        event_bus: Optional[EventBus] = None,
    ) -> None:
        ctr = world.get_component(self.camera_id, Transform3D)
        if ctr is None:
            return

        vx, vz = inp.get_vector2()
        rot_dir = inp.get_axis("rotate_left", "rotate_right")
        self.yaw_deg += rot_dir * 60.0 * dt
        if not inp.ui_blocking:
            self.height = max(self.zoom_min, min(self.zoom_max, self.height - inp.scroll_delta[1] * 0.75))
            if inp.is_mouse_pressed(2):
                vx -= inp.mouse_delta[0] * 0.03
                vz += inp.mouse_delta[1] * 0.03

        yr = math.radians(self.yaw_deg)
        fwd = np.array([-math.sin(yr), 0.0, -math.cos(yr)], dtype=np.float32)
        right = np.array([math.cos(yr), 0.0, -math.sin(yr)], dtype=np.float32)
        ctr.position += (right * vx + fwd * vz) * self.pan_speed * dt
        ctr.position[1] = self.height
        ctr.rotation = quat_from_euler(self.pitch_deg, self.yaw_deg, 0.0, degrees=True)
        ctr.mark_dirty(world)

        if not inp.ui_blocking and inp.is_mouse_just_pressed(1) and event_bus is not None:
            event_bus.emit("rts_command", mouse_pos=inp.mouse_pos, selected=list(self.selected_units))


class Player2DController:
    """2D Platformer & 8-Direction Topdown controller with jump buffer."""

    def __init__(
        self,
        player_id: EntityId,
        preset: str = "PLATFORMER",  # PLATFORMER | TOPDOWN_8DIR
        move_speed: float = 240.0,
        jump_speed: float = 420.0,
        gravity: float = 980.0,
        jump_buffer: float = 0.10,
    ) -> None:
        self.player_id = player_id
        self.preset = preset
        self.move_speed = move_speed
        self.jump_speed = jump_speed
        self.gravity = gravity
        self.jump_buffer = jump_buffer
        self.velocity = np.zeros(2, dtype=np.float32)
        self._jump_buf_timer: float = 0.0

    def update(self, world: World, inp: InputManager, dt: float) -> None:
        tr2 = world.get_component(self.player_id, Transform2D)
        if tr2 is None:
            return
        rb = world.get_component(self.player_id, RigidBodyComponent)
        vx, vy = inp.get_vector2()

        if self.preset == "TOPDOWN_8DIR":
            tr2.position[0] += vx * self.move_speed * dt
            tr2.position[1] -= vy * self.move_speed * dt
            tr2.mark_dirty()
            return

        # PLATFORMER preset (Y-up or screen-Y down; here treat +Y as up in 2D physics test or ground_y=0)
        self.velocity[0] = vx * self.move_speed
        if inp.is_action_just_pressed("jump"):
            self._jump_buf_timer = self.jump_buffer
        else:
            self._jump_buf_timer = max(0.0, self._jump_buf_timer - dt)

        grounded = (rb.is_grounded if rb is not None else False) or (tr2.position[1] <= 0.0)
        if self._jump_buf_timer > 0.0 and grounded:
            self.velocity[1] = self.jump_speed
            self._jump_buf_timer = 0.0
            if rb is not None:
                rb.is_grounded = False
        elif not inp.is_action_pressed("jump") and self.velocity[1] > 0.0:
            self.velocity[1] *= 0.85

        self.velocity[1] -= self.gravity * dt
        tr2.position += self.velocity * dt
        if tr2.position[1] < 0.0:
            tr2.position[1] = 0.0
            self.velocity[1] = 0.0
            if rb is not None:
                rb.is_grounded = True
        tr2.mark_dirty()


class DirectorFreeCamController:
    """6DoF Director FreeCam with Shift boost, K-key keyframe capture, and F5 mode toggle."""

    def __init__(
        self,
        camera_id: EntityId,
        fly_speed: float = 5.0,
        boost_mult: float = 2.5,
        sensitivity: float = 0.16,
    ) -> None:
        self.camera_id = camera_id
        self.fly_speed = fly_speed
        self.boost_mult = boost_mult
        self.sensitivity = sensitivity
        self.yaw_deg: float = 0.0
        self.pitch_deg: float = -10.0
        self.keyframes: List[Dict[str, Any]] = []

    def update(
        self,
        world: World,
        inp: InputManager,
        dt: float,
        t_sec: float = 0.0,
        event_bus: Optional[EventBus] = None,
    ) -> None:
        ctr = world.get_component(self.camera_id, Transform3D)
        if ctr is None:
            return
        if not inp.ui_blocking:
            dx, dy = inp.mouse_delta
            self.yaw_deg -= dx * self.sensitivity
            self.pitch_deg = max(-89.0, min(89.0, self.pitch_deg - dy * self.sensitivity))

        ctr.rotation = quat_from_euler(self.pitch_deg, self.yaw_deg, 0.0, degrees=True)
        vx, vz = inp.get_vector2()
        vy = inp.get_axis("rotate_left", "jump")
        speed = self.fly_speed * (self.boost_mult if inp.is_action_pressed("sprint") else 1.0)
        fwd = ctr.forward()
        right = ctr.right()
        up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        ctr.position += (right * vx + fwd * vz + up * vy) * speed * dt
        ctr.mark_dirty(world)

        if inp.is_action_just_pressed("record_keyframe"):
            kf = {
                "t_sec": round(float(t_sec), 3),
                "pos": [round(float(v), 4) for v in ctr.position],
                "yaw_deg": round(self.yaw_deg, 2),
                "pitch_deg": round(self.pitch_deg, 2),
            }
            self.keyframes.append(kf)
            if event_bus is not None:
                event_bus.emit("keyframe_recorded", keyframe=kf)

        if inp.is_action_just_pressed("toggle_mode") and event_bus is not None:
            event_bus.emit("toggle_director_mode", camera_id=self.camera_id)

    def save_keyframes(self, path: str | Path) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"keyframes": self.keyframes}, indent=2) + "\n", encoding="utf-8")
        return p
