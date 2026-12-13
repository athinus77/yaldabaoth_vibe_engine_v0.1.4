"""
Render Backend Abstraction (IRenderBackend) and Auto/GPU/Software Router.

Strict Lazy-Import Rule:
  moderngl / glfw / PyGLM are NEVER imported at module import time here.
  When --backend auto detects missing GPU libraries or no OpenGL context,
  it automatically falls back to PyCairoSoftwareBackend without raising ImportError.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

logger = logging.getLogger(__name__)


class IRenderBackend(ABC):
    """Unified rendering contract implemented by ModernGLBackend and PyCairoSoftwareBackend."""

    backend_name: str = "abstract"

    def __init__(self, width: int = 1280, height: int = 720) -> None:
        self.width = int(width)
        self.height = int(height)
        self.draw_calls: int = 0
        self.rendered_voxels: int = 0
        self.rendered_points: int = 0

    @abstractmethod
    def begin_frame(
        self,
        width: Optional[int] = None,
        height: Optional[int] = None,
        bg_rgb: Tuple[float, float, float] = (0.035, 0.051, 0.086),
        style_id: str = "epic_sacred_cosmos",
    ) -> None:
        pass

    @abstractmethod
    def draw_skybox(
        self,
        view: np.ndarray,
        proj: np.ndarray,
        style_profile: Dict[str, Any],
        t_sec: float = 0.0,
        impact: float = 0.0,
    ) -> None:
        pass

    @abstractmethod
    def draw_voxels(
        self,
        xyz: np.ndarray,
        rgb: np.ndarray,
        voxel_size: float,
        model_mat: np.ndarray,
        view: np.ndarray,
        proj: np.ndarray,
        ao: Optional[np.ndarray] = None,
        lights: Optional[Dict[str, Any]] = None,
        material_style: str = "STYLE_PBR_SACRED",
        emissive: float = 0.0,
        cache_key: Optional[str] = None,
        t_sec: float = 0.0,
        impact: float = 0.0,
    ) -> None:
        pass

    @abstractmethod
    def draw_pointcloud(
        self,
        xyz: np.ndarray,
        rgb: np.ndarray,
        size: Optional[np.ndarray],
        model_mat: np.ndarray,
        view: np.ndarray,
        proj: np.ndarray,
        point_size: float = 4.0,
        feather: float = 2.0,
        glow: float = 0.4,
        t_sec: float = 0.0,
        impact: float = 0.0,
    ) -> None:
        pass

    @abstractmethod
    def draw_mesh(
        self,
        vertices: np.ndarray,
        normals: np.ndarray,
        uvs: np.ndarray,
        indices: np.ndarray,
        model_mat: np.ndarray,
        view: np.ndarray,
        proj: np.ndarray,
        material: Optional[Dict[str, Any]] = None,
        lights: Optional[Dict[str, Any]] = None,
        cache_key: Optional[str] = None,
    ) -> None:
        pass

    @abstractmethod
    def draw_2d_layer(
        self,
        rgba_image: np.ndarray,
        x: float = 0.0,
        y: float = 0.0,
        w: Optional[float] = None,
        h: Optional[float] = None,
        additive: bool = False,
        opacity: float = 1.0,
    ) -> None:
        pass

    @abstractmethod
    def apply_postfx(
        self,
        postfx_config: Dict[str, Any],
        t_sec: float = 0.0,
        impact: float = 0.0,
    ) -> None:
        pass

    @abstractmethod
    def end_frame_to_bgra(self) -> np.ndarray:
        pass

    def end_frame_to_rgba(self) -> np.ndarray:
        bgra = self.end_frame_to_bgra()
        return bgra[:, :, [2, 1, 0, 3]].copy()

    def present(self) -> None:
        pass

    def should_close(self) -> bool:
        return False

    def poll_events(self) -> None:
        pass

    def release(self) -> None:
        pass


def create_render_backend(
    backend: str = "auto",
    width: int = 1280,
    height: int = 720,
    headless: bool = True,
    title: str = "Vibe Engine v7.0",
) -> IRenderBackend:
    """
    Create either ModernGLBackend (GPU) or PyCairoSoftwareBackend (zero-GPU fallback).
    """
    mode = (backend or "auto").lower().strip()
    if mode == "software":
        from .software_backend import PyCairoSoftwareBackend
        return PyCairoSoftwareBackend(width=width, height=height)

    if mode in ("auto", "gpu"):
        try:
            from .gl_backend import ModernGLBackend
            return ModernGLBackend(width=width, height=height, headless=headless, title=title)
        except Exception as exc:
            if mode == "gpu":
                raise
            logger.warning("GPU backend unavailable (%s); falling back to PyCairoSoftwareBackend.", exc)
            from .software_backend import PyCairoSoftwareBackend
            return PyCairoSoftwareBackend(width=width, height=height)

    raise ValueError(f"Unknown render backend mode: {backend!r} (expected 'auto', 'gpu', or 'software')")
