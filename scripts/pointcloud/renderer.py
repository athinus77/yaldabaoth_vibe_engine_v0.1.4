#!/usr/bin/env python3
"""
High-Speed NumPy + OpenCV 3D Holographic Point-Cloud Renderer (v6.3 / v7.0 + 3D Lights).
Upgraded Features:
  - Exact configurable pointSize (default 4.00), edge feather (default 2.0), and glow (default 0.4)
  - Soft-edge radial-Gaussian feathered glowing orbs ("边缘虚化 + 柔和发光")
  - Native 3D Lighting System (`point_light` + `area_light`):
      * Real 3D distance/directional illumination on point-cloud particles
      * Volumetric screen-space 3D point-light star flares & soft area-light canopy washes
  - Deep-Space Camera Flythrough ('flythrough') with 3D starfield warp & dynamic banking/dive
  - 3D Explosion Dispersion ('burst'), Dimension Flip ('flip'), Gravitational Morph ('morph')
"""
import math
from pathlib import Path
import cairo
import cv2
import numpy as np

from .image_reconstruct import image_to_pointcloud
from .procedural import generate_procedural_cloud, infer_preset_from_script
from .hd_humanoid import sample_humanoid_pointcloud
from .unique_scene_models import build_unique_scene_cloud
from motion.motions import apply_motion, infer_motion_for_scene
from scene_graph.compositor import compose_scene_layers

try:
    from voxel.models import VOXEL_MODEL_CATALOG, resolve_voxel_model_name, _hex_rgb as _vox_hex_rgb
except Exception:
    VOXEL_MODEL_CATALOG = {}
    resolve_voxel_model_name = None
    _vox_hex_rgb = None

W, H = 1280, 720
HW, HH = W // 2, H // 2
_SEED_NOISE_CACHE = {}
_KERNEL_CACHE = {}
_DENSE_CLOUD_CACHE = {}
_STARFIELD_CACHE = None
_SCRATCH_MAX = np.zeros((H, W, 3), dtype=np.float32)
_SCRATCH_ADD = np.zeros((H, W, 3), dtype=np.float32)
_SCRATCH_LIGHT_HALF = np.zeros((HH, HW, 3), dtype=np.float32)
_SCRATCH_BGRA = np.empty((H, W, 4), dtype=np.uint8)
_SCRATCH_BGRA[:, :, 3] = 255
_HALF_GX, _HALF_GY = np.meshgrid(
    np.arange(HW, dtype=np.float32),
    np.arange(HH, dtype=np.float32),
)


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _ease_out_cubic(u: float) -> float:
    u = _clamp(u)
    return 1.0 - (1.0 - u) ** 3


def _ease_in_out(u: float) -> float:
    u = _clamp(u)
    return u * u * (3.0 - 2.0 * u)


def _hex_to_rgb_arr(hex_str: str) -> np.ndarray:
    h = (hex_str or "#FFFFFF").lstrip("#")
    if len(h) != 6:
        return np.array([1.0, 1.0, 1.0], dtype=np.float32)
    return np.array(
        [int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0],
        dtype=np.float32,
    )


def _get_noise(n: int, seed: int = 101):
    key = (n, seed)
    if key not in _SEED_NOISE_CACHE:
        rng = np.random.default_rng(seed)
        ang = rng.uniform(0, math.tau, n).astype(np.float32)
        rad = rng.uniform(0.7, 2.6, n).astype(np.float32)
        dy = rng.uniform(-1.3, 1.3, n).astype(np.float32)
        delay = rng.uniform(0.0, 0.32, n).astype(np.float32)
        u = rng.uniform(-1.0, 1.0, n).astype(np.float32)
        s = np.sqrt(np.maximum(0.0, 1.0 - u * u))
        dir3 = np.stack([s * np.cos(ang), u, s * np.sin(ang)], axis=-1).astype(np.float32)
        speed = rng.uniform(1.1, 3.2, n).astype(np.float32)
        _SEED_NOISE_CACHE[key] = (ang, rad, dy, delay, dir3, speed)
    return _SEED_NOISE_CACHE[key]


