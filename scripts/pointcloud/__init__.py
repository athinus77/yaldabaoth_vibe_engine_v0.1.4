#!/usr/bin/env python3
"""
Vibe Beat Sync Engine — 3D Point-Cloud Modeling & Rendering Module.
Supports:
  1. Image-to-3D Point Cloud Reconstruction (depth-relief sampling from uploaded PNG/JPG)
  2. Script-to-3D Procedural Point Cloud Modeling (8 built-in 3D models + keyword inference)
  3. 3D Point-Cloud Morphing (smooth beat-synced transition between any two 3D models/images)
"""
from .image_reconstruct import image_to_pointcloud
from .procedural import generate_procedural_cloud, infer_preset_from_script, AVAILABLE_PRESETS
from .renderer import render_pointcloud_scene

__all__ = [
    "render_pointcloud_scene",
    "image_to_pointcloud",
    "generate_procedural_cloud",
    "infer_preset_from_script",
    "AVAILABLE_PRESETS",
]
