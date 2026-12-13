#!/usr/bin/env python3
"""
Software-Engineering Schema & Anti-Monolith Linter for Composable 3D Scenes.

Enforces:
  1. Atomic Element Asset naming & metadata contract (snake_case, category, model_type, bounds).
  2. Strict paradigm rule: only "point_cloud" and "voxel_3d" allowed (zero solid polygon meshes).
  3. Anti-Monolith & Motion-Appropriateness Lint:
       - Static architecture/terrain/prop layers should not be forced into fluid/flame motions.
       - Multi-object scenes should decompose static structure from dynamic FX/characters.
       - Every scene assembly must have >= 1 active dynamic layer (or explicit camera choreography)
         so the frame is alive while static foundations stay rock-solid.
"""
import re
from typing import Any

from motion.motions import MOTION_CATALOG

ELEMENT_ID_RE = re.compile(r"^[a-z][a-z0-9_]{2,63}$")

ALLOWED_MODEL_TYPES = ("point_cloud", "voxel_3d")

ELEMENT_CATEGORIES = (
    "architecture",   # 建筑/祭坛/石柱/拱门/底座（默认 static）
    "terrain",        # 山脉/地面/水域基底/地形（默认 static）
    "prop",           # 器皿/火盆/权杖/经卷底座/静态道具（默认 static）
    "fx_fire",        # 火焰/圣火/岩浆（默认 flame_rise）
    "fx_particle",    # 火星/微尘/星尘/光点流（默认 ascend_shimmer）
    "fx_energy",      # 光环/星环/雷电/能量场/波纹（默认 vortex_spin / harmonic_wave / heartbeat_pulse）
    "fx_fluid",       # 水流/河流/丝带/烟雾（默认 ribbon_flow / harmonic_wave）
    "character_part", # 人物躯干/羽翼/披风/光环等独立可动部件（默认 figure_walk_sway / wing_flap）
    "symbol",         # 徽章/星盘/太阳轮/神圣几何（默认 solar_precession / levitate_orbit）
)

STATIC_RECOMMENDED_CATEGORIES = ("architecture", "terrain", "prop")

FLUID_OR_FLAME_MOTIONS = {"flame_rise", "ribbon_flow", "wing_flap", "ascend_shimmer"}


def validate_element_meta(meta: dict[str, Any], strict: bool = True) -> list[str]:
    """Validate an atomic reusable element's metadata dictionary."""
    errors: list[str] = []
    eid = meta.get("element_id", "")
    if not isinstance(eid, str) or not ELEMENT_ID_RE.match(eid):
        errors.append(
            f"Invalid element_id={eid!r}: must match ^[a-z][a-z0-9_]{{2,63}}$ (snake_case)."
        )

    mt = meta.get("model_type", "")
    if mt not in ALLOWED_MODEL_TYPES:
        errors.append(f"Element {eid}: model_type={mt!r} must be one of {ALLOWED_MODEL_TYPES}.")

    cat = meta.get("category", "")
    if cat not in ELEMENT_CATEGORIES:
        errors.append(f"Element {eid}: category={cat!r} must be one of {ELEMENT_CATEGORIES}.")

    dm = meta.get("default_motion", "static")
    valid_motions = set(MOTION_CATALOG.keys()) | {"static", "none"}
    if dm not in valid_motions:
        errors.append(f"Element {eid}: default_motion={dm!r} is not in MOTION_CATALOG or 'static'.")

    pivot = meta.get("pivot", "bottom_center")
    if pivot not in ("bottom_center", "center", "custom"):
        errors.append(f"Element {eid}: pivot={pivot!r} must be 'bottom_center', 'center', or 'custom'.")

    if strict and errors:
        raise ValueError("Element Metadata Validation Failed:\n  - " + "\n  - ".join(errors))
    return errors


