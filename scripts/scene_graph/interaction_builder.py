#!/usr/bin/env python3
"""
Object-Interaction & Subject-Highlight 3D Point-Cloud Builder
for 亚达巴多-vibe引擎v0.1.1 (Yaldabaoth-Vibe Engine v0.1.1).

Turns structured script declarations directly into live 3D point-cloud geometry:
  1. Subject Highlighting (`build_subject_halo`):
     - Crown halo, ground ring, or double-orbit aura around the designated scene subject.
     - Works alongside compositor scale_boost, brightness_boost, size_boost, and dim_others.
  2. Object-to-Object Interactions (`build_interaction_cloud`):
     - `light_beam`   : Conical sacred beam / gaze ray from `from` -> `to` + impact glow
                        (e.g., 太一 凝视 水面 -> 一道光柱).
     - `energy_arc`   : Parabolic luminous stream between `from` and `to`
                        (e.g., 犹大 与 耶稣 交谈 -> 思想/启示光流).
     - `ripple_ring`  : Concentric expanding rings at target `to` (水面涟漪 / 圣言波纹).
     - `chain_bind`   : Twin-helix binding chain connecting `from` -> `to` (执政官束缚).
     - `orbit_stream` : Inclined orbital particle stream around `to` (星穹环绕/从属).
"""
from __future__ import annotations

import math
from typing import Any, Dict, Tuple

import numpy as np

INTERACTION_VISUAL_TYPES = (
    "light_beam",
    "energy_arc",
    "ripple_ring",
    "chain_bind",
    "orbit_stream",
)


def _parse_rgb(color: Any, default: Tuple[float, float, float] = (1.0, 0.88, 0.56)) -> np.ndarray:
    if isinstance(color, str) and color.startswith("#") and len(color.lstrip("#")) == 6:
        h = color.lstrip("#")
        return np.array(
            [int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0],
            dtype=np.float32,
        )
    if isinstance(color, (list, tuple)) and len(color) == 3:
        arr = np.array(color, dtype=np.float32)
        if float(arr.max()) > 1.0:
            arr = arr / 255.0
        return np.clip(arr, 0.0, 1.0)
    return np.array(default, dtype=np.float32)


def compute_object_anchor(xyz: np.ndarray) -> Dict[str, np.ndarray]:
    """Compute canonical 3D anchor points for a separated scene object."""
    if len(xyz) == 0:
        z = np.zeros(3, dtype=np.float32)
        return {"center": z, "min": z, "max": z, "top": z, "bottom": z, "extent": np.ones(3, dtype=np.float32)}
    mn = xyz.min(axis=0).astype(np.float32)
    mx = xyz.max(axis=0).astype(np.float32)
    center = 0.5 * (mn + mx)
    extent = np.maximum(mx - mn, 0.15)
    top = np.array([center[0], mx[1], center[2]], dtype=np.float32)
    bottom = np.array([center[0], mn[1], center[2]], dtype=np.float32)
    return {
        "center": center,
        "min": mn,
        "max": mx,
        "top": top,
        "bottom": bottom,
        "extent": extent,
    }


