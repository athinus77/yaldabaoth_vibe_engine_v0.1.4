#!/usr/bin/env python3
"""
Blender-Ready Wavefront .OBJ + .MTL Exporter for both Voxel and Point-Cloud models.

Features:
  - Voxel models:
      * True 3D cube geometry with automatic internal neighbor-face culling
      * Clean unit face normals (vn) + quantized .mtl materials (Kd/Ka/Ks/Ke)
      * Blender 4.x compatible vertex colors (v x y z r g b)
  - Point-Cloud models:
      * 'sparks' mode (default): Each point becomes a micro-octahedron crystal
        with emissive glowing .mtl materials (Kd + Ke) + vertex colors so the
        model displays immediately in Blender Solid, Material Preview, and Cycles
        without requiring Geometry Nodes.
      * 'vertices' mode: Pure vertex cloud (v x y z r g b) for Blender Geometry Nodes.
"""
from pathlib import Path
import numpy as np


def _quantize_materials(rgb: np.ndarray, levels: int = 8):
    """
    Quantize RGB [0..1] colors into discrete material buckets so Blender gets a
    clean, lightweight .mtl palette (typically 12-48 materials) without bloat.
    Returns (mat_names, mat_colors_rgb, point_mat_indices).
    """
    rgb_c = np.clip(rgb, 0.0, 1.0).astype(np.float32)
    q = np.round(rgb_c * (levels - 1)).astype(np.int32)
    uniq, inv = np.unique(q, axis=0, return_inverse=True)
    # Compute average original color per bucket for high fidelity
    mat_names = []
    mat_cols = []
    for i in range(len(uniq)):
        mask = (inv == i)
        avg = rgb_c[mask].mean(axis=0)
        mat_names.append(f"mat_{i:03d}")
        mat_cols.append(avg)
    return mat_names, mat_cols, inv


def _write_mtl(mtl_path: Path, mat_names, mat_cols, emissive_strength: float = 0.0, roughness: float = 0.45):
    lines = [
        "# Vibe Beat-Sync Engine 3D Material Library (Blender-ready)",
        f"# Materials: {len(mat_names)}",
        "",
    ]
    ns = max(10.0, (1.0 - roughness) * 180.0)
    for name, col in zip(mat_names, mat_cols):
        r, g, b = float(col[0]), float(col[1]), float(col[2])
        luma = 0.299 * r + 0.587 * g + 0.114 * b
        # Give bright/glowing colors gentle emission in Blender Eevee/Cycles
        em = emissive_strength if emissive_strength > 0 else (0.28 if luma > 0.78 else 0.0)
        lines.extend([
            f"newmtl {name}",
            f"Ka {r * 0.25:.4f} {g * 0.25:.4f} {b * 0.25:.4f}",
            f"Kd {r:.4f} {g:.4f} {b:.4f}",
            f"Ks {0.18:.4f} {0.18:.4f} {0.18:.4f}",
            f"Ke {r * em:.4f} {g * em:.4f} {b * em:.4f}",
            f"Ns {ns:.1f}",
            "d 1.0000",
            "illum 2",
            "",
        ])
    mtl_path.write_text("\n".join(lines), encoding="utf-8")


