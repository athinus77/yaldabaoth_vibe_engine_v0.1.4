#!/usr/bin/env python3
"""
Per-Layer Transform, Independent Motion, Subject-Highlight & Object-Interaction Compositor
for 亚达巴多-vibe引擎v0.1.1 (Yaldabaoth-Vibe Engine v0.1.1).

Each layer (separated scene object) in a scene assembly:
  1. Loads its atomic reusable element from ElementAssetStore (cached in RAM).
  2. Applies ONLY its own independent 3D motion (e.g., 'static' for stone altar,
     'flame_rise' for sacred flame, 'ascend_shimmer' for floating embers).
  3. Applies subject highlighting (`role == "subject"` / `is_subject` / `subject_id`):
     - `scale_boost` (larger subject), `brightness_boost` (brighter subject),
       `size_boost` (crisper particles), `halo_ring` (3D luminous aura/halo),
       and optional `dim_others` on non-subject layers.
  4. Tracks each object's live 3D anchor and synthesizes declared `interactions`
     (e.g., 太一 -> 水面: 凝视 [light_beam]) directly into the 3D scene cloud.
  5. Merges all active layers, halos, and interactions into one clean (xyz, rgb, size) frame cloud.
"""
import math
from pathlib import Path
from typing import Any

import numpy as np

from motion.motions import apply_motion
from .asset_store import ElementAssetStore
from .interaction_builder import (
    build_interaction_cloud,
    build_subject_halo,
    compute_object_anchor,
)

_STORE_SINGLETONS: dict[str, ElementAssetStore] = {}


def _hex_rgb(hex_str: str) -> np.ndarray:
    h = hex_str.lstrip("#")
    return np.array([int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0], dtype=np.float32)


def apply_layer_transform(xyz: np.ndarray, transform: dict[str, Any] | None) -> np.ndarray:
    """Apply scale -> XYZ Euler rotation (degrees) -> translation to (N, 3) float32 points."""
    if not transform or len(xyz) == 0:
        return xyz
    out = xyz.copy()

    # 1. Scale
    sc = transform.get("scale", 1.0)
    if isinstance(sc, (int, float)):
        if abs(float(sc) - 1.0) > 1e-6:
            out *= float(sc)
    elif isinstance(sc, (list, tuple)) and len(sc) == 3:
        out *= np.array(sc, dtype=np.float32)[None, :]

    # 2. Rotation (degrees: [rx, ry, rz])
    rot = transform.get("rot_deg")
    if rot and any(abs(float(a)) > 1e-5 for a in rot):
        rx, ry, rz = [math.radians(float(a)) for a in rot]
        cx, sx = math.cos(rx), math.sin(rx)
        cy, sy = math.cos(ry), math.sin(ry)
        cz, sz = math.cos(rz), math.sin(rz)
        Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float32)
        Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float32)
        Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float32)
        R = Rz @ Ry @ Rx
        out = out @ R.T

    # 3. Translation ([tx, ty, tz])
    pos = transform.get("pos")
    if pos and any(abs(float(p)) > 1e-6 for p in pos):
        out += np.array(pos, dtype=np.float32)[None, :]

    return out


