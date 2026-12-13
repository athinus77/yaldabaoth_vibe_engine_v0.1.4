#!/usr/bin/env python3
"""
Strict Model Type Specification & Runtime Validator for Vibe Beat-Sync Engine.

Policy:
  1. Only two 3D model paradigms are permitted:
       - "point_cloud" (soft-edge feathered glowing point clouds)
       - "voxel_3d"    (3D sculpted voxel cube models)
  2. Solid polygonal humanoid / character mesh rendering is strictly disabled.
     Any character/figure must be represented as a point-cloud or voxel model.
  3. Every scene MUST declare or auto-resolve an active living 3D motion so
     visuals remain dynamically alive rather than static.
"""

ALLOWED_VISUAL_TYPES = ("point_cloud", "voxel_3d")


def validate_scene_spec(scene: dict, strict: bool = True) -> list[str]:
    """Validate a single scene dictionary against the engine model specification."""
    errors = []
    vt = scene.get("visual_type", "")
    if vt not in ALLOWED_VISUAL_TYPES:
        errors.append(
            f"Scene {scene.get('id', '?')}: visual_type={vt!r} is not allowed. "
            f"Only {ALLOWED_VISUAL_TYPES} are permitted."
        )
    vp = scene.get("visual_params", {})
    if vp.get("renderSolidMesh") or vp.get("solidHumanoid") or vp.get("polygonMesh"):
        errors.append(
            f"Scene {scene.get('id', '?')}: Solid polygonal humanoid/mesh output is forbidden by engine spec. "
            "Use pure point_cloud or voxel_3d models instead."
        )
    if strict and errors:
        raise ValueError("Engine Model Spec Violation:\n  - " + "\n  - ".join(errors))
    return errors


def validate_script_spec(script_data: dict, strict: bool = True) -> list[str]:
    """Validate an entire script.json / timeline.json payload."""
    all_errors = []
    for sc in script_data.get("scenes", []):
        all_errors.extend(validate_scene_spec(sc, strict=False))
    if strict and all_errors:
        raise ValueError("Engine Model Spec Violation:\n  - " + "\n  - ".join(all_errors))
    return all_errors