# 6 cube faces: (neighbor_offset, normal_index_1based, 4 corner offsets in unit cube [-0.5, 0.5])
_CUBE_FACES = (
    ((1, 0, 0), 1, ((0.5, -0.5, -0.5), (0.5, 0.5, -0.5), (0.5, 0.5, 0.5), (0.5, -0.5, 0.5))),    # +X
    ((-1, 0, 0), 2, ((-0.5, -0.5, 0.5), (-0.5, 0.5, 0.5), (-0.5, 0.5, -0.5), (-0.5, -0.5, -0.5))), # -X
    ((0, 1, 0), 3, ((-0.5, 0.5, -0.5), (-0.5, 0.5, 0.5), (0.5, 0.5, 0.5), (0.5, 0.5, -0.5))),     # +Y
    ((0, -1, 0), 4, ((-0.5, -0.5, 0.5), (-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (0.5, -0.5, 0.5))), # -Y
    ((0, 0, 1), 5, ((-0.5, -0.5, 0.5), (0.5, -0.5, 0.5), (0.5, 0.5, 0.5), (-0.5, 0.5, 0.5))),     # +Z
    ((0, 0, -1), 6, ((0.5, -0.5, -0.5), (-0.5, -0.5, -0.5), (-0.5, 0.5, -0.5), (0.5, 0.5, -0.5))), # -Z
)

_CUBE_NORMALS = (
    (1.0, 0.0, 0.0),
    (-1.0, 0.0, 0.0),
    (0.0, 1.0, 0.0),
    (0.0, -1.0, 0.0),
    (0.0, 0.0, 1.0),
    (0.0, 0.0, -1.0),
)


def _infer_voxel_step(xyz: np.ndarray, default_step: float = 0.048) -> float:
    if len(xyz) < 2:
        return default_step
    diffs = []
    for axis in range(3):
        u = np.unique(np.round(xyz[:, axis], 5))
        if len(u) > 1:
            d = np.diff(u)
            d = d[d > 1e-4]
            if len(d) > 0:
                diffs.append(float(np.min(d)))
    if not diffs:
        return default_step
    return float(min(diffs))


def export_voxel_obj(
    vox: dict,
    out_obj_path: str,
    model_name: str = "voxel_model",
    voxel_step: float | None = None,
    scale: float = 1.0,
    cull_internal: bool = True,
) -> dict:
    """
    Export a 3D voxel model dict {"xyz", "rgb", "size"} to Blender-ready .obj + .mtl.
    Coordinates are exported in standard Y-up right-handed space (Blender imports cleanly).
    """
    obj_path = Path(out_obj_path)
    obj_path.parent.mkdir(parents=True, exist_ok=True)
    mtl_path = obj_path.with_suffix(".mtl")

    xyz = np.asarray(vox["xyz"], dtype=np.float32)
    rgb = np.clip(np.asarray(vox["rgb"], dtype=np.float32), 0.0, 1.0)
    step = float(voxel_step or vox.get("voxel_step") or _infer_voxel_step(xyz))

    # Map voxels onto integer lattice for neighbor culling
    grid_coords = np.round(xyz / step).astype(np.int32)
    occupied = set(map(tuple, grid_coords.tolist())) if cull_internal else set()

    mat_names, mat_cols, mat_idx = _quantize_materials(rgb, levels=8)
    _write_mtl(mtl_path, mat_names, mat_cols, emissive_strength=0.0, roughness=0.42)

    s = step * scale
    v_lines = []
    # Group faces by material for clean Blender multi-material slots
    mat_faces = {i: [] for i in range(len(mat_names))}
    v_count = 0

    for idx in range(len(xyz)):
        cx, cy, cz = float(xyz[idx, 0] * scale), float(xyz[idx, 1] * scale), float(xyz[idx, 2] * scale)
        r, g, b = float(rgb[idx, 0]), float(rgb[idx, 1]), float(rgb[idx, 2])
        gx, gy, gz = int(grid_coords[idx, 0]), int(grid_coords[idx, 1]), int(grid_coords[idx, 2])
        m_i = int(mat_idx[idx])

        for (dx, dy, dz), n_i, corners in _CUBE_FACES:
            if cull_internal and (gx + dx, gy + dy, gz + dz) in occupied:
                continue
            base_v = v_count + 1
            for ox, oy, oz in corners:
                v_lines.append(
                    f"v {cx + ox * s:.5f} {cy + oy * s:.5f} {cz + oz * s:.5f} {r:.4f} {g:.4f} {b:.4f}"
                )
            v_count += 4
            mat_faces[m_i].append(
                f"f {base_v}//{n_i} {base_v+1}//{n_i} {base_v+2}//{n_i} {base_v+3}//{n_i}"
            )

    header = [
        "# Vibe Beat-Sync Engine — Blender-Ready 3D Voxel Mesh (.OBJ)",
        f"# Voxels: {len(xyz)} | Exposed Quad Faces: {sum(len(fl) for fl in mat_faces.values())}",
        f"mtllib {mtl_path.name}",
        f"o {model_name}",
        "",
    ]
    vn_lines = [f"vn {nx:.1f} {ny:.1f} {nz:.1f}" for nx, ny, nz in _CUBE_NORMALS]

    face_lines = []
    for m_i, flist in mat_faces.items():
        if not flist:
            continue
        face_lines.append(f"usemtl {mat_names[m_i]}")
        face_lines.append("s off")
        face_lines.extend(flist)

    obj_text = "\n".join(header + v_lines + [""] + vn_lines + [""] + face_lines + [""])
    obj_path.write_text(obj_text, encoding="utf-8")

    return {
        "obj_path": str(obj_path),
        "mtl_path": str(mtl_path),
        "voxels": int(len(xyz)),
        "vertices": int(v_count),
        "faces": int(sum(len(fl) for fl in mat_faces.values())),
        "materials": int(len(mat_names)),
    }


# 6 vertices, 8 triangular faces for a lightweight glowing crystal/orb octahedron
_OCTA_VERTS = (
    (0.0, 1.0, 0.0),   # top
    (1.0, 0.0, 0.0),   # +x
    (0.0, 0.0, 1.0),   # +z
    (-1.0, 0.0, 0.0),  # -x
    (0.0, 0.0, -1.0),  # -z
    (0.0, -1.0, 0.0),  # bottom
)
_OCTA_FACES = (
    (0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4),
    (5, 1, 2), (5, 2, 3), (5, 3, 4), (5, 4, 1),
)


def export_pointcloud_obj(
    cloud: dict,
    out_obj_path: str,
    model_name: str = "pointcloud_model",
    mode: str = "sparks",
    max_spark_points: int = 5000,
    point_radius: float = 0.011,
    scale: float = 1.0,
    seed: int = 42,
) -> dict:
    """
    Export a 3D point-cloud dict {"xyz", "rgb", "size"} to Blender-ready .obj + .mtl.

    Modes:
      - 'sparks' (default): Builds micro-octahedron emissive glowing crystals with
        .mtl materials + vertex colors so it renders immediately in Blender Solid,
        Material Preview, and Cycles/EEVEE without Geometry Nodes.
      - 'vertices': Exports all points as pure vertex cloud (v x y z r g b).
    """
    obj_path = Path(out_obj_path)
    obj_path.parent.mkdir(parents=True, exist_ok=True)
    mtl_path = obj_path.with_suffix(".mtl")

    xyz = np.asarray(cloud["xyz"], dtype=np.float32)
    rgb = np.clip(np.asarray(cloud["rgb"], dtype=np.float32), 0.0, 1.0)
    sz = np.asarray(cloud.get("size", np.ones(len(xyz), dtype=np.float32)), dtype=np.float32)

    if mode == "vertices":
        lines = [
            "# Vibe Beat-Sync Engine — 3D Point Cloud Vertices (.OBJ for Blender)",
            f"# Points: {len(xyz)}",
            f"o {model_name}",
            "",
        ]
        for i in range(len(xyz)):
            x, y, z = float(xyz[i, 0] * scale), float(xyz[i, 1] * scale), float(xyz[i, 2] * scale)
            r, g, b = float(rgb[i, 0]), float(rgb[i, 1]), float(rgb[i, 2])
            lines.append(f"v {x:.5f} {y:.5f} {z:.5f} {r:.4f} {g:.4f} {b:.4f}")
        obj_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return {
            "obj_path": str(obj_path),
            "mtl_path": None,
            "points": int(len(xyz)),
            "vertices": int(len(xyz)),
            "faces": 0,
            "materials": 0,
        }

    # Subsample evenly if point cloud exceeds spark mesh budget to keep Blender viewport fast
    if len(xyz) > max_spark_points:
        rng = np.random.default_rng(seed)
        sel = rng.choice(len(xyz), size=max_spark_points, replace=False)
        sel.sort()
        xyz = xyz[sel]
        rgb = rgb[sel]
        sz = sz[sel]

    mat_names, mat_cols, mat_idx = _quantize_materials(rgb, levels=7)
    _write_mtl(mtl_path, mat_names, mat_cols, emissive_strength=0.85, roughness=0.25)

    v_lines = []
    mat_faces = {i: [] for i in range(len(mat_names))}
    v_count = 0
    sz_norm = np.clip(sz / max(1e-3, float(np.median(sz))), 0.65, 1.65)

    for i in range(len(xyz)):
        cx, cy, cz = float(xyz[i, 0] * scale), float(xyz[i, 1] * scale), float(xyz[i, 2] * scale)
        r, g, b = float(rgb[i, 0]), float(rgb[i, 1]), float(rgb[i, 2])
        rad = float(point_radius * sz_norm[i] * scale)
        base_v = v_count + 1
        for ox, oy, oz in _OCTA_VERTS:
            v_lines.append(
                f"v {cx + ox * rad:.5f} {cy + oy * rad:.5f} {cz + oz * rad:.5f} {r:.4f} {g:.4f} {b:.4f}"
            )
        v_count += 6
        m_i = int(mat_idx[i])
        for a, b_i, c in _OCTA_FACES:
            mat_faces[m_i].append(f"f {base_v + a} {base_v + b_i} {base_v + c}")

    header = [
        "# Vibe Beat-Sync Engine — Blender-Ready 3D Glowing Point Cloud (.OBJ)",
        f"# Points (Emissive Micro-Orbs): {len(xyz)} | Faces: {len(xyz) * 8}",
        f"mtllib {mtl_path.name}",
        f"o {model_name}",
        "",
    ]
    face_lines = []
    for m_i, flist in mat_faces.items():
        if not flist:
            continue
        face_lines.append(f"usemtl {mat_names[m_i]}")
        face_lines.append("s 1")
        face_lines.extend(flist)

    obj_text = "\n".join(header + v_lines + [""] + face_lines + [""])
    obj_path.write_text(obj_text, encoding="utf-8")

    return {
        "obj_path": str(obj_path),
        "mtl_path": str(mtl_path),
        "points": int(len(xyz)),
        "vertices": int(v_count),
        "faces": int(len(xyz) * 8),
        "materials": int(len(mat_names)),
    }
