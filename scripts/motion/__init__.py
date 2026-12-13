"""
Vibe Beat-Sync Engine — Reusable 3D Motion Library & Strict Model Specification.
Applies continuous, beat-synced 3D living animations to BOTH Point-Cloud and Voxel models,
and enforces the engine policy: ONLY Point-Cloud or Voxel models are permitted (no solid
polygonal humanoid mesh output).
"""

from .spec import (
    ALLOWED_VISUAL_TYPES,
    validate_scene_spec,
    validate_script_spec,
)
from .motions import (
    AVAILABLE_MOTIONS,
    MOTION_CATALOG,
    infer_motion_for_scene,
    apply_motion,
)

__all__ = [
    "ALLOWED_VISUAL_TYPES",
    "validate_scene_spec",
    "validate_script_spec",
    "AVAILABLE_MOTIONS",
    "MOTION_CATALOG",
    "infer_motion_for_scene",
    "apply_motion",
]