def _get_starfield():
    """Cached deep-space 3D starfield for cinematic flythrough warp & depth parallax."""
    global _STARFIELD_CACHE
    if _STARFIELD_CACHE is None:
        rng = np.random.default_rng(2026)
        n = 520
        x = rng.uniform(-5.5, 5.5, n).astype(np.float32)
        y = rng.uniform(-3.4, 3.4, n).astype(np.float32)
        z = rng.uniform(0.2, 9.5, n).astype(np.float32)
        b = rng.uniform(0.35, 0.95, n).astype(np.float32)
        tint = np.stack([
            b * rng.uniform(0.85, 1.0, n),
            b * rng.uniform(0.88, 1.0, n),
            b * rng.uniform(0.95, 1.05, n),
        ], axis=-1).astype(np.float32)
        _STARFIELD_CACHE = (np.stack([x, y, z], axis=-1), np.clip(tint, 0.0, 1.0))
    return _STARFIELD_CACHE


def _get_feathered_offsets(point_size: float, feather: float):
    """Precompute circular radial-Gaussian feathered kernel offsets (dy, dx, weight)."""
    radius = max(1, min(4, int(round(point_size * 0.52))))
    key = (radius, round(point_size, 2), round(feather, 2))
    if key not in _KERNEL_CACHE:
        offsets = []
        r_eff = max(1.0, point_size * 0.55)
        sigma = max(0.55, r_eff / max(0.7, 0.85 + feather * 0.38))
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                d_px = math.sqrt(dx * dx + dy * dy)
                d_norm = d_px / (r_eff + 0.35)
                if d_norm <= 1.0:
                    radial = max(0.0, 1.0 - d_norm) ** max(0.5, feather)
                    gauss = math.exp(-(d_px * d_px) / (2.0 * sigma * sigma))
                    w = 0.45 * radial + 0.55 * gauss * (1.0 - d_norm * 0.65)
                    if w > 0.03:
                        offsets.append((dy, dx, float(w)))
        _KERNEL_CACHE[key] = (radius, offsets)
    return _KERNEL_CACHE[key]


def _dense_cloud_from_voxel_catalog(model_name: str, accent_hex: str, num_points: int, seed: int):
    key = (model_name, accent_hex, int(num_points), int(seed))
    if key in _DENSE_CLOUD_CACHE:
        return _DENSE_CLOUD_CACHE[key]

    resolved = resolve_voxel_model_name(model_name) if resolve_voxel_model_name else None
    if resolved and resolved in VOXEL_MODEL_CATALOG:
        rng = np.random.default_rng(seed)
        accent = _vox_hex_rgb(accent_hex)
        raw_xyz, raw_rgb = VOXEL_MODEL_CATALOG[resolved](rng, accent)
        n_raw = len(raw_xyz)
        if n_raw == 0:
            raw_xyz = np.zeros((1, 3), dtype=np.float32)
            raw_rgb = np.ones((1, 3), dtype=np.float32)
            n_raw = 1
        idx = rng.integers(0, n_raw, size=num_points)
        xyz = raw_xyz[idx].astype(np.float32) + rng.normal(0.0, 0.014, (num_points, 3)).astype(np.float32)
        rgb = np.clip(raw_rgb[idx].astype(np.float32) * rng.uniform(0.88, 1.12, (num_points, 1)).astype(np.float32), 0.0, 1.0)
        sz = rng.uniform(0.75, 1.28, num_points).astype(np.float32)
        out = {"xyz": xyz, "rgb": rgb, "size": sz}
        _DENSE_CLOUD_CACHE[key] = out
        return out
    return generate_procedural_cloud("sacred_flame", num_points=num_points, accent_hex=accent_hex, seed=seed)


def _resolve_cloud(cfg: dict, proj_root: Path, accent_hex: str, num_points: int, seed: int):
    mode = cfg.get("mode", "procedural")
    if mode == "image" and cfg.get("imagePath"):
        img_p = Path(cfg["imagePath"])
        if not img_p.is_absolute():
            img_p = proj_root / img_p
        return image_to_pointcloud(
            str(img_p),
            num_points=num_points,
            depth_mode=cfg.get("depthMode", "hybrid"),
            depth_strength=float(cfg.get("depthStrength", 0.58)),
            depth_map_path=cfg.get("depthMapPath", ""),
            min_luma=float(cfg.get("minLuma", 0.04)),
            seed=seed,
        )
    if mode == "unique_v5" and cfg.get("uniqueId"):
        return build_unique_scene_cloud(cfg["uniqueId"], accent_hex, num_points, seed)
    if mode == "zoro_cloud" and cfg.get("model"):
        return _dense_cloud_from_voxel_catalog(cfg["model"], accent_hex, num_points, seed)
    preset = cfg.get("preset") or infer_preset_from_script(
        cfg.get("headline", ""), cfg.get("subline", ""), cfg.get("highlight", "")
    )
    return generate_procedural_cloud(preset=preset, num_points=num_points, accent_hex=accent_hex, seed=seed)


