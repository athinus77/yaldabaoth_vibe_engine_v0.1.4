#!/usr/bin/env python3
"""
Image-to-3D Point Cloud Reconstruction (pure NumPy + OpenCV + PIL, 100% offline).
Converts any uploaded image (artwork, photo, architecture, portrait) into a
rich 3D colored point cloud (xyz, rgb, size) using multi-cue depth relief estimation
or an optional external depth map.
"""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

_IMG_CLOUD_CACHE = {}


def _compute_depth_map(img_rgb: np.ndarray, depth_mode: str = "hybrid", depth_strength: float = 0.55) -> np.ndarray:
    """
    Estimate a clean, smooth 2.5D/3D depth relief map in [-1, 1] from an RGB image.
    Bright, high-detail foreground subjects come forward (+Z); dark backgrounds recede (-Z).
    """
    h, w, _ = img_rgb.shape
    lab = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    luma = lab[:, :, 0] / 255.0

    # Smooth base luminance to avoid noisy spikes while preserving silhouettes
    luma_smooth = cv2.bilateralFilter((luma * 255.0).astype(np.uint8), d=9, sigmaColor=45, sigmaSpace=45).astype(np.float32) / 255.0

    # Edge / structure prominence (Sobel magnitude)
    gx = cv2.Sobel(luma_smooth, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(luma_smooth, cv2.CV_32F, 0, 1, ksize=3)
    edges = np.sqrt(gx * gx + gy * gy)
    edges = cv2.GaussianBlur(edges, (9, 9), 0)
    if edges.max() > 1e-6:
        edges = edges / edges.max()

    # Subtle perspective prior: lower-center foreground slightly nearer than upper sky
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    yn = yy / max(1.0, h - 1.0)  # 0 top -> 1 bottom
    xn = (xx / max(1.0, w - 1.0)) * 2.0 - 1.0
    radial = np.clip(1.0 - 0.35 * (xn * xn + (yn - 0.55) ** 2), 0.0, 1.0)
    ground_prior = 0.25 * yn + 0.75 * radial

    if depth_mode == "luminance":
        depth = luma_smooth
    elif depth_mode == "edge_relief":
        depth = 0.55 * luma_smooth + 0.45 * edges
    elif depth_mode == "radial_dome":
        depth = 0.45 * luma_smooth + 0.55 * radial
    else:  # "hybrid" (best all-around for paintings, architecture, scenes)
        depth = 0.62 * luma_smooth + 0.22 * edges + 0.16 * ground_prior

    # Normalize to [-depth_strength, +depth_strength]
    d_min, d_max = float(depth.min()), float(depth.max())
    if d_max - d_min > 1e-5:
        depth = (depth - d_min) / (d_max - d_min)
    depth = (depth * 2.0 - 1.0) * float(depth_strength)
    return depth.astype(np.float32)


def image_to_pointcloud(
    image_path: str,
    num_points: int = 18000,
    depth_mode: str = "hybrid",
    depth_strength: float = 0.58,
    depth_map_path: str = "",
    min_luma: float = 0.04,
    seed: int = 42,
):
    """
    Reconstruct a 3D point cloud from an image file.
    Returns dict: {"xyz": (N,3) float32, "rgb": (N,3) float32 in [0,1], "size": (N,) float32}.
    Coordinates are centered in roughly X in [-1.45, 1.45], Y in [-0.85, 0.85], Z in [-depth, +depth].
    """
    cache_key = (str(image_path), int(num_points), depth_mode, round(depth_strength, 3), str(depth_map_path), round(min_luma, 3), int(seed))
    if cache_key in _IMG_CLOUD_CACHE:
        return _IMG_CLOUD_CACHE[cache_key]

    p = Path(image_path)
    if not p.exists():
        raise FileNotFoundError(f"PointCloud source image not found: {p}")

    # Resize working grid to a balanced resolution (~320px wide) for crisp sampling
    img = Image.open(p).convert("RGB")
    orig_w, orig_h = img.size
    aspect = orig_w / max(1.0, float(orig_h))
    work_w = 360
    work_h = max(80, int(round(work_w / aspect)))
    img_small = img.resize((work_w, work_h), Image.Resampling.LANCZOS)
    rgb_arr = np.asarray(img_small, dtype=np.uint8)

    if depth_map_path and Path(depth_map_path).exists():
        d_img = Image.open(depth_map_path).convert("L").resize((work_w, work_h), Image.Resampling.LANCZOS)
        depth = (np.asarray(d_img, dtype=np.float32) / 255.0 * 2.0 - 1.0) * float(depth_strength)
    else:
        depth = _compute_depth_map(rgb_arr, depth_mode=depth_mode, depth_strength=depth_strength)

    # Compute sampling weights: emphasize bright subjects & crisp edges while keeping dark starry sky sparse
    gray = cv2.cvtColor(rgb_arr, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    edge_mag = np.sqrt(gx * gx + gy * gy)
    if edge_mag.max() > 1e-6:
        edge_mag /= edge_mag.max()

    weights = np.where(gray >= min_luma, 0.28 + 0.48 * gray + 0.72 * edge_mag, 0.03)
    flat_w = weights.ravel().astype(np.float64)
    flat_w /= flat_w.sum()

    rng = np.random.default_rng(seed)
    total_px = work_w * work_h
    n_pts = min(int(num_points), total_px)
    chosen = rng.choice(total_px, size=n_pts, replace=(n_pts > total_px), p=flat_w)

    py = (chosen // work_w).astype(np.float32)
    px = (chosen % work_w).astype(np.float32)

    # Sub-pixel jitter to eliminate Moire aliasing during 3D orbital rotation
    px += rng.uniform(-0.45, 0.45, size=n_pts).astype(np.float32)
    py += rng.uniform(-0.45, 0.45, size=n_pts).astype(np.float32)

    # Map to centered 3D space (Y up is negative in screen space, keep Y up positive in 3D)
    scale_x = 1.45
    scale_y = scale_x / aspect
    x3d = ((px / max(1.0, work_w - 1.0)) * 2.0 - 1.0) * scale_x
    y3d = -(((py / max(1.0, work_h - 1.0)) * 2.0 - 1.0) * scale_y)
    z3d = depth.ravel()[chosen] + rng.normal(0.0, 0.012, size=n_pts).astype(np.float32)

    xyz = np.stack([x3d, y3d, z3d], axis=-1).astype(np.float32)
    rgb = (rgb_arr.reshape(-1, 3)[chosen].astype(np.float32) / 255.0)
    # Slightly boost saturation/luminance so point cloud feels luminous against dark obsidian backdrop
    rgb = np.clip(rgb * 1.12 + 0.03, 0.0, 1.0)

    luma_pt = gray.ravel()[chosen]
    size = (1.35 + 1.55 * luma_pt + 0.85 * edge_mag.ravel()[chosen]).astype(np.float32)

    cloud = {"xyz": xyz, "rgb": rgb, "size": size}
    _IMG_CLOUD_CACHE[cache_key] = cloud
    return cloud
