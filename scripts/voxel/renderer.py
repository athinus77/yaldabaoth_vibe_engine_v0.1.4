#!/usr/bin/env python3
"""
High-Definition Watertight 3D Voxel Renderer (Minecraft / MagicaVoxel Standard · v6.2).
Features:
  - True 3D projected solid cubes (3 camera-facing faces per voxel via exact 3D cube corners)
  - Zero-gap watertight adjacent seams (1.04x micro-overlap eliminates sub-pixel cracks)
  - Authentic 3-face directional lighting (bright top 1.18x, lit front 0.98x, shaded side 0.68x)
  - Opaque solid compositing (OPERATOR_OVER) + subtle atmospheric bloom
  - 6 High-Interaction Voxel-Native 3D Transitions:
      flythrough | voxel_drop_stack | voxel_layer_print | voxel_explode_assemble |
      voxel_flip_construct | voxel_vortex_coalesce
      (plus full aliases: burst / flip / morph / cascade / slice / dissolve)
  - 6 Voxel-Native Visual Effects (`effects: [...]` or `voxelEffect`):
      sunbeam_shafts | block_edge_glow | ember_sparks | scanline_blueprint |
      rim_firelight | ambient_mist
"""
import math
from pathlib import Path
import cairo
import cv2
import numpy as np

from .models import build_voxel_model
from motion.motions import apply_motion, infer_motion_for_scene
from scene_graph.compositor import compose_scene_layers

W, H = 1280, 720
_NOISE_CACHE = {}

VOXEL_TRANSITIONS = (
    "flythrough",
    "voxel_drop_stack",
    "voxel_layer_print",
    "voxel_explode_assemble",
    "voxel_flip_construct",
    "voxel_vortex_coalesce",
)

VOXEL_EFFECTS = (
    "sunbeam_shafts",
    "block_edge_glow",
    "ember_sparks",
    "scanline_blueprint",
    "rim_firelight",
    "ambient_mist",
)


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _ease_out(u: float) -> float:
    u = _clamp(u)
    return 1.0 - (1.0 - u) ** 3


def _ease_in_out(u: float) -> float:
    u = _clamp(u)
    return u * u * (3.0 - 2.0 * u)


def _hex_to_bgr(hex_color: str):
    h = (hex_color or "#F59E0B").lstrip("#")
    return (int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16))


def parse_voxel_transition(raw_text: str) -> str:
    t = (raw_text or "").lower()
    if "drop" in t or "天降" in t or "筑城" in t or "cascade" in t or "坍塌" in t:
        return "voxel_drop_stack"
    if "print" in t or "打印" in t or "slice" in t or "切片" in t:
        return "voxel_layer_print"
    if "explode" in t or "炸裂" in t or "burst" in t or "爆炸" in t:
        return "voxel_explode_assemble"
    if "flip" in t or "翻转" in t:
        return "voxel_flip_construct"
    if "vortex" in t or "凝块" in t or "morph" in t or "流形" in t or "旋涡" in t:
        return "voxel_vortex_coalesce"
    if "fly" in t or "穿行" in t:
        return "flythrough"
    return "flythrough"


def _get_noise(n: int, seed: int = 77):
    k = (n, seed)
    if k not in _NOISE_CACHE:
        rng = np.random.default_rng(seed)
        ang = rng.uniform(0, math.tau, n).astype(np.float32)
        rad = rng.uniform(0.45, 1.75, n).astype(np.float32)
        dy = rng.uniform(0.9, 2.4, n).astype(np.float32)
        delay = rng.uniform(0.0, 0.40, n).astype(np.float32)
        _NOISE_CACHE[k] = (ang, rad, dy, delay)
    return _NOISE_CACHE[k]


def _draw_3d_grid(buf: np.ndarray, R: np.ndarray, cam_z: float, fov: float, y_floor: float = -0.66, alpha: float = 0.45):
    overlay = np.zeros_like(buf)
    col = (int(48 * alpha), int(118 * alpha), int(182 * alpha))
    for k in range(-6, 7):
        v = k * 0.28
        for p0, p1 in (
            (np.array([v, y_floor, -1.68], np.float32), np.array([v, y_floor, 1.68], np.float32)),
            (np.array([-1.68, y_floor, v], np.float32), np.array([1.68, y_floor, v], np.float32)),
        ):
            q0 = R @ p0; q1 = R @ p1
            z0 = cam_z - q0[2]; z1 = cam_z - q1[2]
            if z0 < 0.35 or z1 < 0.35:
                continue
            sx0 = int(W * 0.5 + (q0[0] / z0) * fov); sy0 = int(H * 0.54 - (q0[1] / z0) * fov)
            sx1 = int(W * 0.5 + (q1[0] / z1) * fov); sy1 = int(H * 0.54 - (q1[1] / z1) * fov)
            cv2.line(overlay, (sx0, sy0), (sx1, sy1), col, 1, cv2.LINE_AA)
    cv2.add(buf, overlay, dst=buf)