def _match_counts(cloud_a: dict, cloud_b: dict):
    na, nb = len(cloud_a["xyz"]), len(cloud_b["xyz"])
    if na == nb:
        return cloud_a, cloud_b
    n = min(na, nb)
    return (
        {"xyz": cloud_a["xyz"][:n], "rgb": cloud_a["rgb"][:n], "size": cloud_a["size"][:n]},
        {"xyz": cloud_b["xyz"][:n], "rgb": cloud_b["rgb"][:n], "size": cloud_b["size"][:n]},
    )


def _apply_3d_lighting_to_points(
    xyz: np.ndarray,
    rgb: np.ndarray,
    lights: list,
    impact: float,
    fade: float,
) -> np.ndarray:
    """Apply real 3D point_light and area_light illumination onto point-cloud RGB."""
    if not lights or len(xyz) == 0:
        return rgb
    pulse = 1.0 + impact * 0.22
    lit_accum = np.zeros_like(rgb, dtype=np.float32)

    for lt in lights:
        ltype = lt.get("type", "point_light")
        lpos = np.asarray(lt.get("pos", [0.0, 0.2, 0.0]), dtype=np.float32)
        lcol = _hex_to_rgb_arr(lt.get("color", "#FFFFFF"))
        intensity = float(lt.get("intensity", 1.0)) * pulse * fade
        radius = max(0.25, float(lt.get("radius", 1.0)))

        diff = xyz - lpos[None, :]
        dist2 = np.sum(diff * diff, axis=1)
        dist = np.sqrt(dist2 + 1e-6)
        atten = np.clip(1.0 - dist / (radius * 1.45), 0.0, 1.0)
        atten = atten * atten

        if ltype == "area_light":
            norm = np.asarray(lt.get("normal", [0.0, -1.0, 0.0]), dtype=np.float32)
            n_len = float(np.linalg.norm(norm))
            if n_len > 1e-5:
                norm = norm / n_len
            proj = np.sum(diff * norm[None, :], axis=1) / (dist + 1e-4)
            # Soft wrapped half-space wash so front-facing side glows strongly and rim stays luminous
            dir_factor = np.clip(0.32 + 0.68 * np.clip(proj, -0.35, 1.0), 0.12, 1.0)
            weight = atten * dir_factor * (intensity * 0.42)
        else:
            weight = atten * (intensity * 0.52)

        lit_accum += weight[:, None] * lcol[None, :]

    # Preserve base point color while boosting & tinting illuminated regions cleanly
    out = rgb * (0.78 + lit_accum * 0.65) + lit_accum * 0.26
    return np.clip(out, 0.0, 1.35).astype(np.float32)


