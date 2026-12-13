"""Game IR (.vgame.json / .vscene.json) Codec & Compact Base64/Int16/Zlib Geometry Encoder."""
from __future__ import annotations

import base64
import json
import zlib
from pathlib import Path
from typing import Any, Dict, List, Tuple
import numpy as np

from engine.compat.v6_adapter import V6AssetAdapter, infer_voxel_size, is_voxel_element
from engine.core.components import PointCloudComponent, VoxelMeshComponent, build_watertight_voxel_surface
from engine.core.ecs import MetaComponent, World
from engine.core.scene_io import load_scene
from engine.core.transform import Transform3D
from engine.paths import ENGINE_ROOT
from engine.render.material import STYLE_PRESET_ORDER


def pack_geometry_b64(xyz: np.ndarray, rgb: np.ndarray, scale_unit: float = 0.001) -> Dict[str, Any]:
    """
    Compress (N, 3) float32 xyz + (N, 3) float32 rgb into Int16 + UInt8 zlib+base64 payload.
    """
    if len(xyz) == 0:
        return {"count": 0, "scale_unit": scale_unit, "xyz_i16_z": "", "rgb_u8_z": ""}
    q_xyz = np.clip(np.round(xyz / scale_unit), -32767, 32767).astype("<i2")
    q_rgb = np.clip(np.round(rgb * 255.0), 0, 255).astype(np.uint8)
    xyz_b64 = base64.b64encode(zlib.compress(q_xyz.tobytes(), level=9)).decode("ascii")
    rgb_b64 = base64.b64encode(zlib.compress(q_rgb.tobytes(), level=9)).decode("ascii")
    return {
        "count": int(len(xyz)),
        "scale_unit": float(scale_unit),
        "xyz_i16_z": xyz_b64,
        "rgb_u8_z": rgb_b64,
    }


def unpack_geometry_b64(packed: Dict[str, Any]) -> Tuple[np.ndarray, np.ndarray]:
    count = int(packed.get("count", 0))
    if count == 0:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.float32)
    scale_unit = float(packed.get("scale_unit", 0.001))
    xyz_raw = zlib.decompress(base64.b64decode(packed["xyz_i16_z"]))
    rgb_raw = zlib.decompress(base64.b64decode(packed["rgb_u8_z"]))
    xyz = np.frombuffer(xyz_raw, dtype="<i2").reshape((count, 3)).astype(np.float32) * scale_unit
    rgb = np.frombuffer(rgb_raw, dtype=np.uint8).reshape((count, 3)).astype(np.float32) / 255.0
    return xyz, rgb


def vscene_to_vgame_ir(world: World, meta: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a .vscene.json World into a platform-agnostic .vgame.json Game IR."""
    entities_ir: List[Dict[str, Any]] = []
    for eid, (tr, vox) in world.query(Transform3D, VoxelMeshComponent):
        m = world.get_component(eid, MetaComponent)
        entities_ir.append({
            "id": m.name if m else f"vox_{eid}",
            "element_id": vox.element_id,
            "kind": "voxel",
            "position": [float(v) for v in tr.position],
            "scale": float(tr.scale[0]),
            "collider": True,
        })
    for eid, (tr, pc) in world.query(Transform3D, PointCloudComponent):
        m = world.get_component(eid, MetaComponent)
        entities_ir.append({
            "id": m.name if m else f"pc_{eid}",
            "element_id": pc.element_id,
            "kind": "point_cloud",
            "position": [float(v) for v in tr.position],
            "scale": float(tr.scale[0]),
        })
    return {
        "schema_version": "7.0",
        "title": meta.get("title", "Vibe Engine v7.0 Game"),
        "style_id": meta.get("style_id", "epic_sacred_cosmos"),
        "controller": "FPS",
        "bpm": 80.0,
        "player": {"position": [0.0, 0.9, 3.8], "speed": 4.2, "jump_speed": 5.2},
        "lights": {
            "directional": {"direction": [-0.45, -0.85, -0.35], "color": [1.0, 0.95, 0.88], "intensity": 1.15},
            "point": [{"id": "sacred_flame", "position": [0.0, 1.35, 0.0], "color": [1.0, 0.6, 0.14], "intensity": 3.5, "radius": 9.0, "flicker": True}],
        },
        "entities": entities_ir,
        "ui": {"title": meta.get("title", "Vibe Game"), "buttons": [{"id": "btn_style", "label": "切换风格", "action": "cycle_style"}]},
    }


def load_game_ir(path: str | Path) -> Dict[str, Any]:
    p = Path(path)
    if not p.exists():
        p = ENGINE_ROOT / path
    data = json.loads(p.read_text(encoding="utf-8"))
    if "entities" in data and isinstance(data["entities"], list) and data["entities"] and "components" in data["entities"][0]:
        world, meta = load_scene(p)
        return vscene_to_vgame_ir(world, meta)
    return data


def encode_vgame_bundle(game_ir: Dict[str, Any]) -> Dict[str, Any]:
    """Resolve referenced v6.3 assets and compress them into a self-contained web-ready payload."""
    adapter = V6AssetAdapter()
    assets_packed: Dict[str, Dict[str, Any]] = {}
    unique_ids = sorted({e.get("element_id", "") for e in game_ir.get("entities", []) if e.get("element_id")})

    for eid in unique_ids:
        raw = adapter.load_raw_element(eid)
        meta = raw["meta"]
        xyz = raw["xyz"]
        rgb = raw["rgb"]
        is_vox = is_voxel_element(eid, meta)
        if is_vox:
            vs = infer_voxel_size(xyz)
            surf = build_watertight_voxel_surface(xyz, rgb, voxel_size=vs, prune_isolated=True)
            s_xyz, s_rgb = surf["xyz"], surf["rgb"]
            bmin = [float(v) for v in s_xyz.min(axis=0)] if len(s_xyz) else [0.0, 0.0, 0.0]
            bmax = [float(v) for v in s_xyz.max(axis=0)] if len(s_xyz) else [0.0, 0.0, 0.0]
            packed = pack_geometry_b64(s_xyz, s_rgb, scale_unit=0.001)
            packed.update({"kind": "voxel", "voxel_size": vs, "bounds_min": bmin, "bounds_max": bmax})
        else:
            packed = pack_geometry_b64(xyz, rgb, scale_unit=0.001)
            packed.update({"kind": "point_cloud", "point_size": 4.0, "feather": 2.0, "glow": 0.4})
        assets_packed[eid] = packed

    styles = {sid: adapter.get_style(sid) for sid in STYLE_PRESET_ORDER}
    return {
        "ir": game_ir,
        "assets": assets_packed,
        "styles": styles,
    }
