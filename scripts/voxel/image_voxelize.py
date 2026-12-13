#!/usr/bin/env python3
"""
Image-to-3D Voxel Relief Builder (Offline, NumPy + Pillow + OpenCV).
Converts any uploaded image into a grid-snapped 3D sculpted voxel relief model
matching the engine's {"xyz": (N,3), "rgb": (N,3), "size": (N,)} format.
"""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

from .models import GRID_STEP


def image_to_voxels(
    image_path: str,
    grid_res: int = 44,
    depth_strength: float = 0.45,
    thickness_layers: int = 2,
    min_luma: float = 0.05,
    max_voxels: int = 3800,
    seed: int = 42,
) -> dict:
    """
    Convert an image into a clean 3D voxel relief sculpture on the integer lattice.
    Brighter / foreground pixels extrude further forward in Z with solid backing layers.
    """
    p = Path(image_path)
    if not p.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    im = Image.open(p).convert("RGB")
    w0, h0 = im.size
    aspect = w0 / max(1.0, float(h0))
    if aspect >= 1.0:
        gw = max(12, int(grid_res))
        gh = max(10, int(round(grid_res / aspect)))
    else:
        gh = max(12, int(grid_res))
        gw = max(10, int(round(grid_res * aspect)))

    im_small = im.resize((gw, gh), Image.Resampling.LANCZOS)
    arr = np.asarray(im_small, dtype=np.float32) / 255.0  # (gh, gw, 3)

    # Compute smooth hybrid luminance + radial foreground depth
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    gray_u8 = np.clip(luma * 255.0, 0, 255).astype(np.uint8)
    edges = cv2.Canny(gray_u8, 50, 140).astype(np.float32) / 255.0
    edges_blur = cv2.GaussianBlur(edges, (0, 0), sigmaX=1.2)
    luma_smooth = cv2.GaussianBlur(luma, (0, 0), sigmaX=1.0)

    yy, xx = np.mgrid[0:gh, 0:gw]
    nx = (xx - (gw - 1) * 0.5) / max(1.0, gw * 0.5)
    ny = ((gh - 1) * 0.5 - yy) / max(1.0, gh * 0.5)
    radial = np.clip(1.0 - 0.55 * (nx * nx + ny * ny), 0.15, 1.0)

    depth_norm = np.clip(0.58 * luma_smooth + 0.26 * radial + 0.16 * edges_blur, 0.0, 1.0)
    z_steps = max(2, int(round(depth_strength / GRID_STEP)))
    z_idx = np.round((depth_norm - 0.5) * z_steps).astype(np.int32)

    # Keep pixels above min_luma threshold
    keep = luma >= min_luma
    if not np.any(keep):
        keep = np.ones_like(luma, dtype=bool)

    kx, ky, kz = xx[keep], yy[keep], z_idx[keep]
    kcol = arr[keep]

    # Extrude solid backing layers so the voxel relief feels thick & sculptural
    all_q = []
    all_c = []
    cx_i = (gw - 1) * 0.5
    cy_i = (gh - 1) * 0.5
    layers = max(1, int(thickness_layers))
    for dl in range(layers):
        qx = np.round(kx - cx_i).astype(np.int32)
        qy = np.round(cy_i - ky).astype(np.int32)
        qz = kz - dl
        all_q.append(np.stack([qx, qy, qz], axis=-1))
        shade = 1.0 if dl == 0 else max(0.55, 1.0 - 0.18 * dl)
        all_c.append(np.clip(kcol * shade, 0.0, 1.0))

    q = np.concatenate(all_q, axis=0)
    c = np.concatenate(all_c, axis=0)

    _, uniq_idx = np.unique(q, axis=0, return_index=True)
    q = q[uniq_idx]
    c = c[uniq_idx]

    if len(q) > max_voxels:
        rng = np.random.default_rng(seed)
        sel = rng.choice(len(q), size=max_voxels, replace=False)
        q = q[sel]
        c = c[sel]

    # Scale lattice step so the model fits cleanly inside [-1.1, 1.1]
    span = max(1.0, float(max(gw, gh)))
    step = min(GRID_STEP, 2.0 / span)
    xyz = (q.astype(np.float32) * step)
    return {
        "xyz": xyz,
        "rgb": c.astype(np.float32),
        "size": np.full((len(xyz),), 1.0, dtype=np.float32),
        "voxel_step": float(step),
    }