def _render_volumetric_lights(
    acc_add: np.ndarray,
    lights: list,
    R: np.ndarray,
    cam_z: float,
    fov: float,
    impact: float,
    fade: float,
):
    """Render soft volumetric 3D point_light star flares and area_light canopy washes at half-res."""
    if not lights or fade < 0.02:
        return
    _SCRATCH_LIGHT_HALF.fill(0.0)
    pulse = 1.0 + impact * 0.26
    any_drawn = False

    for lt in lights:
        ltype = lt.get("type", "point_light")
        lpos = np.asarray(lt.get("pos", [0.0, 0.2, 0.0]), dtype=np.float32)
        lcol = _hex_to_rgb_arr(lt.get("color", "#FFFFFF"))
        intensity = float(lt.get("intensity", 1.0)) * pulse * fade
        radius = max(0.3, float(lt.get("radius", 1.0)))

        p_rot = R @ lpos
        dz = cam_z - float(p_rot[2])
        if dz < 0.4:
            continue
        inv_z = fov / dz
        cx = (W * 0.5 + float(p_rot[0]) * inv_z) * 0.5
        cy = (H * 0.53 - float(p_rot[1]) * inv_z) * 0.5

        if ltype == "point_light":
            rad_px = max(24.0, min(210.0, radius * inv_z * 0.26))
            x0 = max(0, int(cx - rad_px * 2.2))
            x1 = min(HW, int(cx + rad_px * 2.2) + 1)
            y0 = max(0, int(cy - rad_px * 2.2))
            y1 = min(HH, int(cy + rad_px * 2.2) + 1)
            if x1 <= x0 or y1 <= y0:
                continue
            dx = _HALF_GX[y0:y1, x0:x1] - cx
            dy = _HALF_GY[y0:y1, x0:x1] - cy
            d2 = dx * dx + dy * dy
            s_core = max(4.0, rad_px * 0.16)
            s_halo = max(14.0, rad_px * 0.68)
            core = np.exp(-d2 / (2.0 * s_core * s_core))
            halo = np.exp(-d2 / (2.0 * s_halo * s_halo))
            # Delicate 4-point star flare spikes for sacred/hero point lights
            spike_h = np.exp(-(dy * dy) / (2.0 * (s_core * 0.35) ** 2)) * np.exp(-(dx * dx) / (2.0 * (rad_px * 0.85) ** 2))
            spike_v = np.exp(-(dx * dx) / (2.0 * (s_core * 0.35) ** 2)) * np.exp(-(dy * dy) / (2.0 * (rad_px * 0.85) ** 2))
            mask = (core * 0.55 + halo * 0.22 + (spike_h + spike_v) * 0.18) * min(1.8, intensity * 0.62)
            _SCRATCH_LIGHT_HALF[y0:y1, x0:x1] += mask[:, :, None] * lcol[None, None, :]
            any_drawn = True

        elif ltype == "area_light":
            sz = lt.get("size", [1.8, 1.0])
            norm = np.asarray(lt.get("normal", [0.0, -1.0, 0.0]), dtype=np.float32)
            n_rot = R @ norm
            # Shift wash center slightly in the direction the area light shines
            sh_x = float(n_rot[0]) * inv_z * 0.12
            sh_y = -float(n_rot[1]) * inv_z * 0.12
            wcx = cx + sh_x
            wcy = cy + sh_y
            rx = max(70.0, min(380.0, float(sz[0]) * inv_z * 0.28))
            ry = max(50.0, min(260.0, max(float(sz[1]), radius * 0.7) * inv_z * 0.28))
            x0 = max(0, int(wcx - rx * 2.2))
            x1 = min(HW, int(wcx + rx * 2.2) + 1)
            y0 = max(0, int(wcy - ry * 2.2))
            y1 = min(HH, int(wcy + ry * 2.2) + 1)
            if x1 <= x0 or y1 <= y0:
                continue
            dx = (_HALF_GX[y0:y1, x0:x1] - wcx) / rx
            dy = (_HALF_GY[y0:y1, x0:x1] - wcy) / ry
            wash = np.exp(-0.5 * (dx * dx + dy * dy)) * min(1.1, intensity * 0.24)
            _SCRATCH_LIGHT_HALF[y0:y1, x0:x1] += wash[:, :, None] * lcol[None, None, :]
            any_drawn = True

    if any_drawn:
        up = cv2.resize(_SCRATCH_LIGHT_HALF, (W, H), interpolation=cv2.INTER_LINEAR)
        acc_add += up


