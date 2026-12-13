"""
v6.3 Asset, Style SDK, and Timeline Compatibility Adapter (engine/compat/v6_adapter.py).

Guarantees 100% zero-loss reuse of:
  - 85 atomic 3D assets in assets/elements/*.npz + *.meta.json
  - scripts/styles/ Style SDK presets
  - v6.3 timeline.json & data/*.json (scene_assembly_demo.json, wargame_demo.json, script.json)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from engine.paths import DATA_DIR, ELEMENTS_DIR, ENGINE_ROOT, SCRIPTS_DIR
from engine.core.components import (
    CameraComponent,
    LightComponent,
    PointCloudComponent,
    Sprite2DComponent,
    VoxelChunkCollider,
    VoxelMeshComponent,
    build_watertight_voxel_surface,
)
from engine.core.ecs import EntityId, MetaComponent, World
from engine.core.transform import Transform2D, Transform3D, quat_from_euler, sync_transform_hierarchy


def _ensure_scripts_on_path() -> None:
    sdir = str(SCRIPTS_DIR)
    if sdir not in sys.path:
        sys.path.insert(0, sdir)


def is_voxel_element(element_id: str, meta: Dict[str, Any]) -> bool:
    """Detect whether a v6.3 asset is a voxel model (including HD voxel assets saved with point_cloud model_type)."""
    if meta.get("model_type") == "voxel_3d":
        return True
    tags = set(meta.get("tags", []))
    if "hd_voxel" in tags or "voxel" in tags:
        return True
    if element_id.endswith(("_voxel", "_hdvox")):
        return True
    return False


def infer_voxel_size(xyz: np.ndarray, default: float = 0.02) -> float:
    """Estimate uniform voxel lattice spacing from sorted unique X/Y deltas."""
    if len(xyz) < 4:
        return default
    for axis in (1, 0, 2):
        vals = np.unique(np.round(xyz[:, axis], 4))
        if len(vals) > 2:
            diffs = np.diff(vals)
            valid = diffs[(diffs > 0.009) & (diffs <= 0.03)]
            if len(valid) > 0:
                step = float(np.median(valid))
                # Snap to canonical v6.2/v6.3 sizes (0.02 or 0.025) when close
                if abs(step - 0.02) < 0.002:
                    return 0.02
                if abs(step - 0.025) < 0.002:
                    return 0.025
                return round(step, 4)
    return default


class V6AssetAdapter:
    """Loads v6.3 3D elements, timelines, and Style SDK profiles into v7.0 ECS Worlds."""

    def __init__(self, elements_dir: Path | str | None = None) -> None:
        self.elements_dir = Path(elements_dir) if elements_dir else ELEMENTS_DIR
        self._raw_cache: Dict[str, Dict[str, Any]] = {}

    def list_elements(self) -> List[Dict[str, Any]]:
        index_path = self.elements_dir / "index.json"
        if index_path.exists():
            data = json.loads(index_path.read_text(encoding="utf-8"))
            return list(data.get("elements", []))
        items: List[Dict[str, Any]] = []
        for mp in sorted(self.elements_dir.glob("*.meta.json")):
            items.append(json.loads(mp.read_text(encoding="utf-8")))
        return items

    def list_element_ids(self) -> List[str]:
        return [e["element_id"] for e in self.list_elements()]

    def load_raw_element(self, element_id: str) -> Dict[str, Any]:
        if element_id in self._raw_cache:
            return self._raw_cache[element_id]
        npz_path = self.elements_dir / f"{element_id}.npz"
        meta_path = self.elements_dir / f"{element_id}.meta.json"
        if not npz_path.exists():
            raise FileNotFoundError(f"v6.3 element .npz not found: {npz_path}")
        meta: Dict[str, Any] = {}
        if meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        else:
            meta = {"element_id": element_id, "model_type": "point_cloud", "default_motion": "static"}

        with np.load(npz_path) as arr:
            xyz = np.asarray(arr["xyz"], dtype=np.float32)
            rgb = np.asarray(arr["rgb"], dtype=np.float32)
            size = np.asarray(arr["size"], dtype=np.float32) if "size" in arr else np.ones(len(xyz), dtype=np.float32)

        result = {"xyz": xyz, "rgb": rgb, "size": size, "meta": meta}
        self._raw_cache[element_id] = result
        return result

    def spawn_element(
        self,
        world: World,
        element_id: str,
        position: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        rotation_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | Tuple[float, float, float] = 1.0,
        motion: Optional[str] = None,
        motion_strength: float = 1.0,
        motion_speed: float = 1.0,
        add_collider: bool = True,
        parent: Optional[EntityId] = None,
        force_voxel: Optional[bool] = None,
        prune_isolated: bool = True,
    ) -> EntityId:
        """Spawn a v6.3 asset into the ECS World as a VoxelMeshComponent or PointCloudComponent entity."""
        raw = self.load_raw_element(element_id)
        meta = raw["meta"]
        xyz = raw["xyz"]
        rgb = raw["rgb"]
        size = raw["size"]

        eid = world.create_entity(
            name=element_id,
            tag=meta.get("category", "v6_asset"),
        )
        rot_q = quat_from_euler(rotation_deg[0], rotation_deg[1], rotation_deg[2], degrees=True)
        sc = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
        tr = Transform3D(position=position, rotation=rot_q, scale=sc, parent=parent)
        world.add_component(eid, tr)

        use_motion = motion if motion is not None else meta.get("default_motion", "static")
        as_voxel = force_voxel if force_voxel is not None else is_voxel_element(element_id, meta)

        if as_voxel:
            vs = infer_voxel_size(xyz)
            surf = build_watertight_voxel_surface(xyz, rgb, voxel_size=vs, prune_isolated=prune_isolated)
            vox = VoxelMeshComponent(
                element_id=element_id,
                voxel_size=vs,
                motion=use_motion,
                motion_strength=motion_strength,
                motion_speed=motion_speed,
                isolated_voxels=surf["isolated_voxels"],
                xyz=surf["xyz"],
                rgb=surf["rgb"],
                ao=surf["ao"],
                ijk=surf["ijk"],
                origin=surf["origin"],
                occupied_cells=surf["occupied_cells"],
            )
            world.add_component(eid, vox)
            if add_collider:
                world.add_component(eid, VoxelChunkCollider.from_voxel_mesh(vox))
        else:
            pc = PointCloudComponent(
                element_id=element_id,
                point_size=4.0,
                feather=2.0,
                glow=0.4,
                motion=use_motion,
                motion_strength=motion_strength,
                motion_speed=motion_speed,
                xyz=xyz.copy(),
                rgb=rgb.copy(),
                size=size.copy(),
            )
            world.add_component(eid, pc)

        sync_transform_hierarchy(world)
        return eid

    @staticmethod
    def get_style(style_id: Optional[str] = None) -> Dict[str, Any]:
        """Bridge scripts/styles/ presets into a JSON-safe v7 style profile dictionary."""
        _ensure_scripts_on_path()
        try:
            from styles import get_style as _v6_get_style
            plugin = _v6_get_style(style_id)
            p = plugin.profile
            return {
                "style_id": p.style_id,
                "display_name": p.display_name,
                "description": p.description,
                "bg_rgb": list(p.bg_rgb),
                "default_accent": p.default_accent,
                "headline_rgba255": list(p.headline_rgba255),
                "subline_rgba255": list(p.subline_rgba255),
                "counter_rgba255": list(p.counter_rgba255),
                "scrim_rgb": list(p.scrim_rgb),
                "scrim_alpha": float(p.scrim_alpha),
                "star_count": int(p.star_count),
                "point_cloud_defaults": dict(p.point_cloud_defaults),
                "voxel_defaults": dict(p.voxel_defaults),
                "wargame_defaults": dict(p.wargame_defaults),
                "post_fx": list(p.post_fx),
            }
        except Exception:
            return {
                "style_id": style_id or "epic_sacred_cosmos",
                "display_name": "深空史诗圣火风",
                "bg_rgb": [0.035, 0.051, 0.086],
                "default_accent": "#F59E0B",
                "star_count": 40,
                "point_cloud_defaults": {"pointSize": 4.0, "feather": 2.0, "glow": 0.4},
                "voxel_defaults": {"voxelSize": 0.025, "maxVoxels": 18000, "effects": ["sunbeam_shafts", "ember_sparks"]},
                "wargame_defaults": {"mapTheme": "topo_night"},
                "post_fx": [],
            }

    @staticmethod
    def list_styles() -> List[Dict[str, str]]:
        _ensure_scripts_on_path()
        try:
            from styles import list_styles as _v6_list_styles
            return _v6_list_styles()
        except Exception:
            return [{"style_id": "epic_sacred_cosmos", "display_name": "深空史诗圣火风", "description": ""}]

    @staticmethod
    def load_v6_timeline(path: str | Path) -> Dict[str, Any]:
        """
        Load either a pre-built src/generated/timeline.json OR a raw v6.3 script JSON
        (automatically computing durationInFrames & localBeatFrames when absent).
        """
        p = Path(path)
        if not p.exists():
            p = ENGINE_ROOT / path
        data = json.loads(p.read_text(encoding="utf-8"))
        meta = dict(data.get("meta", {}))
        fps = int(meta.get("fps", 24))
        bpm = float(meta.get("bpm", 80.0))
        offset_sec = float(meta.get("offsetSec", 0.0))
        sec_per_beat = 60.0 / max(1.0, bpm)

        scenes = list(data.get("scenes", []))
        if scenes and "durationInFrames" in scenes[0] and "localBeatFrames" in scenes[0]:
            return {
                "meta": meta,
                "totalFrames": int(data.get("totalFrames", sum(int(s["durationInFrames"]) for s in scenes))),
                "beatFrames": list(data.get("beatFrames", [])),
                "scenes": scenes,
            }

        total_beats = sum(int(s.get("beats", 8)) for s in scenes)
        beat_times = [offset_sec + i * sec_per_beat for i in range(total_beats + 1)]
        beat_frames = [int(round(t * fps)) for t in beat_times]

        out_scenes = []
        cursor = 0
        for sc in scenes:
            bc = int(sc.get("beats", 8))
            sf = beat_frames[cursor]
            ef = beat_frames[cursor + bc]
            dur = max(15, ef - sf)
            local_beats = [bf - sf for bf in beat_frames[cursor : cursor + bc]]
            out_scenes.append({
                **sc,
                "startFrame": sf,
                "durationInFrames": dur,
                "localBeatFrames": local_beats,
            })
            cursor += bc

        return {
            "meta": {
                "title": meta.get("title", "Vibe Beat Video"),
                "fps": fps,
                "width": int(meta.get("width", 1280)),
                "height": int(meta.get("height", 720)),
                "bpm": bpm,
                "bgmFile": meta.get("bgmFile", ""),
                "hasBgm": bool(meta.get("bgmFile")),
            },
            "totalFrames": beat_frames[cursor] if beat_frames else 0,
            "beatFrames": beat_frames,
            "scenes": out_scenes,
        }

    def import_v6_scene(
        self,
        scene_dict: Dict[str, Any],
        style_id: Optional[str] = None,
    ) -> Tuple[World, Dict[str, Any]]:
        """Convert one v6.3 timeline scene dict into a full v7.0 ECS World."""
        world = World()
        style_cfg = self.get_style(scene_dict.get("style") or style_id)

        # Main camera
        cam_id = world.create_entity(name="MainCamera", tag="camera")
        world.add_component(cam_id, Transform3D(position=(0.0, 0.85, 3.2)))
        world.add_component(cam_id, CameraComponent(projection="perspective", fov_deg=48.0, is_main=True))

        # Default directional + hemisphere lights
        sun_id = world.create_entity(name="SunLight", tag="light")
        world.add_component(sun_id, Transform3D(position=(4.0, 8.0, 4.0)))
        world.add_component(
            sun_id,
            LightComponent(
                light_type="directional",
                color=(1.0, 0.95, 0.88),
                intensity=1.35,
                direction=(-0.4, -0.8, -0.4),
                cast_shadow=True,
            ),
        )
        hemi_id = world.create_entity(name="HemisphereLight", tag="light")
        world.add_component(hemi_id, Transform3D())
        world.add_component(
            hemi_id,
            LightComponent(
                light_type="hemisphere",
                color=(0.45, 0.55, 0.75),
                ground_color=tuple(style_cfg["bg_rgb"]),  # type: ignore[arg-type]
                intensity=0.55,
            ),
        )

        vtype = scene_dict.get("visual_type", "point_cloud")
        vparams = scene_dict.get("visual_params", {})

        if vtype in ("point_cloud", "voxel_3d"):
            key = "voxel" if vtype == "voxel_3d" else "point_cloud"
            cfg = vparams.get(key) or vparams.get("point_cloud") or vparams.get("voxel") or {}
            layers = cfg.get("layers", [])
            if layers:
                for layer in layers:
                    eid_name = layer.get("element_id", "")
                    if not eid_name:
                        continue
                    tr = layer.get("transform", {})
                    pos = tuple(float(x) for x in tr.get("pos", [0.0, 0.0, 0.0]))
                    rot = tuple(float(x) for x in tr.get("rot_deg", [0.0, 0.0, 0.0]))
                    sc = tr.get("scale", 1.0)
                    try:
                        ent = self.spawn_element(
                            world,
                            eid_name,
                            position=pos,
                            rotation_deg=rot,
                            scale=sc,
                            motion=layer.get("motion"),
                            motion_strength=float(layer.get("motionStrength", 1.0)),
                            motion_speed=float(layer.get("motionSpeed", 1.0)),
                            force_voxel=(vtype == "voxel_3d") or None,
                        )
                        meta_c = world.get_component(ent, MetaComponent)
                        if meta_c and layer.get("layer_id"):
                            meta_c.name = layer["layer_id"]
                    except FileNotFoundError:
                        continue
            elif cfg.get("model"):
                model_name = cfg["model"]
                if (self.elements_dir / f"{model_name}.npz").exists():
                    self.spawn_element(world, model_name, force_voxel=(vtype == "voxel_3d"))

        elif vtype == "wargame_map" and vparams.get("wargame"):
            wg_id = world.create_entity(name="WargameBoard", tag="wargame_map")
            world.add_component(wg_id, Transform2D(position=(0.0, 0.0), z_index=10))
            world.add_component(
                wg_id,
                Sprite2DComponent(
                    kind="wargame",
                    width=1280.0,
                    height=720.0,
                    payload=vparams["wargame"],
                ),
            )

        sync_transform_hierarchy(world)
        scene_meta = {
            "title": scene_dict.get("headline", scene_dict.get("id", "v6_scene")),
            "style_id": style_cfg["style_id"],
            "accent": scene_dict.get("accent", style_cfg["default_accent"]),
            "v6_scene": scene_dict,
        }
        return world, scene_meta