def compose_scene_layers(
    layers: list[dict[str, Any]],
    t_sec: float,
    beat_f: float = 1.0,
    impact: float = 0.0,
    store_dir: Path | str | None = None,
    quantize_step: float = 0.0,
    return_per_layer: bool = False,
    interactions: list[dict[str, Any]] | None = None,
    subject_id: str | None = None,
    subject_highlight: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Evaluate all separated object layers in a composable 3D scene with isolated per-layer motion,
    automatic subject highlighting (larger/brighter/halo), and 3D object-interaction geometry!
    """
    skey = str(Path(store_dir).resolve()) if store_dir else "__default__"
    store = _STORE_SINGLETONS.get(skey)
    if store is None:
        store = ElementAssetStore(store_dir)
        _STORE_SINGLETONS[skey] = store

    # Detect whether this scene explicitly declares a focal subject
    has_explicit_subject = bool(subject_id) or any(
        layer.get("is_subject") or layer.get("role") == "subject" for layer in layers
    )
    default_sh = subject_highlight or {}
    dim_others = float(default_sh.get("dim_others", 0.78)) if has_explicit_subject else 1.0

    xyz_parts: list[np.ndarray] = []
    rgb_parts: list[np.ndarray] = []
    sz_parts: list[np.ndarray] = []
    per_layer_debug: dict[str, dict[str, Any]] = {}
    anchor_map: dict[str, dict[str, np.ndarray]] = {}

    for idx, layer in enumerate(layers):
        if layer.get("visible", True) is False:
            continue
        enter_b = layer.get("enter_beat")
        exit_b = layer.get("exit_beat")
        if enter_b is not None and beat_f < float(enter_b):
            continue
        if exit_b is not None and beat_f > float(exit_b):
            continue

        eid = layer["element_id"]
        lid = str(layer.get("layer_id") or layer.get("object_id") or f"{eid}_{idx}")
        label = str(layer.get("label", "")).strip()
        is_subj = bool(
            layer.get("is_subject")
            or layer.get("role") == "subject"
            or (subject_id and (lid == subject_id or label == subject_id))
        )

        elem = store.load_element(eid)
        l_xyz = elem["xyz"].copy()
        l_rgb = elem["rgb"].copy()
        l_sz = elem["size"].copy()

        # Optional color tint override
        accent = layer.get("accent")
        tint_strength = float(layer.get("tintStrength", 0.45))
        if accent:
            a_col = _hex_rgb(accent)
            l_rgb = np.clip(l_rgb * (1.0 - tint_strength) + a_col[None, :] * tint_strength, 0.0, 1.0)

        # Subject vs. non-subject prominence feedback into 3D modeling
        tr = dict(layer.get("transform") or {})
        sh_cfg = {**default_sh, **(layer.get("subject_highlight") or {})}
        if is_subj:
            scale_boost = float(sh_cfg.get("scale_boost", 1.25))
            bright_boost = float(sh_cfg.get("brightness_boost", 1.40))
            size_boost = float(sh_cfg.get("size_boost", 1.15))

            base_sc = tr.get("scale", 1.0)
            if isinstance(base_sc, (int, float)):
                tr["scale"] = float(base_sc) * scale_boost
            elif isinstance(base_sc, (list, tuple)) and len(base_sc) == 3:
                tr["scale"] = [float(s) * scale_boost for s in base_sc]

            l_rgb = np.clip(l_rgb * bright_boost, 0.0, 1.0)
            l_sz = l_sz * size_boost
        elif has_explicit_subject and layer.get("role") not in ("environment", "fx"):
            l_rgb = np.clip(l_rgb * dim_others, 0.0, 1.0)

        # INDEPENDENT PER-LAYER MOTION (static layers remain 100% motionless!)
        motion = layer.get("motion", elem["meta"].get("default_motion", "static"))
        m_strength = float(layer.get("motionStrength", 1.0))
        m_speed = float(layer.get("motionSpeed", 1.0))
        if motion not in ("static", "none") and m_strength > 1e-4:
            l_xyz, l_rgb = apply_motion(
                l_xyz,
                l_rgb,
                t_sec=t_sec,
                impact=impact,
                motion=motion,
                strength=m_strength,
                speed=m_speed,
                quantize_step=quantize_step,
            )

        # Apply per-layer 3D placement transform
        l_xyz = apply_layer_transform(l_xyz, tr)

        # Record live 3D anchor for interaction synthesis & subject halo
        anchor = compute_object_anchor(l_xyz)
        anchor_map[lid] = anchor
        if label:
            anchor_map[label] = anchor

        xyz_parts.append(l_xyz)
        rgb_parts.append(l_rgb)
        sz_parts.append(l_sz)

        # Synthesize subject 3D halo/aura directly into scene cloud
        if is_subj and sh_cfg.get("halo_ring", True):
            h_xyz, h_rgb, h_sz = build_subject_halo(anchor, sh_cfg, t_sec=t_sec, impact=impact)
            if len(h_xyz) > 0:
                xyz_parts.append(h_xyz)
                rgb_parts.append(h_rgb)
                sz_parts.append(h_sz)

        if return_per_layer:
            per_layer_debug[lid] = {
                "xyz": l_xyz,
                "rgb": l_rgb,
                "motion": motion,
                "is_subject": is_subj,
                "anchor": anchor,
            }

    # Synthesize declared object-to-object interactions into 3D point clouds
    if interactions:
        for inter in interactions:
            i_xyz, i_rgb, i_sz = build_interaction_cloud(inter, anchor_map, t_sec=t_sec, impact=impact)
            if len(i_xyz) > 0:
                xyz_parts.append(i_xyz)
                rgb_parts.append(i_rgb)
                sz_parts.append(i_sz)

    if not xyz_parts:
        out = {
            "xyz": np.zeros((1, 3), dtype=np.float32),
            "rgb": np.zeros((1, 3), dtype=np.float32),
            "size": np.ones((1,), dtype=np.float32),
        }
    else:
        out = {
            "xyz": np.concatenate(xyz_parts, axis=0),
            "rgb": np.concatenate(rgb_parts, axis=0),
            "size": np.concatenate(sz_parts, axis=0),
        }
    if return_per_layer:
        out["layers_out"] = per_layer_debug
        out["anchors"] = anchor_map
    return out