def _draw_watertight_3d_cubes(
    buf: np.ndarray,
    mask_buf: np.ndarray,
    pts_cam: np.ndarray,
    col_rgb_f: np.ndarray,
    R: np.ndarray,
    cam_z: float,
    fov: float,
    voxel_size: float,
):
    """
    True 3D projected solid Minecraft/MagicaVoxel cube renderer.
    Projects the 3 camera-facing quad faces of each voxel cube using exact rotated
    cube-corner offsets (+4% seam overlap so adjacent cubes have ZERO pixel gaps).
    """
    if len(pts_cam) == 0:
        return

    h = float(voxel_size) * 0.52
    cam_dir_world = R.T @ np.array([0.0, 0.0, 1.0], dtype=np.float32)
    sx_dir = 1.0 if cam_dir_world[0] >= 0.0 else -1.0
    sy_dir = 1.0 if cam_dir_world[1] >= 0.0 else -1.0
    sz_dir = 1.0 if cam_dir_world[2] >= 0.0 else -1.0

    ex = R[:, 0] * h
    ey = R[:, 1] * h
    ez = R[:, 2] * h

    def _face_offsets(axis: str):
        if axis == "y":
            fy = sy_dir * ey
            return np.stack([fy - ex - ez, fy + ex - ez, fy + ex + ez, fy - ex + ez], axis=0)
        elif axis == "x":
            fx = sx_dir * ex
            return np.stack([fx - ey - ez, fx + ey - ez, fx + ey + ez, fx - ey + ez], axis=0)
        else:
            fz = sz_dir * ez
            return np.stack([fz - ex - ey, fz + ex - ey, fz + ex + ey, fz - ex + ey], axis=0)

    offs_y = _face_offsets("y")
    offs_x = _face_offsets("x")
    offs_z = _face_offsets("z")

    def _project_quads(offs: np.ndarray) -> np.ndarray:
        c3 = pts_cam[:, None, :] + offs[None, :, :]
        cz = np.maximum(0.25, cam_z - c3[:, :, 2])
        inv = fov / cz
        px = W * 0.5 + c3[:, :, 0] * inv
        py = H * 0.54 - c3[:, :, 1] * inv
        return np.stack([px, py], axis=-1).astype(np.int32)

    q_y = _project_quads(offs_y)
    q_x = _project_quads(offs_x)
    q_z = _project_quads(offs_z)

    y_mul = 1.18 if sy_dir > 0 else 0.54
    z_mul = 0.98 if sz_dir > 0 else 0.78
    x_mul = 0.72 if sx_dir > 0 else 0.66

    c_y = np.clip(col_rgb_f * y_mul * 255.0, 0, 255).astype(np.uint8)
    c_z = np.clip(col_rgb_f * z_mul * 255.0, 0, 255).astype(np.uint8)
    c_x = np.clip(col_rgb_f * x_mul * 255.0, 0, 255).astype(np.uint8)

    # Fast path: draw 3 faces into buf only, then derive exact solid mask in 0.3ms via NumPy!
    for i in range(len(pts_cam)):
        cv2.fillConvexPoly(buf, q_x[i], (int(c_x[i, 2]), int(c_x[i, 1]), int(c_x[i, 0])), lineType=cv2.LINE_8)
        cv2.fillConvexPoly(buf, q_z[i], (int(c_z[i, 2]), int(c_z[i, 1]), int(c_z[i, 0])), lineType=cv2.LINE_8)
        cv2.fillConvexPoly(buf, q_y[i], (int(c_y[i, 2]), int(c_y[i, 1]), int(c_y[i, 0])), lineType=cv2.LINE_8)
    mask_buf[:] = (buf.max(axis=2) > 0).astype(np.uint8) * 255