def _draw_deep_space_stars(buf_f: np.ndarray, t_sec: float, warp_amt: float, roll_rad: float):
    """Render 3D parallax deep-space starfield with warp streaks during flythroughs."""
    stars_xyz, stars_rgb = _get_starfield()
    z_shift = (t_sec * 1.15 + warp_amt * 3.8) % 9.3
    z = (stars_xyz[:, 2] - z_shift) % 9.3 + 0.25
    x = stars_xyz[:, 0]
    y = stars_xyz[:, 1]
    if abs(roll_rad) > 1e-4:
        cr, sr = math.cos(roll_rad), math.sin(roll_rad)
        x, y = x * cr - y * sr, x * sr + y * cr

    fov = 680.0
    sx = (W * 0.5 + (x / z) * fov).astype(np.int32)
    sy = (H * 0.5 - (y / z) * fov).astype(np.int32)
    ok = (sx >= 2) & (sx < W - 2) & (sy >= 2) & (sy < H - 2)
    sx, sy, zv, col = sx[ok], sy[ok], z[ok], stars_rgb[ok]
    fade = np.clip(1.15 - zv * 0.11, 0.15, 0.95).astype(np.float32)

    if warp_amt > 0.08:
        overlay = np.zeros((H, W, 3), dtype=np.uint8)
        cx0, cy0 = W * 0.5, H * 0.5
        streak = 0.06 + warp_amt * 0.22
        for i in range(len(sx)):
            px, py = int(sx[i]), int(sy[i])
            px2 = int(px + (px - cx0) * streak)
            py2 = int(py + (py - cy0) * streak)
            c = (
                int(col[i, 0] * fade[i] * 210),
                int(col[i, 1] * fade[i] * 215),
                int(col[i, 2] * fade[i] * 240),
            )
            cv2.line(overlay, (px, py), (px2, py2), c, 1, cv2.LINE_AA)
        buf_f += overlay.astype(np.float32) * (1.0 / 255.0)
    else:
        c_f = col * fade[:, None] * 0.72
        buf_f[sy, sx] = np.maximum(buf_f[sy, sx], c_f)
        buf_f[sy, sx + 1] = np.maximum(buf_f[sy, sx + 1], c_f * 0.35)
        buf_f[sy + 1, sx] = np.maximum(buf_f[sy + 1, sx], c_f * 0.35)


def _splat_feathered_orbs(
    acc_max: np.ndarray,
    acc_add: np.ndarray,
    sx: np.ndarray,
    sy: np.ndarray,
    col_f: np.ndarray,
    point_size: float,
    feather: float,
    glow: float,
):
    if len(sx) == 0:
        return
    _, offsets = _get_feathered_offsets(point_size, feather)
    add_gain = 0.08 + glow * 0.22
    hot_core = 0.14 + glow * 0.28
    core_col = np.clip(col_f * (1.0 - hot_core) + hot_core * 0.92, 0.0, 1.15)
    for dy, dx, w in offsets:
        yy = sy + dy
        xx = sx + dx
        c = core_col if (dy == 0 and dx == 0) else (col_f * w)
        acc_max[yy, xx] = np.maximum(acc_max[yy, xx], c)
        acc_add[yy, xx] += c * (add_gain * w)



def _auto_frame_cloud(xyz: np.ndarray, target_rx: float = 1.22, target_ry: float = 0.72) -> np.ndarray:
    """
    Center and uniformly fit a 3D point cloud into the 16:9 safe viewport stage
    (between top headline and bottom subtitle) so models never clip off-screen.
    Preserves all relative proportions between subject, secondary objects, halos, and interactions.
    """
    if len(xyz) < 4:
        return xyz
    p_lo = np.percentile(xyz, 1.0, axis=0).astype(np.float32)
    p_hi = np.percentile(xyz, 99.0, axis=0).astype(np.float32)
    center = 0.5 * (p_lo + p_hi)
    half = np.maximum(0.5 * (p_hi - p_lo), 1e-4)
    # Account for Y-axis rotation: horizontal footprint uses max(rx, rz)
    horiz_r = max(float(half[0]), float(half[2]))
    vert_r = float(half[1])
    scale_x = target_rx / max(horiz_r, 1e-4)
    scale_y = target_ry / max(vert_r, 1e-4)
    fit_scale = min(1.0, scale_x, scale_y)
    return ((xyz - center[None, :]) * fit_scale).astype(np.float32)


