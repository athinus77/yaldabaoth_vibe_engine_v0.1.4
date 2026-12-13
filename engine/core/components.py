"""Shared ECS data components for rendering, camera, lighting, physics, audio, and scripting."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from .ecs import Component, register_component


def build_watertight_voxel_surface(
    xyz: np.ndarray,
    rgb: np.ndarray,
    voxel_size: float = 0.02,
    prune_isolated: bool = True,
) -> Dict[str, Any]:
    """
    Quantize raw voxel coordinates onto a strict integer lattice and extract a
    watertight surface with 6-neighbor interior culling and 0 isolated voxels.
    """
    xyz = np.asarray(xyz, dtype=np.float32)
    rgb = np.asarray(rgb, dtype=np.float32)
    if len(xyz) == 0:
        return {
            "xyz": np.zeros((0, 3), dtype=np.float32),
            "rgb": np.zeros((0, 3), dtype=np.float32),
            "ao": np.zeros((0,), dtype=np.float32),
            "ijk": np.zeros((0, 3), dtype=np.int32),
            "isolated_voxels": 0,
            "voxel_size": float(voxel_size),
        }

    vs = float(voxel_size)
    origin = xyz.min(axis=0)
    ijk = np.round((xyz - origin) / vs).astype(np.int32)

    # Deduplicate onto integer cells preserving first/average color
    cells: Dict[Tuple[int, int, int], np.ndarray] = {}
    for idx in range(len(ijk)):
        key = (int(ijk[idx, 0]), int(ijk[idx, 1]), int(ijk[idx, 2]))
        if key not in cells:
            cells[key] = rgb[idx]

    face_dirs = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    if prune_isolated and len(cells) > 1:
        # Iteratively prune 0-neighbor isolated confetti so watertightness is 100%
        kept = {
            k: v for k, v in cells.items()
            if any((k[0] + dx, k[1] + dy, k[2] + dz) in cells for dx, dy, dz in face_dirs)
        }
        if kept:
            cells = kept

    occ = set(cells.keys())
    ao_dirs = (
        (1, 1, 0), (-1, 1, 0), (0, 1, 1), (0, 1, -1),
        (1, 0, 1), (1, 0, -1), (-1, 0, 1), (-1, 0, -1),
    )

    surf_ijk: List[Tuple[int, int, int]] = []
    surf_xyz: List[np.ndarray] = []
    surf_rgb: List[np.ndarray] = []
    surf_ao: List[float] = []

    for k, col in cells.items():
        x, y, z = k
        if all((x + dx, y + dy, z + dz) in occ for dx, dy, dz in face_dirs):
            continue
        occ_n = sum(1 for dx, dy, dz in ao_dirs if (x + dx, y + dy, z + dz) in occ)
        ao = max(0.55, 1.0 - 0.032 * occ_n)
        surf_ijk.append(k)
        surf_xyz.append(origin + np.array(k, dtype=np.float32) * vs)
        surf_rgb.append(col)
        surf_ao.append(ao)

    isolated = sum(
        1 for (x, y, z) in occ
        if not any((x + dx, y + dy, z + dz) in occ for dx, dy, dz in face_dirs)
    )

    return {
        "xyz": np.array(surf_xyz, dtype=np.float32) if surf_xyz else np.zeros((0, 3), dtype=np.float32),
        "rgb": np.array(surf_rgb, dtype=np.float32) if surf_rgb else np.zeros((0, 3), dtype=np.float32),
        "ao": np.array(surf_ao, dtype=np.float32) if surf_ao else np.zeros((0,), dtype=np.float32),
        "ijk": np.array(surf_ijk, dtype=np.int32) if surf_ijk else np.zeros((0, 3), dtype=np.int32),
        "occupied_cells": occ,
        "origin": origin.astype(np.float32),
        "isolated_voxels": int(isolated),
        "voxel_size": vs,
    }


@register_component
@dataclass
class VoxelMeshComponent(Component):
    """Watertight high-definition voxel mesh component."""
    element_id: str = ""
    voxel_size: float = 0.02
    motion: str = "static"
    motion_strength: float = 1.0
    motion_speed: float = 1.0
    material_style: str = "STYLE_PBR_SACRED"
    emissive: float = 0.0
    cast_shadow: bool = True
    isolated_voxels: int = 0
    transition_type: str = "flythrough"
    transition_progress: float = 1.0
    xyz: Optional[np.ndarray] = field(default=None, repr=False)
    rgb: Optional[np.ndarray] = field(default=None, repr=False)
    ao: Optional[np.ndarray] = field(default=None, repr=False)
    ijk: Optional[np.ndarray] = field(default=None, repr=False)
    origin: Optional[np.ndarray] = field(default=None, repr=False)
    occupied_cells: Optional[set] = field(default=None, repr=False)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "element_id": self.element_id,
            "voxel_size": float(self.voxel_size),
            "motion": self.motion,
            "motion_strength": float(self.motion_strength),
            "motion_speed": float(self.motion_speed),
            "material_style": self.material_style,
            "emissive": float(self.emissive),
            "cast_shadow": bool(self.cast_shadow),
            "isolated_voxels": int(self.isolated_voxels),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VoxelMeshComponent":
        comp = cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
        if comp.element_id and comp.xyz is None:
            from engine.compat.v6_adapter import V6AssetAdapter
            try:
                loaded = V6AssetAdapter().load_raw_element(comp.element_id)
                surf = build_watertight_voxel_surface(loaded["xyz"], loaded["rgb"], comp.voxel_size)
                comp.xyz = surf["xyz"]
                comp.rgb = surf["rgb"]
                comp.ao = surf["ao"]
                comp.ijk = surf["ijk"]
                comp.origin = surf["origin"]
                comp.occupied_cells = surf["occupied_cells"]
                comp.isolated_voxels = surf["isolated_voxels"]
            except FileNotFoundError:
                pass
        return comp


@register_component
@dataclass
class PointCloudComponent(Component):
    """Feathered luminous point-cloud component (v6.3 4.0 / 2.0 / 0.4 baseline)."""
    element_id: str = ""
    point_size: float = 4.0
    feather: float = 2.0
    glow: float = 0.4
    motion: str = "static"
    motion_strength: float = 1.0
    motion_speed: float = 1.0
    xyz: Optional[np.ndarray] = field(default=None, repr=False)
    rgb: Optional[np.ndarray] = field(default=None, repr=False)
    size: Optional[np.ndarray] = field(default=None, repr=False)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "element_id": self.element_id,
            "point_size": float(self.point_size),
            "feather": float(self.feather),
            "glow": float(self.glow),
            "motion": self.motion,
            "motion_strength": float(self.motion_strength),
            "motion_speed": float(self.motion_speed),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PointCloudComponent":
        comp = cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
        if comp.element_id and comp.xyz is None:
            from engine.compat.v6_adapter import V6AssetAdapter
            try:
                loaded = V6AssetAdapter().load_raw_element(comp.element_id)
                comp.xyz = loaded["xyz"]
                comp.rgb = loaded["rgb"]
                comp.size = loaded["size"]
            except FileNotFoundError:
                pass
        return comp


@register_component
@dataclass
class MeshComponent(Component):
    """Standard 3D PBR / stylized triangle mesh component."""
    mesh_type: str = "cube"  # cube, plane, sphere, cylinder, terrain, obj, gltf
    source_path: str = ""
    albedo: Tuple[float, float, float, float] = (0.85, 0.85, 0.85, 1.0)
    metallic: float = 0.0
    roughness: float = 0.6
    emissive: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    emissive_intensity: float = 0.0
    material_style: str = "STYLE_PBR_SACRED"
    cast_shadow: bool = True
    double_sided: bool = False
    vertices: Optional[np.ndarray] = field(default=None, repr=False)
    normals: Optional[np.ndarray] = field(default=None, repr=False)
    uvs: Optional[np.ndarray] = field(default=None, repr=False)
    indices: Optional[np.ndarray] = field(default=None, repr=False)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mesh_type": self.mesh_type,
            "source_path": self.source_path,
            "albedo": list(self.albedo),
            "metallic": float(self.metallic),
            "roughness": float(self.roughness),
            "emissive": list(self.emissive),
            "emissive_intensity": float(self.emissive_intensity),
            "material_style": self.material_style,
            "cast_shadow": bool(self.cast_shadow),
            "double_sided": bool(self.double_sided),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MeshComponent":
        d = dict(data)
        if "albedo" in d:
            d["albedo"] = tuple(float(x) for x in d["albedo"])
        if "emissive" in d:
            d["emissive"] = tuple(float(x) for x in d["emissive"])
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@register_component
@dataclass
class CameraComponent(Component):
    """3D perspective or 2D orthographic camera component."""
    projection: str = "perspective"  # perspective | orthographic
    fov_deg: float = 50.0
    near: float = 0.05
    far: float = 200.0
    ortho_size: float = 5.0
    is_main: bool = True
    layer_mask: int = 0xFFFFFFFF

    def to_dict(self) -> Dict[str, Any]:
        return {
            "projection": self.projection,
            "fov_deg": float(self.fov_deg),
            "near": float(self.near),
            "far": float(self.far),
            "ortho_size": float(self.ortho_size),
            "is_main": bool(self.is_main),
            "layer_mask": int(self.layer_mask),
        }


@register_component
@dataclass
class LightComponent(Component):
    """Unified light component supporting directional, point, spot, and hemisphere lights."""
    light_type: str = "point"  # directional | point | spot | hemisphere
    color: Tuple[float, float, float] = (1.0, 0.85, 0.55)
    ground_color: Tuple[float, float, float] = (0.08, 0.10, 0.16)
    intensity: float = 1.5
    radius: float = 8.0
    direction: Tuple[float, float, float] = (-0.4, -0.8, -0.3)
    inner_cone_deg: float = 18.0
    outer_cone_deg: float = 32.0
    cast_shadow: bool = False
    flicker: bool = False
    beat_sync: bool = False
    flicker_speed: float = 6.0
    flicker_amount: float = 0.18

    def to_dict(self) -> Dict[str, Any]:
        return {
            "light_type": self.light_type,
            "color": list(self.color),
            "ground_color": list(self.ground_color),
            "intensity": float(self.intensity),
            "radius": float(self.radius),
            "direction": list(self.direction),
            "inner_cone_deg": float(self.inner_cone_deg),
            "outer_cone_deg": float(self.outer_cone_deg),
            "cast_shadow": bool(self.cast_shadow),
            "flicker": bool(self.flicker),
            "beat_sync": bool(self.beat_sync),
            "flicker_speed": float(self.flicker_speed),
            "flicker_amount": float(self.flicker_amount),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LightComponent":
        d = dict(data)
        for k in ("color", "ground_color", "direction"):
            if k in d:
                d[k] = tuple(float(x) for x in d[k])
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@register_component
@dataclass
class RigidBodyComponent(Component):
    """3D/2D rigid body state."""
    body_type: str = "static"  # static | dynamic | kinematic
    mass: float = 1.0
    friction: float = 0.5
    restitution: float = 0.2
    linear_damping: float = 0.02
    angular_damping: float = 0.05
    gravity_scale: float = 1.0
    velocity: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=np.float32))
    angular_velocity: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=np.float32))
    is_grounded: bool = False
    layer: int = 1
    mask: int = 0xFFFFFFFF

    def __post_init__(self) -> None:
        self.velocity = np.asarray(self.velocity, dtype=np.float32).reshape(3)
        self.angular_velocity = np.asarray(self.angular_velocity, dtype=np.float32).reshape(3)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "body_type": self.body_type,
            "mass": float(self.mass),
            "friction": float(self.friction),
            "restitution": float(self.restitution),
            "linear_damping": float(self.linear_damping),
            "angular_damping": float(self.angular_damping),
            "gravity_scale": float(self.gravity_scale),
            "velocity": [float(v) for v in self.velocity],
            "layer": int(self.layer),
            "mask": int(self.mask),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RigidBodyComponent":
        d = dict(data)
        if "velocity" in d:
            d["velocity"] = np.array(d["velocity"], dtype=np.float32)
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@register_component
@dataclass
class ColliderComponent(Component):
    """3D/2D collider shape component."""
    shape: str = "box"  # box | sphere | capsule | plane | voxel_chunk | rect2d | circle2d | polygon2d
    half_extents: Tuple[float, float, float] = (0.5, 0.5, 0.5)
    radius: float = 0.5
    height: float = 1.8
    normal: Tuple[float, float, float] = (0.0, 1.0, 0.0)
    offset: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    is_trigger: bool = False
    trigger_tag: str = ""
    polygon2d: List[Tuple[float, float]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "shape": self.shape,
            "half_extents": list(self.half_extents),
            "radius": float(self.radius),
            "height": float(self.height),
            "normal": list(self.normal),
            "offset": list(self.offset),
            "is_trigger": bool(self.is_trigger),
            "trigger_tag": self.trigger_tag,
            "polygon2d": [list(p) for p in self.polygon2d],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ColliderComponent":
        d = dict(data)
        for k in ("half_extents", "normal", "offset"):
            if k in d:
                d[k] = tuple(float(x) for x in d[k])
        if "polygon2d" in d:
            d["polygon2d"] = [(float(p[0]), float(p[1])) for p in d["polygon2d"]]
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@register_component
@dataclass
class VoxelChunkCollider(Component):
    """Exact integer-lattice voxel collider derived directly from VoxelMeshComponent / HDVoxelGrid."""
    voxel_size: float = 0.02
    origin: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=np.float32))
    occupied_cells: set = field(default_factory=set, repr=False)
    bounds_min: Tuple[float, float, float] = (-0.5, 0.0, -0.5)
    bounds_max: Tuple[float, float, float] = (0.5, 1.0, 0.5)
    is_trigger: bool = False
    trigger_tag: str = ""

    def __post_init__(self) -> None:
        self.origin = np.asarray(self.origin, dtype=np.float32).reshape(3)

    @classmethod
    def from_voxel_mesh(cls, vox: VoxelMeshComponent) -> "VoxelChunkCollider":
        if vox.xyz is not None and len(vox.xyz) > 0:
            bmin = tuple(float(v) for v in (vox.xyz.min(axis=0) - vox.voxel_size * 0.5))
            bmax = tuple(float(v) for v in (vox.xyz.max(axis=0) + vox.voxel_size * 0.5))
            origin = vox.origin if vox.origin is not None else vox.xyz.min(axis=0)
            occ = set(vox.occupied_cells) if vox.occupied_cells else set()
            if not occ and vox.ijk is not None:
                occ = set((int(r[0]), int(r[1]), int(r[2])) for r in vox.ijk)
            return cls(
                voxel_size=float(vox.voxel_size),
                origin=origin,
                occupied_cells=occ,
                bounds_min=bmin,
                bounds_max=bmax,
            )
        return cls(voxel_size=float(vox.voxel_size))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "voxel_size": float(self.voxel_size),
            "origin": [float(v) for v in self.origin],
            "bounds_min": list(self.bounds_min),
            "bounds_max": list(self.bounds_max),
            "is_trigger": bool(self.is_trigger),
            "trigger_tag": self.trigger_tag,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VoxelChunkCollider":
        d = dict(data)
        if "origin" in d:
            d["origin"] = np.array(d["origin"], dtype=np.float32)
        for k in ("bounds_min", "bounds_max"):
            if k in d:
                d[k] = tuple(float(x) for x in d[k])
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@register_component
@dataclass
class Sprite2DComponent(Component):
    """2D sprite / tilemap / vector-overlay layer component."""
    kind: str = "sprite"  # sprite | tilemap | wargame | mg_vector
    width: float = 64.0
    height: float = 64.0
    color: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)
    additive: bool = False
    texture_id: str = ""
    payload: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "width": float(self.width),
            "height": float(self.height),
            "color": list(self.color),
            "additive": bool(self.additive),
            "texture_id": self.texture_id,
            "payload": self.payload,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Sprite2DComponent":
        d = dict(data)
        if "color" in d:
            d["color"] = tuple(float(x) for x in d["color"])
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@register_component
@dataclass
class AudioSource3DComponent(Component):
    """3D positional audio emitter component."""
    clip_id: str = ""
    bus: str = "SFX"
    volume: float = 1.0
    pitch: float = 1.0
    min_dist: float = 1.5
    max_dist: float = 20.0
    rolloff: float = 1.0
    loop: bool = False
    playing: bool = False
    spatial: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "clip_id": self.clip_id,
            "bus": self.bus,
            "volume": float(self.volume),
            "pitch": float(self.pitch),
            "min_dist": float(self.min_dist),
            "max_dist": float(self.max_dist),
            "rolloff": float(self.rolloff),
            "loop": bool(self.loop),
            "playing": bool(self.playing),
            "spatial": bool(self.spatial),
        }


@register_component
@dataclass
class AudioListenerComponent(Component):
    """Marks the entity (usually camera or player) as the 3D audio listener."""
    active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {"active": bool(self.active)}
