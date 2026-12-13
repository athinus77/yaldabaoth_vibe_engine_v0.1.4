"""Physics-Driven Particle Emitter (Gravity, Wind, Ground Bounce, and Beat Burst)."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, Tuple
import numpy as np

from engine.core.ecs import Component, System, World, register_component
from engine.core.transform import Transform3D


@register_component
@dataclass
class ParticleEmitterComponent(Component):
    """Emits physical particles driven by gravity, wind, ground bounce, and BeatClock."""
    shape: str = "cone"  # point | sphere | box | cone
    rate: float = 24.0
    max_particles: int = 256
    lifetime: float = 1.6
    speed_min: float = 0.8
    speed_max: float = 1.8
    gravity: Tuple[float, float, float] = (0.0, -0.45, 0.0)
    wind: Tuple[float, float, float] = (0.15, 0.35, 0.05)
    drag: float = 0.35
    bounce: bool = True
    ground_y: float = 0.0
    restitution: float = 0.45
    color_start: Tuple[float, float, float] = (1.0, 0.72, 0.18)
    color_end: Tuple[float, float, float] = (0.95, 0.22, 0.05)
    point_size: float = 5.5
    beat_burst: int = 14
    seed: int = 2026

    def __post_init__(self) -> None:
        self._rng = np.random.default_rng(self.seed)
        self._pos = np.zeros((0, 3), dtype=np.float32)
        self._vel = np.zeros((0, 3), dtype=np.float32)
        self._age = np.zeros((0,), dtype=np.float32)
        self._max_age = np.zeros((0,), dtype=np.float32)
        self._emit_acc: float = 0.0

    @property
    def active_count(self) -> int:
        return int(len(self._pos))

    def spawn_burst(self, origin: np.ndarray, count: int) -> None:
        if count <= 0:
            return
        avail = max(0, self.max_particles - len(self._pos))
        n = min(count, avail)
        if n <= 0:
            return

        if self.shape == "sphere":
            dirs = self._rng.normal(size=(n, 3)).astype(np.float32)
            norms = np.maximum(1e-5, np.linalg.norm(dirs, axis=1, keepdims=True))
            dirs /= norms
            offsets = dirs * 0.12
        elif self.shape == "box":
            offsets = self._rng.uniform(-0.25, 0.25, size=(n, 3)).astype(np.float32)
            dirs = np.tile([0.0, 1.0, 0.0], (n, 1)).astype(np.float32)
        elif self.shape == "cone":
            ang = self._rng.uniform(0.0, math.tau, size=n)
            rad = self._rng.uniform(0.0, 0.45, size=n)
            dirs = np.column_stack([np.cos(ang) * rad, np.ones(n), np.sin(ang) * rad]).astype(np.float32)
            dirs /= np.maximum(1e-5, np.linalg.norm(dirs, axis=1, keepdims=True))
            offsets = self._rng.uniform(-0.08, 0.08, size=(n, 3)).astype(np.float32)
        else:
            offsets = np.zeros((n, 3), dtype=np.float32)
            dirs = np.tile([0.0, 1.0, 0.0], (n, 1)).astype(np.float32)

        speeds = self._rng.uniform(self.speed_min, self.speed_max, size=(n, 1)).astype(np.float32)
        new_pos = origin[None, :].astype(np.float32) + offsets
        new_vel = dirs * speeds
        new_age = np.zeros((n,), dtype=np.float32)
        new_max = self._rng.uniform(self.lifetime * 0.75, self.lifetime * 1.25, size=(n,)).astype(np.float32)

        self._pos = np.vstack([self._pos, new_pos]) if len(self._pos) else new_pos
        self._vel = np.vstack([self._vel, new_vel]) if len(self._vel) else new_vel
        self._age = np.concatenate([self._age, new_age]) if len(self._age) else new_age
        self._max_age = np.concatenate([self._max_age, new_max]) if len(self._max_age) else new_max

    def step(self, origin: np.ndarray, dt: float, beat_triggered: bool = False) -> None:
        self._emit_acc += self.rate * dt
        n_emit = int(self._emit_acc)
        if n_emit > 0:
            self._emit_acc -= n_emit
            self.spawn_burst(origin, n_emit)
        if beat_triggered and self.beat_burst > 0:
            self.spawn_burst(origin, self.beat_burst)

        if len(self._pos) == 0:
            return

        self._age += dt
        alive = self._age < self._max_age
        self._pos = self._pos[alive]
        self._vel = self._vel[alive]
        self._age = self._age[alive]
        self._max_age = self._max_age[alive]

        if len(self._pos) == 0:
            return

        accel = np.asarray(self.gravity, dtype=np.float32) + np.asarray(self.wind, dtype=np.float32)
        self._vel += accel[None, :] * dt
        self._vel *= max(0.0, 1.0 - self.drag * dt)
        self._pos += self._vel * dt

        if self.bounce:
            hit = self._pos[:, 1] < self.ground_y
            if np.any(hit):
                self._pos[hit, 1] = self.ground_y
                self._vel[hit, 1] = np.abs(self._vel[hit, 1]) * self.restitution

    def get_render_arrays(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        if len(self._pos) == 0:
            return (
                np.zeros((0, 3), dtype=np.float32),
                np.zeros((0, 3), dtype=np.float32),
                np.zeros((0,), dtype=np.float32),
            )
        t = np.clip(self._age / np.maximum(1e-4, self._max_age), 0.0, 1.0)[:, None]
        c0 = np.asarray(self.color_start, dtype=np.float32)[None, :]
        c1 = np.asarray(self.color_end, dtype=np.float32)[None, :]
        rgb = c0 * (1.0 - t) + c1 * t
        size = (1.15 - 0.75 * t[:, 0]).astype(np.float32)
        return self._pos, rgb, size

    def to_dict(self) -> Dict[str, Any]:
        return {
            "shape": self.shape,
            "rate": float(self.rate),
            "max_particles": int(self.max_particles),
            "lifetime": float(self.lifetime),
            "gravity": list(self.gravity),
            "wind": list(self.wind),
            "bounce": bool(self.bounce),
            "beat_burst": int(self.beat_burst),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ParticleEmitterComponent":
        d = dict(data)
        for k in ("gravity", "wind"):
            if k in d:
                d[k] = tuple(float(x) for x in d[k])
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


class ParticleSystem(System):
    """Steps all ParticleEmitterComponents in the World."""

    def __init__(self) -> None:
        self.beat_triggered: bool = False

    def on_fixed_update(self, world: World, fixed_dt: float) -> None:
        for _, (tr, em) in world.query(Transform3D, ParticleEmitterComponent):
            em.step(tr.get_world_position(world), fixed_dt, beat_triggered=self.beat_triggered)
        self.beat_triggered = False