def _orthonormal_basis(direction: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    norm = float(np.linalg.norm(direction))
    if norm < 1e-6:
        d = np.array([0.0, -1.0, 0.0], dtype=np.float32)
    else:
        d = (direction / norm).astype(np.float32)
    ref = np.array([0.0, 1.0, 0.0], dtype=np.float32) if abs(float(d[1])) < 0.92 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
    u = np.cross(d, ref)
    u /= max(float(np.linalg.norm(u)), 1e-6)
    v = np.cross(d, u)
    return d, u.astype(np.float32), v.astype(np.float32)


def build_subject_halo(
    anchor: Dict[str, np.ndarray],
    highlight_cfg: Dict[str, Any] | None = None,
    t_sec: float = 0.0,
    impact: float = 0.0,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate a luminous 3D point-cloud halo/aura around the designated scene subject."""
    cfg = highlight_cfg or {}
    if not cfg.get("halo_ring", True):
        return (
            np.zeros((0, 3), dtype=np.float32),
            np.zeros((0, 3), dtype=np.float32),
            np.zeros((0,), dtype=np.float32),
        )

    style = str(cfg.get("halo_style", "double_orbit"))
    col = _parse_rgb(cfg.get("halo_color", "#FFE28A"))
    n_pts = int(cfg.get("halo_points", 320))
    rad_scale = float(cfg.get("halo_radius_scale", 0.62))
    pulse = 1.0 + 0.08 * math.sin(t_sec * 3.2) + 0.12 * float(impact)

    center = anchor["center"]
    ext = anchor["extent"]
    base_r = max(float(ext[0]), float(ext[2]), 0.35) * rad_scale * pulse

    pts_list = []
    cols_list = []
    sz_list = []

    # 1. Crown / back-halo ring (classic sacred/subject spotlight halo)
    if style in ("crown", "double_orbit", "halo"):
        n1 = max(80, n_pts // 2 if style == "double_orbit" else n_pts)
        ang = np.linspace(0.0, 2.0 * math.pi, n1, endpoint=False, dtype=np.float32) + t_sec * 0.9
        r_crown = base_r * 0.72
        y_crown = float(anchor["top"][1]) + float(ext[1]) * 0.08
        x = center[0] + r_crown * np.cos(ang)
        z = center[2] + r_crown * np.sin(ang)
        y = np.full_like(x, y_crown) + 0.03 * float(ext[1]) * np.sin(ang * 3.0 + t_sec * 2.0)
        pts_list.append(np.stack([x, y, z], axis=1))
        shimmer = 0.82 + 0.18 * np.sin(ang * 4.0 - t_sec * 4.0)
        cols_list.append(np.clip(col[None, :] * shimmer[:, None], 0.0, 1.0))
        sz_list.append(np.full(n1, 1.65 + 0.35 * float(impact), dtype=np.float32))

    # 2. Ground focus ring (instantly anchors the subject's position in the scene)
    if style in ("ground_ring", "double_orbit"):
        n2 = max(80, n_pts // 2 if style == "double_orbit" else n_pts)
        ang = np.linspace(0.0, 2.0 * math.pi, n2, endpoint=False, dtype=np.float32) - t_sec * 0.6
        r_gnd = base_r * 1.12
        y_gnd = float(anchor["bottom"][1]) + 0.02
        x = center[0] + r_gnd * np.cos(ang)
        z = center[2] + r_gnd * np.sin(ang)
        y = np.full_like(x, y_gnd)
        pts_list.append(np.stack([x, y, z], axis=1))
        cols_list.append(np.clip(np.tile(col, (n2, 1)) * 0.92, 0.0, 1.0))
        sz_list.append(np.full(n2, 1.45, dtype=np.float32))

    return (
        np.concatenate(pts_list, axis=0).astype(np.float32),
        np.concatenate(cols_list, axis=0).astype(np.float32),
        np.concatenate(sz_list, axis=0).astype(np.float32),
    )


def build_interaction_cloud(
    inter: Dict[str, Any],
    anchor_map: Dict[str, Dict[str, np.ndarray]],
    t_sec: float = 0.0,
    impact: float = 0.0,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Synthesize 3D point-cloud geometry for an object-to-object interaction declared in the script.
    Example: {"from": "太一", "to": "水面", "relation": "凝视", "visual_type": "light_beam"}
    """
    empty = (
        np.zeros((0, 3), dtype=np.float32),
        np.zeros((0, 3), dtype=np.float32),
        np.zeros((0,), dtype=np.float32),
    )
    src_key = str(inter.get("from", "")).strip()
    dst_key = str(inter.get("to", "")).strip()
    if src_key not in anchor_map or dst_key not in anchor_map:
        return empty

    a_src = anchor_map[src_key]
    a_dst = anchor_map[dst_key]
    p0 = a_src["center"].copy()
    p1 = a_dst["center"].copy()

    # Optional anchor overrides: center / top / bottom
    src_part = str(inter.get("from_anchor", "center"))
    dst_part = str(inter.get("to_anchor", "center"))
    if src_part in a_src:
        p0 = a_src[src_part].copy()
    if dst_part in a_dst:
        p1 = a_dst[dst_part].copy()

    vtype = str(inter.get("visual_type", "light_beam")).strip().lower()
    col = _parse_rgb(inter.get("color", "#FFE49E"))
    intensity = float(inter.get("intensity", 1.0))
    n_pts = int(inter.get("points", 640))

    diff = p1 - p0
    dist = max(float(np.linalg.norm(diff)), 0.25)
    d, u, v = _orthonormal_basis(diff)

    rng = np.random.default_rng(abs(hash((src_key, dst_key, vtype))) % (2**31 - 1))

    if vtype == "light_beam":
        # Conical beam + flowing light motes + target reflection disc
        n_cone = int(n_pts * 0.75)
        n_disc = max(40, n_pts - n_cone)

        s = rng.random(n_cone, dtype=np.float32)
        s_flow = (s + t_sec * 0.22) % 1.0
        theta = rng.uniform(0.0, 2.0 * math.pi, n_cone).astype(np.float32)
        r0 = float(inter.get("start_radius", 0.08))
        r1 = float(inter.get("end_radius", max(0.32, float(a_dst["extent"][0]) * 0.35)))
        rad = (r0 * (1.0 - s_flow) + r1 * s_flow) * np.sqrt(rng.uniform(0.15, 1.0, n_cone).astype(np.float32))

        pts_cone = (
            p0[None, :]
            + (s_flow * dist)[:, None] * d[None, :]
            + (rad * np.cos(theta))[:, None] * u[None, :]
            + (rad * np.sin(theta))[:, None] * v[None, :]
        )
        bright = np.clip((1.15 - 0.35 * s_flow) * intensity * (1.0 + 0.15 * impact), 0.25, 1.45)
        cols_cone = np.clip(col[None, :] * bright[:, None], 0.0, 1.0)
        sz_cone = np.full(n_cone, 1.45, dtype=np.float32)

        # Target impact shimmer disc (e.g., light hitting water surface)
        d_ang = np.linspace(0.0, 2.0 * math.pi, n_disc, endpoint=False, dtype=np.float32) + t_sec * 1.4
        d_rad = r1 * (0.45 + 0.55 * ((np.arange(n_disc, dtype=np.float32) / n_disc + t_sec * 0.4) % 1.0))
        pts_disc = (
            p1[None, :]
            + (d_rad * np.cos(d_ang))[:, None] * u[None, :]
            + (d_rad * np.sin(d_ang))[:, None] * v[None, :]
        )
        cols_disc = np.clip(np.tile(col, (n_disc, 1)) * (1.1 * intensity), 0.0, 1.0)
        sz_disc = np.full(n_disc, 1.65, dtype=np.float32)

        return (
            np.concatenate([pts_cone, pts_disc], axis=0).astype(np.float32),
            np.concatenate([cols_cone, cols_disc], axis=0).astype(np.float32),
            np.concatenate([sz_cone, sz_disc], axis=0).astype(np.float32),
        )

    if vtype == "energy_arc":
        # Parabolic dialogue / revelation stream from `from` to `to`
        s = np.linspace(0.0, 1.0, n_pts, dtype=np.float32)
        arch_h = float(inter.get("arch_height", max(0.45, dist * 0.28)))
        up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        spiral_ang = s * 14.0 - t_sec * 4.5
        tube_r = float(inter.get("radius", 0.07)) * (0.4 + 0.6 * np.sin(s * math.pi))
        pts = (
            p0[None, :] * (1.0 - s)[:, None]
            + p1[None, :] * s[:, None]
            + (4.0 * arch_h * s * (1.0 - s))[:, None] * up[None, :]
            + (tube_r * np.cos(spiral_ang))[:, None] * u[None, :]
            + (tube_r * np.sin(spiral_ang))[:, None] * v[None, :]
        )
        wave = 0.65 + 0.35 * np.sin(s * 12.0 - t_sec * 5.0)
        cols = np.clip(col[None, :] * (wave * intensity)[:, None], 0.0, 1.0)
        sz = (1.2 + 0.7 * wave).astype(np.float32)
        return pts.astype(np.float32), cols.astype(np.float32), sz

    if vtype == "ripple_ring":
        # Expanding concentric ripples centered on destination `to` (e.g., water surface)
        rings = int(inter.get("rings", 4))
        per_ring = max(40, n_pts // rings)
        pts_l, col_l, sz_l = [], [], []
        max_r = float(inter.get("max_radius", max(0.8, float(a_dst["extent"][0]) * 0.65)))
        for k in range(rings):
            phase = ((k / rings) + t_sec * 0.35) % 1.0
            r = 0.12 + max_r * phase
            ang = np.linspace(0.0, 2.0 * math.pi, per_ring, endpoint=False, dtype=np.float32)
            x = p1[0] + r * np.cos(ang)
            z = p1[2] + r * np.sin(ang)
            y = np.full_like(x, p1[1]) + 0.03 * np.sin(ang * 6.0 + t_sec * 3.0)
            pts_l.append(np.stack([x, y, z], axis=1))
            fade = (1.0 - 0.65 * phase) * intensity
            col_l.append(np.clip(np.tile(col, (per_ring, 1)) * fade, 0.0, 1.0))
            sz_l.append(np.full(per_ring, 1.5 - 0.4 * phase, dtype=np.float32))
        return (
            np.concatenate(pts_l, axis=0).astype(np.float32),
            np.concatenate(col_l, axis=0).astype(np.float32),
            np.concatenate(sz_l, axis=0).astype(np.float32),
        )

    if vtype == "chain_bind":
        # Twin-helix catenary binding chain from `from` -> `to`
        half = max(60, n_pts // 2)
        s = np.linspace(0.0, 1.0, half, dtype=np.float32)
        sag = float(inter.get("sag", dist * 0.12))
        up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        pts_l = []
        for sign in (1.0, -1.0):
            ang = s * 22.0 + (0.0 if sign > 0 else math.pi)
            r = 0.055
            p_strand = (
                p0[None, :] * (1.0 - s)[:, None]
                + p1[None, :] * s[:, None]
                - (4.0 * sag * s * (1.0 - s))[:, None] * up[None, :]
                + (r * np.cos(ang))[:, None] * u[None, :]
                + (r * np.sin(ang))[:, None] * v[None, :]
            )
            pts_l.append(p_strand)
        pts = np.concatenate(pts_l, axis=0).astype(np.float32)
        cols = np.clip(np.tile(col, (len(pts), 1)) * intensity, 0.0, 1.0).astype(np.float32)
        sz = np.full(len(pts), 1.35, dtype=np.float32)
        return pts, cols, sz

    # orbit_stream
    ang = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False, dtype=np.float32) + t_sec * 1.1
    r = float(inter.get("radius", max(0.6, float(a_dst["extent"][0]) * 0.75)))
    tilt = math.radians(float(inter.get("tilt_deg", 22.0)))
    x = p1[0] + r * np.cos(ang)
    y = p1[1] + r * np.sin(ang) * math.sin(tilt)
    z = p1[2] + r * np.sin(ang) * math.cos(tilt)
    pts = np.stack([x, y, z], axis=1).astype(np.float32)
    cols = np.clip(np.tile(col, (n_pts, 1)) * intensity, 0.0, 1.0).astype(np.float32)
    sz = np.full(n_pts, 1.4, dtype=np.float32)
    return pts, cols, sz
