"""Phase 4 tests: LitePhysicsBackend, VoxelChunkCollider, Triggers, Raycast, 2D Physics, Particles."""
from __future__ import annotations

import math
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.compat import V6AssetAdapter
from engine.core import (
    CameraComponent,
    ColliderComponent,
    EventBus,
    RigidBodyComponent,
    Transform2D,
    Transform3D,
    VoxelChunkCollider,
    World,
    sync_transform_hierarchy,
)
from engine.physics import (
    LitePhysicsBackend,
    ParticleEmitterComponent,
    create_physics_backend,
    screen_point_to_ray,
)


def test_free_fall_sphere_restitution_bounce():
    world = World()
    phys = LitePhysicsBackend(gravity=(0.0, -9.81, 0.0))

    ground = world.create_entity(name="Ground")
    world.add_component(ground, Transform3D(position=(0.0, 0.0, 0.0)))
    world.add_component(ground, ColliderComponent(shape="plane", normal=(0.0, 1.0, 0.0)))
    world.add_component(ground, RigidBodyComponent(body_type="static", restitution=0.0))

    ball = world.create_entity(name="Ball")
    btr = Transform3D(position=(0.0, 5.0, 0.0))
    brb = RigidBodyComponent(body_type="dynamic", mass=1.0, restitution=0.81, linear_damping=0.0)
    world.add_component(ball, btr)
    world.add_component(ball, brb)
    world.add_component(ball, ColliderComponent(shape="sphere", radius=0.5))

    dt = 1.0 / 60.0
    max_after_bounce = 0.0
    bounced = False
    for _ in range(180):
        phys.step(world, dt)
        if brb.velocity[1] > 0.5:
            bounced = True
        if bounced:
            max_after_bounce = max(max_after_bounce, float(btr.position[1]))

    assert bounced
    # Drop height above plane is 5.0 - 0.5 = 4.5m -> bounce peak ~ 0.5 + 4.5 * (0.81^2) = 3.45m
    expected_peak = 0.5 + 4.5 * (0.81 ** 2)
    assert abs(max_after_bounce - expected_peak) < 0.35


def test_voxel_chunk_collider_and_trigger_zone():
    world = World()
    phys = create_physics_backend("auto")
    bus = EventBus()
    events = []
    bus.subscribe("on_trigger_enter", lambda e: events.append(("enter", e["tag"])))
    bus.subscribe("on_trigger_exit", lambda e: events.append(("exit", e["tag"])))

    adapter = V6AssetAdapter()
    altar = adapter.spawn_element(world, "hd_sacred_fire_altar_voxel", position=(0.0, 0.0, 0.0), add_collider=True)
    assert world.get_component(altar, VoxelChunkCollider) is not None

    zone = world.create_entity(name="AltarZone")
    world.add_component(zone, Transform3D(position=(0.0, 0.6, 1.0)))
    world.add_component(zone, ColliderComponent(shape="box", half_extents=(1.2, 1.0, 0.8), is_trigger=True, trigger_tag="altar_zone"))

    player = world.create_entity(name="Player")
    ptr = Transform3D(position=(0.0, 0.6, 2.5))
    prb = RigidBodyComponent(body_type="kinematic")
    world.add_component(player, ptr)
    world.add_component(player, prb)
    world.add_component(player, ColliderComponent(shape="capsule", radius=0.35, height=1.2))

    # Walk forward toward altar (negative Z)
    for _ in range(90):
        ptr.position[2] -= 0.05
        ptr.mark_dirty(world)
        phys.step(world, 1.0 / 60.0, event_bus=bus)

    assert ("enter", "altar_zone") in events
    # Player must be blocked outside altar solid core (not penetrated to z=0)
    assert ptr.position[2] > 0.35


def test_raycast_and_screen_point_to_ray_accuracy():
    world = World()
    phys = LitePhysicsBackend()

    cam = world.create_entity(name="Cam")
    ctr = Transform3D(position=(0.0, 0.0, 5.0))
    cc = CameraComponent(fov_deg=60.0)
    world.add_component(cam, ctr)
    world.add_component(cam, cc)

    targets = []
    for i, x in enumerate((-2.0, 0.0, 2.0)):
        e = world.create_entity(name=f"Artifact_{i}")
        world.add_component(e, Transform3D(position=(x, 0.0, 0.0)))
        world.add_component(e, ColliderComponent(shape="box", half_extents=(0.5, 0.5, 0.5)))
        targets.append(e)

    # Center screen click hits middle artifact (targets[1]) at z = 0.5 -> distance = 4.5
    ro, rd = screen_point_to_ray(ctr, cc, 640.0, 360.0, 1280, 720, world)
    hit = phys.raycast(world, ro, rd, max_dist=50.0)
    assert hit is not None
    assert hit.entity_id == targets[1]
    assert abs(hit.distance - 4.5) < 1e-4
    assert abs(float(hit.point[2]) - 0.5) < 1e-4

    # Overlap sphere check
    near = phys.overlap_sphere(world, (2.0, 0.0, 0.0), 0.75)
    assert targets[2] in near and targets[0] not in near


def test_2d_collision_and_particles():
    world = World()
    phys = LitePhysicsBackend()

    wall = world.create_entity(name="Wall2D")
    world.add_component(wall, Transform2D(position=(100.0, 100.0)))
    world.add_component(wall, ColliderComponent(shape="rect2d", half_extents=(20.0, 20.0)))
    world.add_component(wall, RigidBodyComponent(body_type="static"))

    p2d = world.create_entity(name="Player2D")
    tr2 = Transform2D(position=(75.0, 100.0))
    world.add_component(p2d, tr2)
    world.add_component(p2d, ColliderComponent(shape="rect2d", half_extents=(10.0, 10.0)))
    world.add_component(p2d, RigidBodyComponent(body_type="kinematic"))

    phys.step(world, 1.0 / 60.0)
    assert tr2.position[0] <= 70.0 + 1e-4

    em = ParticleEmitterComponent(rate=30.0, beat_burst=10, bounce=True, ground_y=0.0)
    em.step(np.array([0.0, 0.5, 0.0], dtype=np.float32), 0.1, beat_triggered=True)
    assert em.active_count >= 10
    xyz, rgb, sz = em.get_render_arrays()
    assert len(xyz) == em.active_count and len(rgb) == em.active_count and len(sz) == em.active_count
