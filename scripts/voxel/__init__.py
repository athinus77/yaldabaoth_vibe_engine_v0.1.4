"""3D Voxel Diorama Modeling & Rendering Module for Vibe Beat-Sync Engine."""

from .models import VOXEL_MODEL_CATALOG, build_voxel_model, resolve_voxel_model_name
from .image_voxelize import image_to_voxels
from .renderer import render_voxel_scene

__all__ = [
    "VOXEL_MODEL_CATALOG",
    "build_voxel_model",
    "resolve_voxel_model_name",
    "image_to_voxels",
    "render_voxel_scene",
]

from .hd_grid import HDVoxelGrid
