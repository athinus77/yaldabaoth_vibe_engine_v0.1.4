"""
Multi-Bus 3D Spatial Audio Engine, BeatClock, and TimelineSequencer.

Strict Lazy Import: pygame.mixer is only imported when audio playback is initialized,
falling back cleanly to headless DSP state in environments without audio hardware.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from engine.core.components import AudioListenerComponent, AudioSource3DComponent
from engine.core.ecs import EntityId, World
from engine.core.event_bus import EventBus
from engine.core.transform import Transform3D


def compute_spatial_gain_pan(
    listener_pos: Tuple[float, float, float] | np.ndarray,
    listener_right: Tuple[float, float, float] | np.ndarray,
    source_pos: Tuple[float, float, float] | np.ndarray,
    min_dist: float = 1.5,
    max_dist: float = 20.0,
    rolloff: float = 1.0,
) -> Tuple[float, float, float]:
    """
    Compute distance attenuation gain and constant-power stereo pan (left, right).
    Returns `(gain, left_gain, right_gain)`.
    """
    lp = np.asarray(listener_pos, dtype=np.float32)
    lr = np.asarray(listener_right, dtype=np.float32)
    sp = np.asarray(source_pos, dtype=np.float32)

    delta = sp - lp
    dist = float(np.linalg.norm(delta))
    if dist >= max_dist:
        return 0.0, 0.0, 0.0

    if dist <= min_dist:
        atten = 1.0
    else:
        denom = 1.0 + rolloff * (dist - min_dist)
        fade = max(0.0, 1.0 - (dist - min_dist) / max(1e-4, max_dist - min_dist))
        atten = (1.0 / denom) * fade

    if dist < 1e-6:
        pan = 0.0
    else:
        lr_n = float(np.linalg.norm(lr))
        r_unit = lr / lr_n if lr_n > 1e-6 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
        pan = max(-1.0, min(1.0, float(np.dot(delta / dist, r_unit))))

    # Constant-power stereo panning
    angle = (pan + 1.0) * 0.25 * math.pi  # [0, pi/2]
    left = atten * math.cos(angle)
    right = atten * math.sin(angle)
    return float(atten), float(left), float(right)


class AudioEngine:
    """4-bus mixer (Master, BGM, SFX, Voice) with 3D spatialization."""

    BUSES = ("Master", "BGM", "SFX", "Voice")

    def __init__(self, enable_hardware: bool = False) -> None:
        self.bus_volumes: Dict[str, float] = {b: 1.0 for b in self.BUSES}
        self.bus_muted: Dict[str, bool] = {b: False for b in self.BUSES}
        self.source_mix_state: Dict[EntityId, Tuple[float, float, float]] = {}
        self._mixer: Any = None
        self._sounds: Dict[str, Any] = {}

        if enable_hardware:
            self.init_hardware()

    def init_hardware(self) -> bool:
        if self._mixer is not None:
            return True
        try:
            import pygame.mixer as pm  # lazy import

            if not pm.get_init():
                pm.init(frequency=44100, size=-16, channels=2, buffer=512)
            self._mixer = pm
            return True
        except Exception:
            self._mixer = None
            return False

    def set_bus_volume(self, bus: str, volume: float) -> None:
        if bus in self.bus_volumes:
            self.bus_volumes[bus] = max(0.0, min(1.0, float(volume)))

    def get_effective_bus_gain(self, bus: str) -> float:
        if self.bus_muted.get("Master", False) or self.bus_muted.get(bus, False):
            return 0.0
        return self.bus_volumes.get("Master", 1.0) * self.bus_volumes.get(bus, 1.0)

    def load_clip(self, clip_id: str, path: str | Path) -> bool:
        if self._mixer is None or not Path(path).exists():
            return False
        try:
            self._sounds[clip_id] = self._mixer.Sound(str(path))
            return True
        except Exception:
            return False

    def play_sfx(self, clip_id: str, bus: str = "SFX", volume: float = 1.0, pitch_jitter: float = 0.05) -> None:
        gain = volume * self.get_effective_bus_gain(bus)
        if self._mixer is not None and clip_id in self._sounds:
            snd = self._sounds[clip_id]
            snd.set_volume(max(0.0, min(1.0, gain)))
            snd.play()

    def play_bgm(self, path: str | Path, loop: bool = True, fade_ms: int = 400) -> bool:
        if self._mixer is None or not Path(path).exists():
            return False
        try:
            self._mixer.music.load(str(path))
            self._mixer.music.set_volume(self.get_effective_bus_gain("BGM"))
            self._mixer.music.play(-1 if loop else 0, fade_ms=fade_ms)
            return True
        except Exception:
            return False

    def update(self, world: World) -> None:
        """Update 3D spatial gain & stereo pan for all AudioSource3DComponents."""
        listener_pos = np.array([0.0, 0.0, 0.0], dtype=np.float32)
        listener_right = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        for _, (ltr, lcomp) in world.query(Transform3D, AudioListenerComponent):
            if lcomp.active:
                listener_pos = ltr.get_world_position(world)
                listener_right = ltr.right()
                break

        for eid, (tr, src) in world.query(Transform3D, AudioSource3DComponent):
            bus_gain = self.get_effective_bus_gain(src.bus) * src.volume
            if src.spatial:
                spos = tr.get_world_position(world)
                atten, left, right = compute_spatial_gain_pan(
                    listener_pos, listener_right, spos, src.min_dist, src.max_dist, src.rolloff
                )
                self.source_mix_state[eid] = (atten * bus_gain, left * bus_gain, right * bus_gain)
            else:
                self.source_mix_state[eid] = (bus_gain, bus_gain * 0.707, bus_gain * 0.707)

    def release(self) -> None:
        if self._mixer is not None:
            try:
                self._mixer.quit()
            except Exception:
                pass
            self._mixer = None


class BeatClock:
    """Global musical beat clock emitting `on_beat(beat_idx, impact)` onto EventBus."""

    def __init__(self, bpm: float = 80.0, beat_times_sec: Optional[List[float]] = None, fps: int = 24) -> None:
        self.bpm = max(1.0, float(bpm))
        self.beat_times_sec = list(beat_times_sec) if beat_times_sec else None
        self.fps = max(1, int(fps))
        self.beat_idx: int = -1
        self.beat_f: float = 1.0
        self.impact: float = 0.0

    def update(self, elapsed_sec: float, event_bus: Optional[EventBus] = None) -> Tuple[int, float, float]:
        if self.beat_times_sec:
            idx = 0
            for i, bt in enumerate(self.beat_times_sec):
                if elapsed_sec >= bt:
                    idx = i
                else:
                    break
            last_t = self.beat_times_sec[idx]
            next_t = self.beat_times_sec[idx + 1] if idx + 1 < len(self.beat_times_sec) else last_t + 60.0 / self.bpm
            dt_since = max(0.0, elapsed_sec - last_t)
            span = max(1e-4, next_t - last_t)
        else:
            sec_per_beat = 60.0 / self.bpm
            idx = int(elapsed_sec // sec_per_beat)
            dt_since = elapsed_sec - idx * sec_per_beat
            span = sec_per_beat

        delta_frames = dt_since * float(self.fps)
        self.impact = math.exp(-0.28 * delta_frames)
        self.beat_f = (idx + 1.0) + max(0.0, min(1.0, dt_since / span))
        if idx != self.beat_idx:
            self.beat_idx = idx
            if event_bus is not None:
                event_bus.emit("on_beat", beat_idx=idx, impact=self.impact, beat_f=self.beat_f)
        return self.beat_idx, self.beat_f, self.impact


class TimelineSequencer:
    """Drives v6.3 timeline.json scenes deterministically by frame index."""

    def __init__(self, timeline: Dict[str, Any]) -> None:
        self.timeline = timeline
        self.meta = timeline.get("meta", {})
        self.fps = int(self.meta.get("fps", 24))
        self.scenes: List[Dict[str, Any]] = list(timeline.get("scenes", []))
        self.total_frames = int(timeline.get("totalFrames", sum(int(s.get("durationInFrames", 24)) for s in self.scenes)))

    def get_scene_at_frame(self, frame_idx: int) -> Tuple[int, Dict[str, Any], int, int, float, float]:
        """Returns (scene_idx, scene_dict, local_frame, beat_idx, beat_f, impact)."""
        cursor = 0
        for s_idx, sc in enumerate(self.scenes):
            dur = int(sc.get("durationInFrames", 24))
            if frame_idx < cursor + dur or s_idx == len(self.scenes) - 1:
                lf = max(0, min(dur - 1, frame_idx - cursor))
                local_beats = sc.get("localBeatFrames", [0])
                b_idx = 0
                for bi, bf in enumerate(local_beats):
                    if lf >= bf:
                        b_idx = bi
                    else:
                        break
                last_bf = local_beats[b_idx] if local_beats else 0
                next_bf = local_beats[b_idx + 1] if b_idx + 1 < len(local_beats) else dur
                frames_since = max(0, lf - last_bf)
                impact = math.exp(-frames_since * 0.28)
                beat_f = (b_idx + 1.0) + max(0.0, min(1.0, frames_since / max(1, next_bf - last_bf)))
                return s_idx, sc, lf, b_idx, beat_f, impact
            cursor += dur
        return 0, {}, 0, 0, 1.0, 0.0