def _apply_voxel_post_effects(
    buf_bgr: np.ndarray,
    mask_buf: np.ndarray,
    effects: list[str],
    accent_hex: str,
    t_sec: float,
    impact: float,
    R: np.ndarray,
    cam_z: float,
    fov: float,
) -> np.ndarray:
    """Apply Minecraft/MagicaVoxel-native post-processing visual effects."""
    out = buf_bgr.copy()
    abgr = _hex_to_bgr(accent_hex)

    if "sunbeam_shafts" in effects:
        # Volumetric Minecraft-shader diagonal sunbeams from top-right
        rays = np.zeros_like(out)
        for k, (x_top, w_beam, alpha_b) in enumerate([(820, 120, 0.14), (1040, 150, 0.12), (620, 95, 0.09)]):
            sway = int(math.sin(t_sec * 0.8 + k * 1.4) * 24)
            poly = np.array([
                [x_top + sway, 0],
                [x_top + w_beam + sway, 0],
                [x_top - 320 + w_beam + sway, H],
                [x_top - 380 + sway, H],
            ], dtype=np.int32)
            c_beam = (int(abgr[0] * alpha_b * 1.6), int(abgr[1] * alpha_b * 1.6), int(abgr[2] * alpha_b * 1.6))
            cv2.fillConvexPoly(rays, poly, c_beam, lineType=cv2.LINE_AA)
        rays = cv2.GaussianBlur(rays, (0, 0), sigmaX=28.0, sigmaY=28.0)
        out = cv2.add(out, rays)

    if "block_edge_glow" in effects:
        # Crisp luminous rim outline tracing the HD voxel silhouette
        edges = cv2.Canny(mask_buf, 80, 200)
        edges = cv2.dilate(edges, np.ones((2, 2), np.uint8), iterations=1)
        glow_edge = np.zeros_like(out)
        glow_edge[edges > 0] = abgr
        glow_edge = cv2.GaussianBlur(glow_edge, (0, 0), sigmaX=3.5, sigmaY=3.5)
        out = cv2.addWeighted(out, 1.0, glow_edge, 0.65 + impact * 0.25, 0)

    if "ember_sparks" in effects:
        # Crisp floating 3D mini voxel ember cubes rising above the scene
        rng = np.random.default_rng(909)
        n_sp = 26
        base_ang = rng.uniform(0, math.tau, n_sp)
        base_rad = rng.uniform(0.18, 0.72, n_sp)
        base_ph = rng.uniform(0.0, 1.0, n_sp)
        sp_col = (min(255, int(abgr[0] * 0.6 + 110)), min(255, int(abgr[1] * 0.7 + 90)), min(255, int(abgr[2] * 0.8 + 80)))
        for k in range(n_sp):
            ph = (base_ph[k] + t_sec * (0.18 + (k % 4) * 0.04)) % 1.0
            a = base_ang[k] + ph * 1.8
            p3 = np.array([base_rad[k] * math.cos(a), -0.35 + ph * 1.35, base_rad[k] * math.sin(a)], dtype=np.float32)
            q = R @ p3
            z = cam_z - q[2]
            if z < 0.4:
                continue
            sx = int(W * 0.5 + (q[0] / z) * fov)
            sy = int(H * 0.54 - (q[1] / z) * fov)
            sz = 2 if (k % 3 != 0) else 3
            if 6 <= sx < W - 6 and 6 <= sy < H - 6:
                fade = math.sin(ph * math.pi)
                c_s = (int(sp_col[0] * fade), int(sp_col[1] * fade), int(sp_col[2] * fade))
                cv2.rectangle(out, (sx - sz, sy - sz), (sx + sz, sy + sz), c_s, -1)

    if "ambient_mist" in effects:
        # Subtle deep-space lower horizon mist enhancing monumental scale
        mist = np.zeros_like(out)
        y_band = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
        fog_w = np.clip((y_band - 0.58) / 0.42, 0.0, 1.0) ** 1.8
        mist[:, :, 0] = (fog_w * (abgr[0] * 0.16 + 18)).astype(np.uint8)
        mist[:, :, 1] = (fog_w * (abgr[1] * 0.16 + 14)).astype(np.uint8)
        mist[:, :, 2] = (fog_w * (abgr[2] * 0.16 + 12)).astype(np.uint8)
        out = cv2.add(out, mist)

    return out



