"""
Composable 3D Scene-Graph & Reusable Element Asset Library for Vibe Beat-Sync Engine.

Solves the monolithic-scene problem by separating:
  1. Reusable Atomic Element Assets (saved in assets/elements/ as .npz + .meta.json)
  2. Declarative Scene Assemblies (layers[] with independent transform & motion per element)
  3. Per-Layer Motion Compositor (static bases stay 100% still while flames/wings/particles move!)
"""
from .schema import (
    ELEMENT_CATEGORIES,
    STATIC_RECOMMENDED_CATEGORIES,
    validate_element_meta,
    validate_scene_assembly,
)
from .asset_store import (
    DEFAULT_STORE_DIR,
    ElementAssetStore,
    seed_starter_elements,
)
from .compositor import compose_scene_layers, apply_layer_transform

__all__ = [
    "ELEMENT_CATEGORIES",
    "STATIC_RECOMMENDED_CATEGORIES",
    "validate_element_meta",
    "validate_scene_assembly",
    "DEFAULT_STORE_DIR",
    "ElementAssetStore",
    "seed_starter_elements",
    "compose_scene_layers",
    "apply_layer_transform",
]

from .interaction_builder import build_interaction_cloud, build_subject_halo, INTERACTION_VISUAL_TYPES
