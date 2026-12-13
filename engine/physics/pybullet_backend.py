"""Optional PyBullet 3D Rigid-Body Physics Backend (strict lazy import)."""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple
import numpy as np

from engine.core.components import ColliderComponent, RigidBodyComponent, VoxelChunkCollider
from engine.core.ecs import EntityId, World
from engine.core.event_bus import EventBus
from engine.core.transform import Transform3D
from .backend import IPhysicsBackend, LitePhysicsBackend, RaycastHit


class PyBulletBackend(IPhysicsBackend):
    """
    High-precision PyBullet rigid-body physics backend with automatic synchronization
    to ECS Transform3D and delegation of VoxelChunk/2D queries to LitePhysicsBackend.
    """

    backend_name = "pybullet"

    def __init__(self, gravity: Tuple[float, float, float] = (0.0, -9.81, 0.0)) -> None:
        super().__init__(gravity)
        import pybullet as pb  # lazy import

        self._pb = pb
        self._client = pb.connect(pb.DIRECT)
        pb.setGravity(gravity[0], gravity[1], gravity[2], physicsClientId=self._client)
        self._bodies: Dict[EntityId, int] = {}
        self._lite = LitePhysicsBackend(gravity=gravity)

    def _sync_entity(self, eid: EntityId, tr: Transform3D, col: ColliderComponent, rb: Optional[RigidBodyComponent]) -> None:
        if eid in self._bodies:
            return
        pb = self._pb
        mass = float(rb.mass) if (rb and rb.body_type == "dynamic") else 0.0
        if col.shape == "sphere":
            cid = pb.createCollisionShape(pb.GEOM_SPHERE, radius=col.radius, physicsClientId=self._client)
        elif col.shape == "plane":
            cid = pb.createCollisionShape(pb.GEOM_PLANE, planeNormal=list(col.normal), physicsClientId=self._client)
        else:
            cid = pb.createCollisionShape(pb.GEOM_BOX, halfExtents=list(col.half_extents), physicsClientId=self._client)
        bid = pb.createMultiBody(
            baseMass=mass,
            baseCollisionShapeIndex=cid,
            basePosition=[float(x) for x in tr.position],
            baseOrientation=[float(x) for x in tr.rotation],
            physicsClientId=self._client,
        )
        if rb is not None:
            pb.changeDynamics(bid, -1, restitution=rb.restitution, lateralFriction=rb.friction, physicsClientId=self._client)
        self._bodies[eid] = bid

    def step(self, world: World, fixed_dt: float, event_bus: Optional[EventBus] = None) -> None:
        pb = self._pb
        pb.setGravity(float(self.gravity[0]), float(self.gravity[1]), float(self.gravity[2]), physicsClientId=self._client)
        pb.setTimeStep(float(fixed_dt), physicsClientId=self._client)
        for eid, (tr, col) in world.query(Transform3D, ColliderComponent):
            if col.is_trigger or col.shape in ("rect2d", "circle2d", "polygon2d"):
                continue
            rb = world.get_component(eid, RigidBodyComponent)
            self._sync_entity(eid, tr, col, rb)
        pb.stepSimulation(physicsClientId=self._client)
        for eid, bid in self._bodies.items():
            rb = world.get_component(eid, RigidBodyComponent)
            tr = world.get_component(eid, Transform3D)
            if tr is not None and rb is not None and rb.body_type == "dynamic":
                pos, orn = pb.getBasePositionAndOrientation(bid, physicsClientId=self._client)
                tr.position[:] = np.array(pos, dtype=np.float32)
                tr.rotation[:] = np.array(orn, dtype=np.float32)
                tr.mark_dirty(world)
        # Also evaluate VoxelChunkCollider, 2D colliders, and triggers via LitePhysicsBackend
        from engine.physics.backend import _get_world_aabb
        new_triggers = set()
        cols = []
        for eid, (tr, col) in world.query(Transform3D, ColliderComponent):
            cols.append((eid, tr, col, None, world.get_component(eid, RigidBodyComponent)))
        for eid, (tr, vcol) in world.query(Transform3D, VoxelChunkCollider):
            cols.append((eid, tr, None, vcol, world.get_component(eid, RigidBodyComponent)))

        for i, (eid_a, tr_a, col_a, vcol_a, rb_a) in enumerate(cols):
            is_trig_a = (col_a.is_trigger if col_a else False) or (vcol_a.is_trigger if vcol_a else False)
            amin, amax = _get_world_aabb(eid_a, tr_a, col_a, vcol_a, world)
            for j, (eid_b, tr_b, col_b, vcol_b, rb_b) in enumerate(cols):
                if i == j:
                    continue
                is_trig_b = (col_b.is_trigger if col_b else False) or (vcol_b.is_trigger if vcol_b else False)
                bmin, bmax = _get_world_aabb(eid_b, tr_b, col_b, vcol_b, world)
                if is_trig_b and not is_trig_a:
                    if np.all(amax > bmin) and np.all(amin < bmax):
                        new_triggers.add((eid_b, eid_a))
                elif vcol_b is not None and rb_a is not None and rb_a.body_type in ("dynamic", "kinematic") and not is_trig_a:
                    self._lite._resolve_voxel_collision(tr_a, rb_a, amin, amax, tr_b, vcol_b, world)

        self._lite._emit_triggers(world, new_triggers, event_bus)

    def raycast(self, world: World, origin, direction, max_dist: float = 100.0, layer_mask: int = 0xFFFFFFFF, ignore_triggers: bool = True, ignore_entities=None) -> Optional[RaycastHit]:
        return self._lite.raycast(world, origin, direction, max_dist=max_dist, layer_mask=layer_mask, ignore_triggers=ignore_triggers, ignore_entities=ignore_entities)

    def overlap_sphere(self, world: World, center, radius: float, layer_mask: int = 0xFFFFFFFF) -> List[EntityId]:
        return self._lite.overlap_sphere(world, center, radius, layer_mask=layer_mask)