def render_pointcloud_scene(ctx: cairo.Context, pc_cfg: dict, st: dict, proj_root: Path):
    """
    Main entry point called by render_video.py when visual_type == 'point_cloud'.
    Supports:
      - User-specified pointSize (4.00), feather (2.0), glow (0.4)
      - Native 3D point_light & area_light illumination + volumetric flares/washes
      - Deep-Space Camera Flythrough ('flythrough'), 3D Explosion Burst ('burst'), Flip, Morph
    """
    num_points = int(pc_cfg.get("numPoints", 9000))
    seed = int(pc_cfg.get("seed", 42))
    accent_hex = pc_cfg.get("accent", "#F59E0B")
    point_size = float(pc_cfg.get("pointSize", 4.0))
    feather = float(pc_cfg.get("feather", 2.0))
    glow = float(pc_cfg.get("glow", pc_cfg.get("bloom", 0.4)))
    trans_type = pc_cfg.get("transitionType", "flythrough")
    humanoid_type = pc_cfg.get("humanoid", "")
    lights = pc_cfg.get("lights", [])

    beat_f = float(st.get("beat_f", 1.0))
    total_beats = float(st.get("beats", 9.0))
    progress = float(st.get("progress", 0.0))
    t_sec = float(st.get("t", 0.0))
    impact = float(st.get("impact", 0.0))

    if pc_cfg.get("buildSec") is not None:
        build_raw = _clamp(t_sec / max(0.25, float(pc_cfg["buildSec"])))
    else:
        build_beats = float(pc_cfg.get("buildBeats", min(6.33, max(2.0, total_beats * 0.70))))
        build_raw = _clamp((beat_f - 1.0) / max(0.5, build_beats))
    u_e = _ease_out_cubic(build_raw)

    is_composable = bool(pc_cfg.get("layers"))
    if is_composable:
        cloud = compose_scene_layers(
            pc_cfg["layers"],
            t_sec=t_sec,
            beat_f=beat_f,
            impact=impact,
            store_dir=pc_cfg.get("storeDir"),
            interactions=pc_cfg.get("interactions"),
            subject_id=pc_cfg.get("subject"),
            subject_highlight=pc_cfg.get("subject_highlight"),
        )
    elif humanoid_type:
        cloud = sample_humanoid_pointcloud(
            humanoid_type, accent_hex=accent_hex, num_points=max(num_points, 7600), seed=seed
        )
    else:
        cloud = _resolve_cloud(pc_cfg, proj_root, accent_hex, num_points, seed)
    xyz = cloud["xyz"].copy()
    rgb = cloud["rgb"].copy()
    size = cloud["size"].copy()
    if pc_cfg.get("autoFrame", True) and len(xyz) >= 4:
        xyz = _auto_frame_cloud(
            xyz,
            target_rx=float(pc_cfg.get("autoFrameRx", 1.20)),
            target_ry=float(pc_cfg.get("autoFrameRy", 0.64)),
        )

    prev_xyz = prev_rgb = None
    prev_uid = pc_cfg.get("prevUniqueId")
    prev_model = pc_cfg.get("prevModel")
    if (prev_uid or prev_model) and build_raw < 0.78 and trans_type in ("burst", "morph"):
        prev_cfg = {"mode": "unique_v5", "uniqueId": prev_uid} if prev_uid else {"mode": "zoro_cloud", "model": prev_model}
        p_cloud = _resolve_cloud(prev_cfg, proj_root, pc_cfg.get("prevAccent", accent_hex), min(4500, num_points), seed - 1)
        prev_xyz = p_cloud["xyz"].copy()
        prev_rgb = p_cloud["rgb"].copy()

    yaw_from = math.radians(float(pc_cfg.get("yawFrom", -26.0)))
    yaw_to = math.radians(float(pc_cfg.get("yawTo", 26.0)))
    pitch_from = math.radians(float(pc_cfg.get("pitchFrom", 14.0)))
    pitch_to = math.radians(float(pc_cfg.get("pitchTo", 6.0)))
    cam_z_from = float(pc_cfg.get("camDistFrom", 3.45))
    cam_z_to = float(pc_cfg.get("camDistTo", 2.55))
    fov = float(pc_cfg.get("fov", 760.0))

    if pc_cfg.get("camEndSec") is not None:
        cam_prog = _clamp(t_sec / max(0.25, float(pc_cfg["camEndSec"])))
    else:
        cam_prog = progress
    cam_u = _ease_in_out(cam_prog)
    yaw = yaw_from + (yaw_to - yaw_from) * cam_u
    pitch = pitch_from + (pitch_to - pitch_from) * cam_u + math.sin(cam_prog * math.pi) * 0.08
    roll = math.sin(cam_prog * math.pi) * math.radians(5.5 if (seed % 2 == 0) else -5.5)
    cam_z = cam_z_from + (cam_z_to - cam_z_from) * cam_u
    warp_amt = 0.0
    light_fade = 1.0

    ang_n, rad_n, dy_n, delay_n, dir3_n, spd_n = _get_noise(len(xyz), seed + 19)

    if trans_type == "flythrough":
        dive = (1.0 - u_e) ** 1.65
        cam_z = cam_z + dive * 4.6
        roll += math.sin(build_raw * math.pi) * math.radians(9.5 if (seed % 2 == 0) else -9.5)
        warp_amt = max(0.0, 1.0 - build_raw * 1.25)
        xyz[:, 2] += dive * 0.85
        rgb *= (0.28 + 0.72 * u_e)
        light_fade = _clamp(0.25 + 0.75 * u_e)

    elif trans_type == "burst":
        inv = (1.0 - u_e) ** 1.5
        xyz = xyz + dir3_n * (spd_n[:, None] * inv * 1.55)
        sw_ang = inv * 1.85
        ca, sa = math.cos(sw_ang), math.sin(sw_ang)
        nx = xyz[:, 0] * ca - xyz[:, 2] * sa
        nz = xyz[:, 0] * sa + xyz[:, 2] * ca
        xyz[:, 0], xyz[:, 2] = nx, nz
        rgb *= (0.22 + 0.78 * u_e)
        cam_z += math.sin(build_raw * math.pi) * 0.75
        light_fade = _clamp(0.20 + 0.80 * u_e)
        if prev_xyz is not None:
            _, _, _, _, p_dir3, p_spd = _get_noise(len(prev_xyz), seed + 77)
            exp_t = _clamp(build_raw / 0.72)
            prev_xyz = prev_xyz + p_dir3 * (p_spd[:, None] * (exp_t ** 1.25) * 3.4)
            prev_rgb = prev_rgb * ((1.0 - exp_t) ** 1.4)

    elif trans_type == "flip":
        flip_ang = (1.0 - u_e) * math.pi
        yaw += flip_ang
        cam_z += math.sin(u_e * math.pi) * 1.1
        light_fade = _clamp(0.30 + 0.70 * u_e)

    elif trans_type == "morph" and prev_xyz is not None and not humanoid_type:
        c_a, c_b = _match_counts({"xyz": prev_xyz, "rgb": prev_rgb, "size": size[:len(prev_xyz)]},
                                 {"xyz": xyz, "rgb": rgb, "size": size})
        m_u = _ease_in_out(build_raw)
        swirl = math.sin(m_u * math.pi) * 0.75
        xyz = c_a["xyz"] * (1.0 - m_u) + c_b["xyz"] * m_u
        if swirl > 1e-3:
            ang_m = swirl * (0.8 + np.linalg.norm(xyz[:, [0, 2]], axis=1))
            ca, sa = np.cos(ang_m), np.sin(ang_m)
            xyz[:, 0], xyz[:, 2] = xyz[:, 0] * ca - xyz[:, 2] * sa, xyz[:, 0] * sa + xyz[:, 2] * ca
        rgb = c_a["rgb"] * (1.0 - m_u) + c_b["rgb"] * m_u
        size = c_a["size"] * (1.0 - m_u) + c_b["size"] * m_u
        prev_xyz = None
    else:
        inv = 1.0 - u_e
        sw_ang = inv * 2.4
        ca, sa = math.cos(sw_ang), math.sin(sw_ang)
        xyz[:, 0], xyz[:, 2] = (
            xyz[:, 0] * ca - xyz[:, 2] * sa + np.cos(ang_n) * rad_n * 0.75 * inv,
            xyz[:, 0] * sa + xyz[:, 2] * ca + np.sin(ang_n) * rad_n * 0.75 * inv,
        )
        xyz[:, 1] += dy_n * 0.55 * inv
        rgb *= (0.20 + 0.80 * u_e)
        light_fade = _clamp(0.25 + 0.75 * u_e)

    if not is_composable:
        motion_name = pc_cfg.get("motion") or infer_motion_for_scene(
            pc_cfg.get("model", pc_cfg.get("preset", "")),
            pc_cfg.get("headline", ""),
            pc_cfg.get("subline", ""),
            humanoid_type,
        )
        xyz, rgb = apply_motion(
            xyz, rgb,
            t_sec=t_sec,
            impact=impact,
            motion=motion_name,
            strength=float(pc_cfg.get("motionStrength", 1.0)),
            speed=float(pc_cfg.get("motionSpeed", 1.0)),
        )

    # Apply 3D point_light & area_light illumination to the 3D point cloud
    if lights:
        rgb = _apply_3d_lighting_to_points(xyz, rgb, lights, impact=impact, fade=light_fade)

    cy_a, sy_a = math.cos(yaw), math.sin(yaw)
    cp_a, sp_a = math.cos(pitch), math.sin(pitch)
    cr_a, sr_a = math.cos(roll), math.sin(roll)
    Ry = np.array([[cy_a, 0, sy_a], [0, 1, 0], [-sy_a, 0, cy_a]], dtype=np.float32)
    Rx = np.array([[1, 0, 0], [0, cp_a, -sp_a], [0, sp_a, cp_a]], dtype=np.float32)
    Rz = np.array([[cr_a, -sr_a, 0], [sr_a, cr_a, 0], [0, 0, 1]], dtype=np.float32)
    R = Rz @ Rx @ Ry

    _SCRATCH_MAX.fill(0.0)
    _SCRATCH_ADD.fill(0.0)
    acc_max = _SCRATCH_MAX
    acc_add = _SCRATCH_ADD

    # 1. Deep-Space Parallax Starfield
    _draw_deep_space_stars(acc_max, t_sec, warp_amt=warp_amt, roll_rad=roll)

    if prev_xyz is not None and trans_type == "burst":
        all_xyz = np.concatenate([prev_xyz, xyz], axis=0)
        all_rgb = np.concatenate([prev_rgb, rgb], axis=0)
    else:
        all_xyz = xyz
        all_rgb = rgb

    pts = all_xyz @ R.T
    depth_z = cam_z - pts[:, 2]
    valid = depth_z > 0.35
    pts = pts[valid]
    rgb_v = all_rgb[valid]
    dz = depth_z[valid]

    inv_z = fov / dz
    sx = (W * 0.5 + pts[:, 0] * inv_z).astype(np.int32)
    sy = (H * 0.53 - pts[:, 1] * inv_z).astype(np.int32)

    rad_margin, _ = _get_feathered_offsets(point_size, feather)
    m_pad = rad_margin + 1
    in_bounds = (sx >= m_pad) & (sx < W - m_pad) & (sy >= m_pad) & (sy < H - m_pad)
    sx, sy, dz, rgb_v = sx[in_bounds], sy[in_bounds], dz[in_bounds], rgb_v[in_bounds]

    fog = np.clip(1.32 - dz * 0.14, 0.22, 1.12).astype(np.float32)
    col_f = np.clip(rgb_v * fog[:, None], 0.0, 1.15).astype(np.float32)

    # 2. Splat Soft-Edge Feathered Glowing Orbs (pointSize=4.00, feather=2.0, glow=0.4)
    _splat_feathered_orbs(
        acc_max, acc_add, sx, sy, col_f,
        point_size=point_size, feather=feather, glow=glow,
    )

    # 3. Render Volumetric 3D Point-Light Star Flares & Area-Light Canopy Washes
    if lights:
        _render_volumetric_lights(acc_add, lights, R, cam_z, fov, impact=impact, fade=light_fade)

    hdr = acc_max + np.tanh(acc_add * 0.90) * (0.30 + glow * 0.48)
    core_u8 = np.clip(hdr * 255.0, 0, 255).astype(np.uint8)

    # 4. Refined Dual-Scale Additive Bloom tuned to glow=0.4
    bloom_amt = glow + impact * 0.08
    if bloom_amt > 0.02:
        small = cv2.resize(core_u8, (HW, HH), interpolation=cv2.INTER_AREA)
        glow_tight = cv2.resize(cv2.GaussianBlur(small, (0, 0), sigmaX=1.35, sigmaY=1.35), (W, H), interpolation=cv2.INTER_LINEAR)
        glow_wide = cv2.resize(cv2.GaussianBlur(small, (0, 0), sigmaX=4.2, sigmaY=4.2), (W, H), interpolation=cv2.INTER_LINEAR)
        buf = cv2.addWeighted(core_u8, 1.0, glow_tight, bloom_amt * 0.65, 0)
        buf = cv2.addWeighted(buf, 1.0, glow_wide, bloom_amt * 0.35, 0)
    else:
        buf = core_u8

    # Composite additively/screen-like over style background so parchment/cosmos bg shows through!
    bgra = _SCRATCH_BGRA
    bgra[:, :, 0] = buf[:, :, 2]
    bgra[:, :, 1] = buf[:, :, 1]
    bgra[:, :, 2] = buf[:, :, 0]

    surf = cairo.ImageSurface.create_for_data(bgra, cairo.FORMAT_ARGB32, W, H, W * 4)
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_SCREEN)
    ctx.set_source_surface(surf, 0, 0)
    ctx.paint()
    ctx.restore()
