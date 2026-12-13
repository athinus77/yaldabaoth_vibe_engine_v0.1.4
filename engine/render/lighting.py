"""Lighting helpers, LightFlicker beat/noise modulation, and LightBatch packing."""
from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple
import numpy as np

from engine.core.components import LightComponent
from engine.core.ecs import EntityId, World
from engine.core.transform import Transform3D


def spawn_directional_light(
    world: World,
    name: str = "SunLight",
    direction: Tuple[float, float, float] = (-0.4, -0.8, -0.4),
    color: Tuple[float, float, float] = (1.0, 0.95, 0.88),
    intensity: float = 1.35,
    cast_shadow: bool = True,
) -> EntityId:
    eid = world.create_entity(name=name, tag="light")
    world.add_component(eid, Transform3D(position=(5.0, 10.0, 5.0)))
    world.add_component(
        eid,
        LightComponent(
            light_type="directional",
            direction=direction,
            color=color,
            intensity=intensity,
            cast_shadow=cast_shadow,
        ),
    )
    return eid


def spawn_point_light(
    world: World,
    name: str = "PointLight",
    position: Tuple[float, float, float] = (0.0, 1.5, 0.0),
    color: Tuple[float, float, float] = (1.0, 0.6, 0.14),
    intensity: float = 3.5,
    radius: float = 8.0,
    flicker: bool = False,
    beat_sync: bool = False,
) -> EntityId:
    eid = world.create_entity(name=name, tag="light")
    world.add_component(eid, Transform3D(position=position))
    world.add_component(
        eid,
        LightComponent(
            light_type="point",
            color=color,
            intensity=intensity,
            radius=radius,
            flicker=flicker,
            beat_sync=beat_sync,
        ),
    )
    return eid


def spawn_spot_light(
    world: World,
    name: str = "SpotLight",
    position: Tuple[float, float, float] = (0.0, 4.0, 2.0),
    direction: Tuple[float, float, float] = (0.0, -1.0, -0.3),
    color: Tuple[float, float, float] = (1.0, 0.92, 0.78),
    intensity: float = 3.0,
    radius: float = 12.0,
    inner_cone_deg: float = 18.0,
    outer_cone_deg: float = 32.0,
) -> EntityId:
    eid = world.create_entity(name=name, tag="light")
    world.add_component(eid, Transform3D(position=position))
    world.add_component(
        eid,
        LightComponent(
            light_type="spot",
            direction=direction,
            color=color,
            intensity=intensity,
            radius=radius,
            inner_cone_deg=inner_cone_deg,
            outer_cone_deg=outer_cone_deg,
        ),
    )
    return eid


def spawn_hemisphere_light(
    world: World,
    name: str = "HemisphereLight",
    sky_color: Tuple[float, float, float] = (0.45, 0.55, 0.75),
    ground_color: Tuple[float, float, float] = (0.08, 0.10, 0.16),
    intensity: float = 0.55,
) -> EntityId:
    eid = world.create_entity(name=name, tag="light")
    world.add_component(eid, Transform3D())
    world.add_component(
        eid,
        LightComponent(
            light_type="hemisphere",
            color=sky_color,
            ground_color=ground_color,
            intensity=intensity,
        ),
    )
    return eid


def pack_light_ubo_buffer(lights: Dict[str, List[Dict[str, Any]]]) -> bytes:
    """Pack up to 16 point lights + 1 directional light into a std140-aligned binary buffer."""
    arr = np.zeros((1 + 16, 8), dtype=np.float32)
    dirs = lights.get("directional", [])
    if dirs:
        d = dirs[0]
        arr[0, :3] = d.get("direction", (-0.4, -0.8, -0.4))
        arr[0, 3] = float(d.get("intensity", 1.0))
        arr[0, 4:7] = d.get("color", (1.0, 0.95, 0.88))
    for i, pt in enumerate(lights.get("point", [])[:16]):
        arr[1 + i, :3] = pt.get("position", (0.0, 0.0, 0.0))
        arr[1 + i, 3] = float(pt.get("radius", 6.0))
        arr[1 + i, 4:7] = pt.get("color", (1.0, 0.6, 0.2))
        arr[1 + i, 7] = float(pt.get("intensity", 2.0))
    return arr.tobytes()