def _auto_frame_voxel(xyz: np.ndarray, target_rx: float = 1.18, target_ry: float = 0.64) -> np.ndarray:
    """Center and uniformly fit a 3D voxel scene into the 16:9 safe viewport stage."""
    if len(xyz) < 4:
        return xyz
    p_lo = np.percentile(xyz, 1.0, axis=0).astype(np.float32)
    p_hi = np.percentile(xyz, 99.0, axis=0).astype(np.float32)
    center = 0.5 * (p_lo + p_hi)
    half = np.maximum(0.5 * (p_hi - p_lo), 1e-4)
    horiz_r = max(float(half[0]), float(half[2]))
    vert_r = float(half[1])
    fit_scale = min(1.0, target_rx / max(horiz_r, 1e-4), target_ry / max(vert_r, 1e-4))
    return ((xyz - center[None, :]) * fit_scale).astype(np.float32)


def render_voxel_scene(ctx: cairo.Context, v_cfg: dict, st: dict, proj_root: Path):
    """Main entry point called by render_video.py when visual_type == 'voxel_3d'."""
    model_name = v_cfg.get("model", "voxel_sacred_flame")
    accent_hex = v_cfg.get("accent", "#F59E0B")
    seed = int(v_cfg.get("seed", 42))
    voxel_size = float(v_cfg.get("voxelSize", v_cfg.get("quantizeStep", 0.02)))
    max_voxels = int(v_cfg.get("maxVoxels", 18000))

    raw_fx = v_cfg.get("effects") or v_cfg.get("voxelEffect") or []
    effects = [raw_fx] if isinstance(raw_fx, str) else list(raw_fx)

    beat_f = float(st.get("beat_f", 1.0))
    progress = float(st.get("progress", 0.0))
    t_sec = float(st.get("t", 0.0))
    impact = float(st.get("impact", 0.0))

    is_composable = bool(v_cfg.get("layers"))
    if is_composable:
        vox = compose_scene_layers(
            v_cfg["layers"],
            t_sec=t_sec,
            beat_f=beat_f,
            impact=impact,
            store_dir=v_cfg.get("storeDir"),
            quantize_step=voxel_size,
            interactions=v_cfg.get("interactions"),
            subject_id=v_cfg.get("subject"),
            subject_highlight=v_cfg.get("subject_highlight"),
        )
        xyz = vox["xyz"]
        rgb = vox["rgb"]
        if len(xyz) > max_voxels:
            idx = np.linspace(0, len(xyz) - 1, max_voxels).astype(np.int32)
            xyz = xyz[idx].copy()
            rgb = rgb[idx].copy()
        else:
            xyz = xyz.copy()
            rgb = rgb.copy()
    else:
        vox = build_voxel_model(model_name, accent_hex=accent_hex, seed=seed, max_voxels=max_voxels)
        xyz = vox["xyz"].copy()
        rgb = vox["rgb"].copy()

    if v_cfg.get("autoFrame", True) and len(xyz) >= 4:
        xyz = _auto_frame_voxel(xyz)
    if v_cfg.get("buildSec") is not None:
        build_raw = _clamp(t_sec / max(0.25, float(v_cfg["buildSec"])))
    else:
        build_raw = _clamp((beat_f - 1.0) / 6.33)
    trans = v_cfg.get("transitionType") or parse_voxel_transition(v_cfg.get("transition", ""))
    # Map short aliases to canonical voxel-native transitions
    alias_map = {
        "cascade": "voxel_drop_stack",
        "slice": "voxel_layer_print",
        "burst": "voxel_explode_assemble",
        "flip": "voxel_flip_construct",
        "morph": "voxel_vortex_coalesce",
    }
    trans = alias_map.get(trans, trans)

    yaw_from = math.radians(float(v_cfg.get("yawFrom", -24.0)))
    yaw_to = math.radians(float(v_cfg.get("yawTo", 24.0)))
    pitch_from = math.radians(float(v_cfg.get("pitchFrom", 16.0)))
    pitch_to = math.radians(float(v_cfg.get("pitchTo", 22.0)))
    cam_z_from = float(v_cfg.get("camDistFrom", 3.25))
    cam_z_to = float(v_cfg.get("camDistTo", 2.75))
    fov = float(v_cfg.get("fov", 780.0))

    ang_n, rad_n, dy_n, delay_n = _get_noise(len(xyz), seed + 17)

    # 6 High-Interaction Voxel-Native 3D Transitions
    if trans == "voxel_drop_stack":
        # Minecraft-style bottom-to-top rain-and-lock stacking by height layer
        y_min, y_max = float(xyz[:, 1].min()), float(xyz[:, 1].max())
        y_norm = (xyz[:, 1] - y_min) / max(0.1, y_max - y_min)
        u_blk = np.clip((build_raw * 1.45 - y_norm * 0.55) / 0.45, 0.0, 1.0)
        u_drop = 1.0 - (1.0 - u_blk) ** 3
        xyz[:, 1] += (1.0 - u_drop) * 1.95
        keep = u_blk > 0.02
        xyz = xyz[keep]; rgb = rgb[keep]
    elif trans == "voxel_layer_print":
        # 3D voxel printer: builds solid layer-by-layer from bottom with glowing laser scan plane
        y_min, y_max = float(xyz[:, 1].min()), float(xyz[:, 1].max())
        scan_y = y_min + (y_max - y_min + 0.16) * _ease_out(build_raw)
        keep = xyz[:, 1] <= scan_y
        xyz = xyz[keep]; rgb = rgb[keep]
        if build_raw < 0.96 and len(xyz) > 0:
            edge = np.exp(-((xyz[:, 1] - scan_y) / 0.045) ** 2)
            rgb = np.clip(rgb + edge[:, None] * np.array([0.45, 0.90, 1.0], np.float32), 0.0, 1.0)
    elif trans == "voxel_explode_assemble":
        # 3D spatial chunks explode outward from center and magnetically snap into watertight grid!
        chunk_id = (
            np.floor(xyz[:, 0] / 0.18).astype(np.int32) * 73
            + np.floor(xyz[:, 1] / 0.18).astype(np.int32) * 151
            + np.floor(xyz[:, 2] / 0.18).astype(np.int32) * 283
        )
        c_ang = (chunk_id % 360) * (math.tau / 360.0)
        c_elev = (((chunk_id // 7) % 100) / 100.0 - 0.35) * 1.6
        inv = (1.0 - _ease_out(build_raw)) ** 2
        xyz[:, 0] += np.cos(c_ang) * 1.35 * inv
        xyz[:, 1] += c_elev * 1.15 * inv
        xyz[:, 2] += np.sin(c_ang) * 1.35 * inv
        rgb = np.clip(rgb * (0.45 + 0.55 * _ease_out(build_raw)) + inv * 0.35, 0.0, 1.0)
    elif trans == "voxel_flip_construct":
        # Entire HD voxel monument flips 90 deg along 3D Y/X axis into place
        fu = _ease_out(build_raw)
        yaw_from += math.radians(92.0) * (1.0 - fu)
        pitch_from += math.radians(24.0) * (1.0 - fu)
        rgb *= (0.35 + 0.65 * fu)
    elif trans == "voxel_vortex_coalesce":
        # Blocks spiral inward on a 3D vortex orbit and lock seamlessly onto the integer grid
        vu = _ease_out(build_raw)
        inv = 1.0 - vu
        swirl = inv * 2.6
        ca, sa = np.cos(swirl + xyz[:, 1] * 1.8 * inv), np.sin(swirl + xyz[:, 1] * 1.8 * inv)
        nx = xyz[:, 0] * ca - xyz[:, 2] * sa
        nz = xyz[:, 0] * sa + xyz[:, 2] * ca
        xyz[:, 0] = nx * (1.0 + 0.75 * inv)
        xyz[:, 2] = nz * (1.0 + 0.75 * inv)
        xyz[:, 1] += inv * 0.45
        rgb = np.clip(rgb * (0.35 + 0.65 * vu), 0.0, 1.0)
    else:  # flythrough
        fly_u = _ease_out(build_raw)
        cam_z_from = cam_z_from + 2.4 * (1.0 - fly_u)
        rgb *= (0.30 + 0.70 * fly_u)

    # Pre-projection per-voxel lighting effects
    if "scanline_blueprint" in effects and len(xyz) > 0:
        y_min, y_max = float(xyz[:, 1].min()), float(xyz[:, 1].max())
        scan_y = y_min + ((t_sec * 0.45) % 1.0) * max(0.2, y_max - y_min)
        band = np.exp(-((xyz[:, 1] - scan_y) / 0.055) ** 2)
        rgb = np.clip(rgb + band[:, None] * np.array([0.38, 0.85, 1.0], np.float32), 0.0, 1.0)

    if "rim_firelight" in effects and len(xyz) > 0:
        y_min, y_max = float(xyz[:, 1].min()), float(xyz[:, 1].max())
        low_w = 1.0 - np.clip((xyz[:, 1] - y_min) / max(0.2, y_max - y_min), 0.0, 1.0)
        fire_boost = (low_w ** 1.6) * (0.28 + 0.14 * impact)
        rgb = np.clip(rgb + fire_boost[:, None] * np.array([1.0, 0.55, 0.12], np.float32), 0.0, 1.0)

    if not is_composable:
        v_motion = v_cfg.get("motion") or infer_motion_for_scene(model_name, v_cfg.get("headline", ""), v_cfg.get("subline", ""))
        xyz, rgb = apply_motion(
            xyz, rgb,
            t_sec=t_sec,
            impact=impact,
            motion=v_motion,
            strength=float(v_cfg.get("motionStrength", 0.95)),
            speed=float(v_cfg.get("motionSpeed", 1.0)),
            quantize_step=voxel_size,
        )

    cam_prog = _clamp(t_sec / max(0.25, float(v_cfg["camEndSec"]))) if v_cfg.get("camEndSec") is not None else progress
    cu = _ease_in_out(cam_prog)
    yaw = yaw_from + (yaw_to - yaw_from) * cu
    pitch = pitch_from + (pitch_to - pitch_from) * cu
    cam_z = cam_z_from + (cam_z_to - cam_z_from) * cu

    cy_a, sy_a = math.cos(yaw), math.sin(yaw)
    cp_a, sp_a = math.cos(pitch), math.sin(pitch)
    Ry = np.array([[cy_a, 0, sy_a], [0, 1, 0], [-sy_a, 0, cy_a]], np.float32)
    Rx = np.array([[1, 0, 0], [0, cp_a, -sp_a], [0, sp_a, cp_a]], np.float32)
    R = Rx @ Ry

    pts = xyz @ R.T
    dz = cam_z - pts[:, 2]
    valid = dz > 0.45
    pts = pts[valid]; rgb_v = rgb[valid]; dz = dz[valid]

    order = np.argsort(-dz)
    pts = pts[order]; rgb_v = rgb_v[order]; dz = dz[order]

    fog = np.clip(1.16 - dz * 0.065, 0.52, 1.04).astype(np.float32)
    col_f = np.clip(rgb_v * fog[:, None], 0.0, 1.0)

    buf_bgr = np.zeros((H, W, 3), dtype=np.uint8)
    mask_buf = np.zeros((H, W), dtype=np.uint8)
    _draw_watertight_3d_cubes(buf_bgr, mask_buf, pts, col_f, R, cam_z, fov, voxel_size=voxel_size)
    grid_bgr = np.zeros((H, W, 3), dtype=np.uint8)
    _draw_3d_grid(grid_bgr, R, cam_z, fov, y_floor=-0.66, alpha=0.42)
    bg_only = (mask_buf == 0)
    buf_bgr[bg_only] = grid_bgr[bg_only]
    if effects:
        buf_bgr = _apply_voxel_post_effects(buf_bgr, mask_buf, effects, accent_hex, t_sec, impact, R, cam_z, fov)

    glow = cv2.GaussianBlur(buf_bgr, (0, 0), sigmaX=3.0, sigmaY=3.0)
    out_bgr = cv2.addWeighted(buf_bgr, 1.0, glow, 0.22 + impact * 0.06, 0)

    alpha = np.maximum(mask_buf, np.clip(out_bgr.max(axis=2).astype(np.int32) * 2, 0, 255).astype(np.uint8))
    bgra = np.empty((H, W, 4), dtype=np.uint8)
    bgra[:, :, 0] = (out_bgr[:, :, 0].astype(np.uint16) * alpha // 255).astype(np.uint8)
    bgra[:, :, 1] = (out_bgr[:, :, 1].astype(np.uint16) * alpha // 255).astype(np.uint8)
    bgra[:, :, 2] = (out_bgr[:, :, 2].astype(np.uint16) * alpha // 255).astype(np.uint8)
    bgra[:, :, 3] = alpha

    surf = cairo.ImageSurface.create_for_data(bgra, cairo.FORMAT_ARGB32, W, H, W * 4)
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_OVER)
    ctx.set_source_surface(surf, 0, 0)
    ctx.paint()
    ctx.restore()