def validate_scene_assembly(
    scene_cfg: dict[str, Any],
    store: Any = None,
    strict: bool = False,
) -> dict[str, list[str]]:
    """
    Validate a composable scene assembly dictionary (containing 'layers': [...]).
    Returns {"errors": [...], "warnings": [...]}.
    If strict=True and errors exist, raises ValueError.
    """
    errors: list[str] = []
    warnings: list[str] = []

    layers = scene_cfg.get("layers")
    if not isinstance(layers, list) or len(layers) == 0:
        errors.append("Scene assembly must define a non-empty 'layers' list.")
        if strict:
            raise ValueError("Scene Assembly Validation Failed:\n  - " + "\n  - ".join(errors))
        return {"errors": errors, "warnings": warnings}

    valid_motions = set(MOTION_CATALOG.keys()) | {"static", "none"}
    seen_layer_ids = set()
    dynamic_count = 0
    static_count = 0

    for idx, layer in enumerate(layers):
        lid = layer.get("layer_id", f"layer_{idx}")
        if lid in seen_layer_ids:
            errors.append(f"Duplicate layer_id={lid!r} in scene assembly.")
        seen_layer_ids.add(lid)

        eid = layer.get("element_id", "")
        if not eid:
            errors.append(f"Layer {lid!r} is missing required 'element_id'.")
        elif store is not None and not store.exists(eid):
            errors.append(f"Layer {lid!r} references missing element_id={eid!r} (not found in asset store).")

        motion = layer.get("motion", "static")
        if motion not in valid_motions:
            errors.append(f"Layer {lid!r}: invalid motion={motion!r}.")
        elif motion in ("static", "none"):
            static_count += 1
        else:
            dynamic_count += 1

        # Transform validation
        tr = layer.get("transform", {})
        if tr:
            for k in ("pos", "rot_deg", "scale"):
                if k in tr:
                    val = tr[k]
                    if k == "scale" and isinstance(val, (int, float)):
                        if val <= 0:
                            errors.append(f"Layer {lid!r}: transform.scale must be > 0.")
                    elif not (isinstance(val, (list, tuple)) and len(val) == 3):
                        errors.append(f"Layer {lid!r}: transform.{k} must be a 3-element [x, y, z] list.")

        # Anti-monolith & motion-appropriateness lint
        if store is not None and eid and store.exists(eid):
            meta = store.get_meta(eid)
            cat = meta.get("category", "")
            if cat in STATIC_RECOMMENDED_CATEGORIES and motion in FLUID_OR_FLAME_MOTIONS:
                warnings.append(
                    f"Layer {lid!r} ({eid}, category={cat}) uses fluid/flame motion={motion!r}. "
                    f"Architectural/prop bases should usually use motion='static' while FX layers move independently."
                )

    if len(layers) == 1:
        warnings.append(
            "Scene has only 1 layer (potential monolith). Consider decomposing into independent "
            "static base + dynamic subject/FX elements for reusability and clean motion separation."
        )
    if dynamic_count == 0:
        warnings.append(
            "All layers in this scene are 'static'. Add at least one dynamic FX/subject layer "
            "(e.g., flame_rise, ascend_shimmer, wing_flap) so the scene feels alive."
        )

    if strict and errors:
        raise ValueError("Scene Assembly Validation Failed:\n  - " + "\n  - ".join(errors))
    return {"errors": errors, "warnings": warnings}


INTERACTION_VISUAL_TYPES = ("light_beam", "energy_arc", "ripple_ring", "chain_bind", "orbit_stream")


def validate_scene_interactions(scene_cfg: dict[str, Any]) -> dict[str, list[str]]:
    """Validate separated objects, subject designation, and object-to-object interactions (v0.1.1)."""
    errors: list[str] = []
    warnings: list[str] = []
    layers = scene_cfg.get("layers") or []
    known_ids = set()
    has_subject = bool(scene_cfg.get("subject"))
    for idx, layer in enumerate(layers):
        lid = str(layer.get("layer_id") or layer.get("object_id") or f"{layer.get('element_id', 'obj')}_{idx}")
        known_ids.add(lid)
        if layer.get("label"):
            known_ids.add(str(layer["label"]).strip())
        if layer.get("is_subject") or layer.get("role") == "subject":
            has_subject = True

    if len(layers) >= 2 and not has_subject:
        warnings.append(
            "Multi-object scene has no designated 'subject' (role='subject' or scene.subject). "
            "Specify a focal subject so the engine can apply scale/brightness/halo prominence."
        )

    for i, inter in enumerate(scene_cfg.get("interactions") or []):
        src = str(inter.get("from", "")).strip()
        dst = str(inter.get("to", "")).strip()
        vt = str(inter.get("visual_type", "light_beam")).strip().lower()
        if src not in known_ids:
            errors.append(f"Interaction #{i}: 'from'={src!r} not found in scene objects/layers.")
        if dst not in known_ids:
            errors.append(f"Interaction #{i}: 'to'={dst!r} not found in scene objects/layers.")
        if vt not in INTERACTION_VISUAL_TYPES:
            errors.append(f"Interaction #{i}: visual_type={vt!r} must be one of {INTERACTION_VISUAL_TYPES}.")

    return {"errors": errors, "warnings": warnings}
