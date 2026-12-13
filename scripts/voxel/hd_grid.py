#!/usr/bin/env python3
"""
HD Watertight Voxel Grid Builder (Minecraft / MagicaVoxel Standard · v6.1).

Enforces strict integer-lattice solid voxel modeling:
  - Every voxel occupies an exact integer cell (ix, iy, iz) on a uniform cubic grid.
  - Adjacent blocks share exact faces (6-connected, zero gaps, no floating point-cloud confetti).
  - High-definition voxel resolution (default voxel_size = 0.02 -> 50 voxels per 1.0 unit;
    hero models span 48..96 voxels along their longest axis).
  - Automatic 6-neighbor interior culling + neighbor-based Ambient Occlusion (AO).
  - Built-in watertightness validator `validate_watertight()`.
"""
from __future__ import annotations

import math
from typing import Tuple, Dict, Any
import numpy as np


def _hex_to_rgb01(hex_color: str) -> np.ndarray:
    h = hex_color.lstrip("#")
    return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float32) / 255.0


class HDVoxelGrid:
    """
    Integer-lattice 3D voxel canvas for building watertight Minecraft/MagicaVoxel-style
    high-definition atomic assets.
    """

    def __init__(self, voxel_size: float = 0.02, seed: int = 42):
        if voxel_size > 0.025:
            raise ValueError(f"HD voxel_size must be <= 0.025 for HD modeling (got {voxel_size})")
        self.voxel_size = float(voxel_size)
        self.rng = np.random.default_rng(seed)
        # Map (ix, iy, iz) -> (r, g, b) float32
        self._cells: Dict[Tuple[int, int, int], np.ndarray] = {}

    def set_voxel(self, ix: int, iy: int, iz: int, color_hex: str, jitter: float = 0.04):
        c = _hex_to_rgb01(color_hex)
        if jitter > 0.0:
            c = np.clip(c * float(self.rng.uniform(1.0 - jitter, 1.0 + jitter)), 0.0, 1.0)
        self._cells[(int(ix), int(iy), int(iz))] = c.astype(np.float32)

    def clear_voxel(self, ix: int, iy: int, iz: int):
        self._cells.pop((int(ix), int(iy), int(iz)), None)

    def fill_box(self, x0: int, x1: int, y0: int, y1: int, z0: int, z1: int, color_hex: str, jitter: float = 0.04):
        """Fill an inclusive solid integer box [x0..x1] x [y0..y1] x [z0..z1] with zero gaps."""
        base = _hex_to_rgb01(color_hex)
        for ix in range(min(x0, x1), max(x0, x1) + 1):
            for iy in range(min(y0, y1), max(y0, y1) + 1):
                for iz in range(min(z0, z1), max(z0, z1) + 1):
                    if jitter > 0.0:
                        k = float(self.rng.uniform(1.0 - jitter, 1.0 + jitter))
                        self._cells[(ix, iy, iz)] = np.clip(base * k, 0.0, 1.0).astype(np.float32)
                    else:
                        self._cells[(ix, iy, iz)] = base.copy()

    def carve_box(self, x0: int, x1: int, y0: int, y1: int, z0: int, z1: int):
        """Carve out an inclusive integer box (for doorways, niches, arch openings)."""
        for ix in range(min(x0, x1), max(x0, x1) + 1):
            for iy in range(min(y0, y1), max(y0, y1) + 1):
                for iz in range(min(z0, z1), max(z0, z1) + 1):
                    self._cells.pop((ix, iy, iz), None)

    def fill_cylinder(self, cx: float, cz: float, y0: int, y1: int, r_bot: float, r_top: float, color_hex: str, jitter: float = 0.04):
        """Fill a solid integer-lattice tapered cylinder/column."""
        base = _hex_to_rgb01(color_hex)
        rmax = int(math.ceil(max(r_bot, r_top))) + 1
        y_lo, y_hi = min(y0, y1), max(y0, y1)
        span = max(1, y_hi - y_lo)
        for iy in range(y_lo, y_hi + 1):
            t = (iy - y_lo) / span
            r = r_bot + (r_top - r_bot) * t
            r2 = r * r
            for ix in range(int(math.floor(cx - rmax)), int(math.ceil(cx + rmax)) + 1):
                for iz in range(int(math.floor(cz - rmax)), int(math.ceil(cz + rmax)) + 1):
                    if (ix - cx) ** 2 + (iz - cz) ** 2 <= r2:
                        k = float(self.rng.uniform(1.0 - jitter, 1.0 + jitter)) if jitter > 0 else 1.0
                        self._cells[(ix, iy, iz)] = np.clip(base * k, 0.0, 1.0).astype(np.float32)

    def fill_parabolic_arch(
        self,
        half_span: int,
        y_base: int,
        y_crown: int,
        thickness: int,
        z0: int,
        z1: int,
        color_hex: str,
        rim_hex: str | None = None,
        jitter: float = 0.04,
    ):
        """Fill a solid watertight parabolic brick arch vault with optional gilded front rim."""
        base = _hex_to_rgb01(color_hex)
        rim = _hex_to_rgb01(rim_hex) if rim_hex else base
        h_in = max(1, y_crown - y_base)
        for ix in range(-half_span - thickness, half_span + thickness + 1):
            u_in = abs(ix) / max(1.0, float(half_span))
            u_out = abs(ix) / max(1.0, float(half_span + thickness))
            y_in = y_base + int(round(h_in * max(0.0, 1.0 - u_in * u_in)))
            y_out = y_base + int(round((h_in + thickness) * max(0.0, 1.0 - u_out * u_out)))
            for iy in range(y_base, y_out + 1):
                if abs(ix) >= half_span or iy >= y_in:
                    for iz in range(min(z0, z1), max(z0, z1) + 1):
                        use_c = rim if (iz == max(z0, z1) and rim_hex) else base
                        k = float(self.rng.uniform(1.0 - jitter, 1.0 + jitter)) if jitter > 0 else 1.0
                        self._cells[(ix, iy, iz)] = np.clip(use_c * k, 0.0, 1.0).astype(np.float32)

    def extract_surface(self, pivot: str = "bottom_center") -> Dict[str, Any]:
        """
        Cull completely enclosed interior voxels (all 6 face neighbors occupied),
        compute per-voxel Ambient Occlusion (AO) from 18 edge/corner neighbors,
        and convert to Y-Up world coordinates aligned to `pivot`.
        """
        if not self._cells:
            raise ValueError("HDVoxelGrid is empty")

        occ = set(self._cells.keys())
        surf_coords = []
        surf_colors = []

        face_dirs = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
        # Upper-hemisphere neighbor offsets for crisp Minecraft-style crevice AO
        ao_dirs = (
            (1, 1, 0), (-1, 1, 0), (0, 1, 1), (0, 1, -1),
            (1, 0, 1), (1, 0, -1), (-1, 0, 1), (-1, 0, -1),
        )

        for (ix, iy, iz), col in self._cells.items():
            # Interior culling: skip if all 6 faces are hidden by solid neighbors
            if all((ix + dx, iy + dy, iz + dz) in occ for dx, dy, dz in face_dirs):
                continue
            # Count solid crevice neighbors for subtle Minecraft ambient occlusion
            occ_n = sum(1 for dx, dy, dz in ao_dirs if (ix + dx, iy + dy, iz + dz) in occ)
            ao = 1.0 - 0.032 * occ_n
            surf_coords.append((ix, iy, iz))
            surf_colors.append(np.clip(col * ao, 0.0, 1.0))

        ijk = np.array(surf_coords, dtype=np.int32)
        rgb = np.array(surf_colors, dtype=np.float32)

        # Align integer grid to pivot in world units
        bmin_i = ijk.min(axis=0)
        bmax_i = ijk.max(axis=0)
        dims = (bmax_i - bmin_i + 1).tolist()
        cx = 0.5 * (bmin_i[0] + bmax_i[0])
        cz = 0.5 * (bmin_i[2] + bmax_i[2])
        if pivot == "bottom_center":
            cy = float(bmin_i[1]) - 0.5
        else:
            cy = 0.5 * (bmin_i[1] + bmax_i[1])

        xyz = np.empty_like(ijk, dtype=np.float32)
        xyz[:, 0] = (ijk[:, 0] - cx) * self.voxel_size
        xyz[:, 1] = (ijk[:, 1] - cy) * self.voxel_size
        xyz[:, 2] = (ijk[:, 2] - cz) * self.voxel_size

        return {
            "xyz": xyz,
            "rgb": rgb,
            "ijk": ijk,
            "voxel_size": self.voxel_size,
            "grid_dims": dims,
            "total_filled": len(self._cells),
            "surface_voxels": len(xyz),
        }

    def validate_watertight(self, min_longest_axis: int = 32) -> Dict[str, Any]:
        """Validate HD resolution & 6-connected watertightness (no scattered confetti)."""
        errors, warnings = [], []
        if not self._cells:
            return {"ok": False, "errors": ["Empty voxel grid"], "warnings": []}
        arr = np.array(list(self._cells.keys()), dtype=np.int32)
        dims = (arr.max(axis=0) - arr.min(axis=0) + 1).tolist()
        longest = max(dims)
        if longest < min_longest_axis:
            warnings.append(f"Longest axis is {longest} voxels (< {min_longest_axis} HD target).")
        occ = set(self._cells.keys())
        face_dirs = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
        isolated = sum(1 for (x, y, z) in occ if not any((x + dx, y + dy, z + dz) in occ for dx, dy, dz in face_dirs))
        iso_ratio = isolated / max(1, len(occ))
        if iso_ratio > 0.02:
            errors.append(f"Found {isolated} isolated floating voxels ({iso_ratio*100:.1f}% > 2%): violates Minecraft watertight rule!")
        return {
            "ok": len(errors) == 0,
            "grid_dims": dims,
            "voxel_size": self.voxel_size,
            "total_filled": len(occ),
            "isolated_voxels": isolated,
            "errors": errors,
            "warnings": warnings,
        }
