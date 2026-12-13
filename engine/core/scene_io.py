"""Scene serialization (.vscene.json), hot-reload, and Prefab instantiation."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from .ecs import Component, EntityId, MetaComponent, World, get_component_class
from .transform import Transform2D, Transform3D, sync_transform_hierarchy
from .components import (
    ColliderComponent,
    LightComponent,
    PointCloudComponent,
    VoxelChunkCollider,
    VoxelMeshComponent,
)


class Prefab:
    """Reusable entity factory template."""

    def __init__(self, prefab_id: str, builder: Callable[..., EntityId], description: str = "") -> None:
        self.prefab_id = prefab_id
        self.builder = builder
        self.description = description

    def instantiate(self, world: World, **kwargs: Any) -> EntityId:
        return self.builder(world, **kwargs)


class PrefabRegistry:
    """Registry of named Prefabs for one-call level assembly."""

    def __init__(self) -> None:
        self._prefabs: Dict[str, Prefab] = {}

    def register(self, prefab: Prefab) -> None:
        self._prefabs[prefab.prefab_id] = prefab

    def get(self, prefab_id: str) -> Optional[Prefab]:
        return self._prefabs.get(prefab_id)

    def spawn(self, prefab_id: str, world: World, **kwargs: Any) -> EntityId:
        pf = self._prefabs.get(prefab_id)
        if pf is None:
            raise KeyError(f"Unknown prefab: {prefab_id!r}")
        return pf.instantiate(world, **kwargs)

    def list_ids(self) -> List[str]:
        return sorted(self._prefabs.keys())


def _build_sacred_fire_altar_prefab(
    world: World,
    position: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    lit: bool = True,
) -> EntityId:
    from engine.compat.v6_adapter import V6AssetAdapter

    adapter = V6AssetAdapter()
    altar_id = adapter.spawn_element(
        world,
        "hd_sacred_fire_altar_voxel",
        position=position,
        add_collider=True,
    )
    meta = world.get_component(altar_id, MetaComponent)
    if meta:
        meta.name = "SacredFireAltar"
        meta.tag = "altar"

    flame_id = world.create_entity(name="SacredAltarLight", tag="altar_flame")
    ftr = Transform3D(position=(0.0, 1.35, 0.0), parent=altar_id)
    world.add_component(flame_id, ftr)
    world.add_component(
        flame_id,
        LightComponent(
            light_type="point",
            color=(1.0, 0.60, 0.14),
            intensity=3.5 if lit else 0.0,
            radius=9.0,
            flicker=True,
            beat_sync=True,
        ),
    )

    zone_id = world.create_entity(name="AltarInteractZone", tag="altar_zone")
    world.add_component(zone_id, Transform3D(position=(0.0, 0.7, 0.0), parent=altar_id))
    world.add_component(
        zone_id,
        ColliderComponent(
            shape="box",
            half_extents=(1.6, 1.2, 1.6),
            is_trigger=True,
            trigger_tag="altar_zone",
        ),
    )
    sync_transform_hierarchy(world)
    return altar_id


DEFAULT_PREFABS = PrefabRegistry()
DEFAULT_PREFABS.register(
    Prefab(
        "sacred_fire_altar",
        _build_sacred_fire_altar_prefab,
        "HD Sacred Fire Altar with dynamic point light, VoxelChunkCollider, and interaction trigger",
    )
)


def serialize_world(world: World, scene_meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Serialize a World + environment/camera/UI metadata into a .vscene.json dictionary."""
    entities_out: List[Dict[str, Any]] = []
    for eid in sorted(world.all_entities(include_disabled=True)):
        comps_out: Dict[str, Any] = {}
        for comp in world.get_all_components(eid):
            cname = type(comp).__name__
            comps_out[cname] = comp.to_dict()
        entities_out.append({
            "id": int(eid),
            "enabled": bool(world.is_enabled(eid)),
            "components": comps_out,
        })

    return {
        "schema_version": "7.0",
        "meta": dict(scene_meta or {}),
        "entities": entities_out,
    }


def deserialize_world(
    data: Dict[str, Any],
    world: Optional[World] = None,
) -> Tuple[World, Dict[str, Any]]:
    """Reconstruct a World from a serialized .vscene.json dictionary."""
    w = world if world is not None else World()
    id_map: Dict[int, EntityId] = {}

    entities = data.get("entities", [])
    # Pass 1: create all entities and attach components
    pending_parent_links: List[Tuple[EntityId, Any, int]] = []
    for ent_data in entities:
        old_id = int(ent_data["id"])
        enabled = bool(ent_data.get("enabled", True))
        eid = w.create_entity(enabled=enabled, with_meta=False)
        id_map[old_id] = eid

        comps = ent_data.get("components", {})
        for cname, cdict in comps.items():
            cls = get_component_class(cname)
            if cls is None:
                continue
            comp = cls.from_dict(dict(cdict))
            w.add_component(eid, comp)
            if isinstance(comp, (Transform3D, Transform2D)) and comp.parent is not None:
                pending_parent_links.append((eid, comp, int(comp.parent)))

    # Pass 2: remap parent EntityIds and rebuild VoxelChunkCollider occupancy if needed
    for eid, comp, old_pid in pending_parent_links:
        comp.parent = id_map.get(old_pid)
        comp.mark_dirty()

    for eid, (vox,) in w.query(VoxelMeshComponent, include_disabled=True):
        col = w.get_component(eid, VoxelChunkCollider)
        if col is not None and not col.occupied_cells and vox.occupied_cells:
            col.occupied_cells = set(vox.occupied_cells)
            col.origin = vox.origin.copy() if vox.origin is not None else col.origin

    sync_transform_hierarchy(w)
    return w, dict(data.get("meta", {}))


def save_scene(world: World, path: str | Path, scene_meta: Optional[Dict[str, Any]] = None) -> Path:
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = serialize_world(world, scene_meta=scene_meta)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out_path


def load_scene(path: str | Path, world: Optional[World] = None) -> Tuple[World, Dict[str, Any]]:
    src = Path(path)
    data = json.loads(src.read_text(encoding="utf-8"))
    return deserialize_world(data, world=world)
