"""Dual-mode fixed-timestep EngineClock and BeatClock integration."""
from __future__ import annotations

from enum import Enum
from typing import List


class RuntimeMode(str, Enum):
    REALTIME_GAME = "realtime_game"
    OFFLINE_VIDEO = "offline_video"


class EngineClock:
    """
    Fixed-timestep accumulator clock supporting both REALTIME_GAME (60Hz physics
    with spiral-of-death cap) and OFFLINE_VIDEO (deterministic 1/fps frame stepping).
    """

    def __init__(
        self,
        mode: RuntimeMode = RuntimeMode.REALTIME_GAME,
        fixed_dt: float = 1.0 / 60.0,
        fps: int = 24,
        max_substeps: int = 5,
    ) -> None:
        self.mode = mode
        self.fixed_dt = float(fixed_dt)
        self.fps = max(1, int(fps))
        self.max_substeps = max(1, int(max_substeps))
        self.accumulator: float = 0.0
        self.elapsed: float = 0.0
        self.frame_index: int = 0
        self.alpha: float = 0.0
        self.last_dt: float = 0.0

    def reset(self) -> None:
        self.accumulator = 0.0
        self.elapsed = 0.0
        self.frame_index = 0
        self.alpha = 0.0
        self.last_dt = 0.0

    def step(self, raw_dt: float | None = None) -> List[float]:
        """
        Advance one render frame and return the list of `fixed_dt` physics substeps.
        In OFFLINE_VIDEO mode, `raw_dt` is ignored and fixed to `1.0 / fps`.
        """
        if self.mode == RuntimeMode.OFFLINE_VIDEO:
            frame_dt = 1.0 / float(self.fps)
        else:
            frame_dt = max(0.0, min(float(raw_dt or 0.0), self.fixed_dt * self.max_substeps))

        self.last_dt = frame_dt
        self.accumulator += frame_dt
        substeps: List[float] = []
        steps = 0
        while self.accumulator >= self.fixed_dt - 1e-9 and steps < self.max_substeps:
            substeps.append(self.fixed_dt)
            self.accumulator -= self.fixed_dt
            if self.accumulator < 0.0:
                self.accumulator = 0.0
            steps += 1

        if steps == self.max_substeps and self.accumulator > self.fixed_dt:
            self.accumulator = self.accumulator % self.fixed_dt

        self.elapsed += frame_dt
        self.frame_index += 1
        self.alpha = self.accumulator / self.fixed_dt if self.fixed_dt > 0 else 0.0
        return substeps
