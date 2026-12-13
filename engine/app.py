"""Dual-Mode EngineApp Runtime Loop (REALTIME_GAME / OFFLINE_VIDEO)."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from engine.audio import AudioEngine, BeatClock
from engine.core.clock import EngineClock, RuntimeMode
from engine.core.ecs import World
from engine.core.event_bus import EventBus
from engine.core.transform import sync_transform_hierarchy
from engine.input import InputManager
from engine.paths import OUT_DIR
from engine.physics import IPhysicsBackend, ParticleSystem, create_physics_backend
from engine.render.backend import IRenderBackend, create_render_backend
from engine.render.material import shader_mode_for_style, style_id_from_hotkey
from engine.render.pipeline import RenderPipeline
from engine.scripting import BehaviorSystem, DevInspector, SaveManager
from engine.ui import GameHUD, HUDManager
from engine.video import VideoCapturePipeline


class EngineApp:
    """Unified dual-mode game & beat-sync video application."""

    def __init__(
        self,
        world: World,
        mode: RuntimeMode = RuntimeMode.REALTIME_GAME,
        width: int = 1280,
        height: int = 720,
        fps: int = 24,
        bpm: float = 80.0,
        style_id: str = "epic_sacred_cosmos",
        backend_mode: str = "auto",
        headless: bool = False,
        title: str = "Vibe Engine v7.0",
    ) -> None:
        self.world = world
        self.mode = mode
        self.width = int(width)
        self.height = int(height)
        self.style_id = style_id

        self.clock = EngineClock(mode=mode, fixed_dt=1.0 / 60.0, fps=fps)
        self.beat_clock = BeatClock(bpm=bpm, fps=fps)
        self.event_bus = EventBus()
        self.input = InputManager()
        self.physics: IPhysicsBackend = create_physics_backend("auto")
        self.audio = AudioEngine(enable_hardware=(not headless and mode == RuntimeMode.REALTIME_GAME))
        self.particles = ParticleSystem()
        self.behaviors = BehaviorSystem()
        self.inspector = DevInspector()
        self.save_manager = SaveManager()
        self._cam_modes = ("FPS", "TPS", "RTS", "FreeCam")
        self._cam_mode_idx = 0

        self.backend: IRenderBackend = create_render_backend(
            backend=backend_mode,
            width=self.width,
            height=self.height,
            headless=(headless or mode == RuntimeMode.OFFLINE_VIDEO),
            title=title,
        )
        self.pipeline = RenderPipeline(self.backend)
        self.hud = HUDManager(
            GameHUD(
                on_style_change=self.set_style,
                on_switch_camera=self.cycle_camera_mode,
                on_toggle_record=self.toggle_recording,
            )
        )
        self.recorder: Optional[VideoCapturePipeline] = None

        if hasattr(self.backend, "render_ctx") and getattr(self.backend.render_ctx, "window", None) is not None:
            self.input.attach_glfw_window(self.backend.render_ctx.window)

        self.event_bus.subscribe("on_beat", lambda e: self._on_beat(e["beat_idx"], e["impact"]))
        self.on_frame_hook: Optional[Callable[[float, float], None]] = None

    def set_style(self, style_id: str) -> None:
        self.style_id = style_id

    def cycle_camera_mode(self) -> str:
        self._cam_mode_idx = (self._cam_mode_idx + 1) % len(self._cam_modes)
        mode_name = self._cam_modes[self._cam_mode_idx]
        self.inspector.mode_label = mode_name
        self.event_bus.emit("camera_mode_changed", mode=mode_name)
        return mode_name

    def quick_save(self, slot: str = "quicksave") -> Path:
        return self.save_manager.save_slot(slot, {"style_id": self.style_id, "elapsed": self.clock.elapsed})

    def quick_load(self, slot: str = "quicksave") -> dict:
        data = self.save_manager.load_slot(slot)
        if "style_id" in data:
            self.set_style(data["style_id"])
        return data

    def toggle_recording(self, output_path: Optional[Path] = None) -> bool:
        if self.recorder is not None and self.recorder.is_recording:
            self.recorder.stop()
            self.recorder = None
            return False
        out = output_path or (OUT_DIR / "recordings" / f"capture_{int(time.time())}.mp4")
        self.recorder = VideoCapturePipeline(out, width=self.width, height=self.height, fps=self.clock.fps)
        self.recorder.start()
        return True

    def _on_beat(self, beat_idx: int, impact: float) -> None:
        self.particles.beat_triggered = True
        self.behaviors.dispatch_beat(self.world, beat_idx, impact)

    def step_frame(self, raw_dt: Optional[float] = None) -> None:
        t0 = time.perf_counter()

        # Hotkeys: 1..5 style, F5 mode toggle, F6/F7 save/load, F8 colliders, F9 record, F12 inspector, ESC pause
        for idx in range(1, 6):
            if self.input.is_action_just_pressed(f"style_{idx}", ignore_ui_block=True):
                self.set_style(style_id_from_hotkey(idx))
        if self.input.is_action_just_pressed("toggle_inspector", ignore_ui_block=True):
            self.inspector.toggle()
        if self.input.is_action_just_pressed("toggle_colliders", ignore_ui_block=True):
            self.inspector.show_colliders = not self.inspector.show_colliders
        if self.input.is_action_just_pressed("record_video", ignore_ui_block=True):
            self.toggle_recording()
        if self.input.is_action_just_pressed("toggle_mode", ignore_ui_block=True):
            self.hud.cinema_overlay_in_game = not self.hud.cinema_overlay_in_game
        if self.input.is_action_just_pressed("quick_save", ignore_ui_block=True):
            self.quick_save()
        if self.input.is_action_just_pressed("quick_load", ignore_ui_block=True):
            try:
                self.quick_load()
            except FileNotFoundError:
                pass
        if self.mode == RuntimeMode.REALTIME_GAME and self.input.is_action_just_pressed("toggle_pause", ignore_ui_block=True):
            self.hud.game_hud.set_paused(not self.hud.game_hud.pause_menu.visible)

        # Route mouse events to GameHUD when cursor is normal
        if self.mode == RuntimeMode.REALTIME_GAME:
            mx, my = self.input.mouse_pos
            self.hud.game_hud.canvas.handle_mouse_move(mx, my)
            if self.input.is_mouse_just_pressed(0):
                self.hud.game_hud.canvas.handle_mouse_button(mx, my, 0, True)
            elif not self.input.is_mouse_pressed(0):
                self.hud.game_hud.canvas.handle_mouse_button(mx, my, 0, False)
            self.input.set_ui_blocking(self.hud.game_hud.canvas.blocks_gameplay_input())

        substeps = self.clock.step(raw_dt)
        beat_idx, beat_f, impact = self.beat_clock.update(self.clock.elapsed, self.event_bus)

        for sdt in substeps:
            self.behaviors.on_fixed_update(self.world, sdt)
            self.particles.on_fixed_update(self.world, sdt)
            self.physics.step(self.world, sdt, event_bus=self.event_bus)
            self.event_bus.flush()

        self.behaviors.on_update(self.world, self.clock.last_dt)
        if self.on_frame_hook:
            self.on_frame_hook(self.clock.last_dt, self.clock.elapsed)
        self.audio.update(self.world)
        sync_transform_hierarchy(self.world)

        hud_mode = "video" if self.mode == RuntimeMode.OFFLINE_VIDEO else "game"
        ui_rgba = self.hud.render_rgba(
            self.width,
            self.height,
            mode=hud_mode,
            beat_idx=max(0, beat_idx),
            total_beats=8,
            impact=impact,
        )
        view_m, proj_m, _ = self.pipeline._resolve_camera(self.world, self.width, self.height)
        debug_rgba = self.inspector.render_to_rgba(
            self.world, self.width, self.height, style_id=self.style_id, view=view_m, proj=proj_m
        )

        self.pipeline.render_world(
            self.world,
            style_id=self.style_id,
            t_sec=self.clock.elapsed,
            impact=impact,
            beat_f=beat_f,
            ui_rgba=ui_rgba,
            debug_rgba=debug_rgba,
            material_style_override=shader_mode_for_style(self.style_id),
        )

        if self.recorder is not None and self.recorder.is_recording:
            self.recorder.push_frame(self.backend.end_frame_to_bgra())

        self.backend.present()
        self.world.flush_destroyed()
        self.input.end_frame()

        frame_ms = (time.perf_counter() - t0) * 1000.0
        self.inspector.update_stats(
            fps=1000.0 / max(0.1, frame_ms),
            frame_ms=frame_ms,
            draw_calls=self.backend.draw_calls,
            voxels=self.backend.rendered_voxels,
            points=self.backend.rendered_points,
        )

    def run(self, max_frames: Optional[int] = None) -> None:
        last_t = time.perf_counter()
        count = 0
        try:
            while not self.backend.should_close():
                self.backend.poll_events()
                now = time.perf_counter()
                dt = now - last_t
                last_t = now
                self.step_frame(dt)
                count += 1
                if max_frames is not None and count >= max_frames:
                    break
        finally:
            if self.recorder is not None and self.recorder.is_recording:
                self.recorder.stop()
            self.audio.release()
            self.backend.release()
