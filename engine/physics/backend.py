"""
Unified 3D & 2D Physics Abstraction (IPhysicsBackend) + Zero-Dependency LitePhysicsBackend.
"""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple
import numpy as np

from engine.core.components import (
    CameraComponent,
    ColliderComponent,
    RigidBodyComponent,
    VoxelChunkCollider,
)
from engine.core.ecs import EntityId, MetaComponent, World
from engine.core.event_bus import EventBus
from engine.core.transform import Transform2D, Transform3D, mat4_look_at, mat4_perspective, sync_transform_hierarchy

LAYER_TERRAIN = 1 << 0
LAYER_PLAYER = 1 << 1
LAYER_ENEMY = 1 << 2
LAYER_PROJECTILE = 1 << 3
LAYER_TRIGGER = 1 << 4


@dataclass
class RaycastHit:
    entity_id: EntityId
    point: np.ndarray
    normal: np.ndarray
    distance: float


def screen_point_to_ray(
    camera_tr: Transform3D,
    camera_comp: CameraComponent,
    mouse_x: float,
    mouse_y: float,
    viewport_w: int,
    viewport_h: int,
    world: Optional[World] = None,
) -> Tuple[np.ndarray, np.ndarray]:
    """Unproject screen pixel (top-left origin) into world-space (ray_origin, ray_dir)."""
    ndc_x = (2.0 * float(mouse_x)) / max(1.0, float(viewport_w)) - 1.0
    ndc_y = 1.0 - (2.0 * float(mouse_y)) / max(1.0, float(viewport_h))

    eye = camera_tr.get_world_position(world)
    fwd = camera_tr.forward()
    up = camera_tr.up()
    view = mat4_look_at(eye, eye + fwd, up)
    aspect = float(viewport_w) / max(1.0, float(viewport_h))
    proj = mat4_perspective(camera_comp.fov_deg, aspect, camera_comp.near, camera_comp.far)
    inv_vp = np.linalg.inv(proj @ view)

    p_near = inv_vp @ np.array([ndc_x, ndc_y, -1.0, 1.0], dtype=np.float32)
    p_far = inv_vp @ np.array([ndc_x, ndc_y, 1.0, 1.0], dtype=np.float32)
    p_near = p_near[:3] / p_near[3]
    p_far = p_far[:3] / p_far[3]
    direction = p_far - p_near
    n = float(np.linalg.norm(direction))
    if n > 1e-8:
        direction /= n
    return eye.astype(np.float32), direction.astype(np.float32)


def _get_world_aabb(
    eid: EntityId,
    tr: Transform3D,
    col: Optional[ColliderComponent],
    vox_col: Optional[VoxelChunkCollider],
    world: World,
) -> Tuple[np.ndarray, np.ndarray]:
    pos = tr.get_world_position(world)
    scale = np.abs(tr.scale)
    if vox_col is not None:
        bmin = pos + np.asarray(vox_col.bounds_min, dtype=np.float32) * scale
        bmax = pos + np.asarray(vox_col.bounds_max, dtype=np.float32) * scale
        return bmin, bmax
    assert col is not None
    center = pos + np.asarray(col.offset, dtype=np.float32) * scale
    if col.shape == "sphere":
        r = col.radius * float(np.max(scale))
        ext = np.array([r, r, r], dtype=np.float32)
    elif col.shape == "capsule":
        r = col.radius * float(max(scale[0], scale[2]))
        hy = max(r, col.height * 0.5 * float(scale[1]))
        ext = np.array([r, hy, r], dtype=np.float32)
    elif col.shape == "plane":
        return np.array([-1e5, center[1] - 1.0, -1e5], dtype=np.float32), np.array([1e5, center[1], 1e5], dtype=np.float32)
    else:
        ext = np.asarray(col.half_extents, dtype=np.float32) * scale
    return center - ext, center + ext


def _ray_aabb(origin: np.ndarray, direction: np.ndarray, bmin: np.ndarray, bmax: np.ndarray, max_dist: float) -> Optional[Tuple[float, np.ndarray]]:
    tmin = 0.0
    tmax = max_dist
    hit_normal = np.zeros(3, dtype=np.float32)
    for axis in range(3):
        d = float(direction[axis])
        o = float(origin[axis])
        if abs(d) < 1e-8:
            if o < bmin[axis] or o > bmax[axis]:
                return None
        else:
            inv_d = 1.0 / d
            t1 = (float(bmin[axis]) - o) * inv_d
            t2 = (float(bmax[axis]) - o) * inv_d
            n_sign = -1.0 if d > 0.0 else 1.0
            if t1 > t2:
                t1, t2 = t2, t1
            if t1 > tmin:
                tmin = t1
                hit_normal[:] = 0.0
                hit_normal[axis] = n_sign
            if t2 < tmax:
                tmax = t2
            if tmin > tmax:
                return None
    if tmin < 0.0 or tmin > max_dist:
        return None
    return tmin, hit_normal


def _ray_sphere(origin: np.ndarray, direction: np.ndarray, center: np.ndarray, radius: float, max_dist: float) -> Optional[Tuple[float, np.ndarray]]:
    oc = origin - center
    b = float(np.dot(oc, direction))
    c = float(np.dot(oc, oc)) - radius * radius
    disc = b * b - c
    if disc < 0.0:
        return None
    sq = math.sqrt(disc)
    t = -b - sq
    if t < 0.0:
        t = -b + sq
    if t < 0.0 or t > max_dist:
        return None
    pt = origin + direction * t
    nrm = pt - center
    nl = float(np.linalg.norm(nrm))
    return t, (nrm / nl if nl > 1e-7 else np.array([0.0, 1.0, 0.0], dtype=np.float32))


class IPhysicsBackend(ABC):
    """Abstract interface implemented by LitePhysicsBackend and PyBulletBackend."""

    backend_name: str = "abstract"

    def __init__(self, gravity: Tuple[float, float, float] = (0.0, -9.81, 0.0)) -> None:
        self.gravity = np.asarray(gravity, dtype=np.float32)
        self._active_triggers: Set[Tuple[EntityId, EntityId]] = set()

    def set_gravity(self, gx: float, gy: float, gz: float) -> None:
        self.gravity = np.array([gx, gy, gz], dtype=np.float32)

    @abstractmethod
    def step(self, world: World, fixed_dt: float, event_bus: Optional[EventBus] = None) -> None:
        pass

    @abstractmethod
    def raycast(
        self,
        world: World,
        origin: Tuple[float, float, float] | np.ndarray,
        direction: Tuple[float, float, float] | np.ndarray,
        max_dist: float = 100.0,
        layer_mask: int = 0xFFFFFFFF,
        ignore_triggers: bool = True,
        ignore_entities: Optional[Set[EntityId]] = None,
    ) -> Optional[RaycastHit]:
        pass

    @abstractmethod
    def overlap_sphere(
        self,
        world: World,
        center: Tuple[float, float, float] | np.ndarray,
        radius: float,
        layer_mask: int = 0xFFFFFFFF,
    ) -> List[EntityId]:
        pass


class LitePhysicsBackend(IPhysicsBackend):
    """Pure Python/NumPy deterministic 3D & 2D physics engine (zero C++ build deps)."""

    backend_name = "lite"

    @staticmethod
    def apply_force(rb: RigidBodyComponent, force: Tuple[float, float, float] | np.ndarray, fixed_dt: float) -> None:
        if rb.body_type != "dynamic" or rb.mass <= 0.0:
            return
        rb.velocity += (np.asarray(force, dtype=np.float32) / rb.mass) * float(fixed_dt)

    @staticmethod
    def apply_impulse(rb: RigidBodyComponent, impulse: Tuple[float, float, float] | np.ndarray) -> None:
        if rb.body_type != "dynamic" or rb.mass <= 0.0:
            return
        rb.velocity += np.asarray(impulse, dtype=np.float32) / rb.mass

    def _emit_triggers(
        self,
        world: World,
        new_overlaps: Set[Tuple[EntityId, EntityId]],
        event_bus: Optional[EventBus],
    ) -> None:
        if event_bus is None:
            self._active_triggers = new_overlaps
            return

        def _tag(eid: EntityId) -> str:
            c = world.get_component(eid, ColliderComponent)
            if c and c.trigger_tag:
                return c.trigger_tag
            vc = world.get_component(eid, VoxelChunkCollider)
            if vc and vc.trigger_tag:
                return vc.trigger_tag
            m = world.get_component(eid, MetaComponent)
            return m.tag if m else ""

        entered = new_overlaps - self._active_triggers
        stayed = new_overlaps & self._active_triggers
        exited = self._active_triggers - new_overlaps

        for trig_id, other_id in sorted(entered):
            event_bus.emit("on_trigger_enter", trigger=trig_id, other=other_id, tag=_tag(trig_id))
        for trig_id, other_id in sorted(stayed):
            event_bus.emit("on_trigger_stay", trigger=trig_id, other=other_id, tag=_tag(trig_id))
        for trig_id, other_id in sorted(exited):
            event_bus.emit("on_trigger_exit", trigger=trig_id, other=other_id, tag=_tag(trig_id))
        self._active_triggers = new_overlaps

    def _resolve_voxel_collision(
        self,
        dyn_tr: Transform3D,
        dyn_rb: Optional[RigidBodyComponent],
        dyn_min: np.ndarray,
        dyn_max: np.ndarray,
        vox_tr: Transform3D,
        vox_col: VoxelChunkCollider,
        world: World,
    ) -> bool:
        vpos = vox_tr.get_world_position(world)
        vs = float(vox_col.voxel_size)
        scale = np.abs(vox_tr.scale)
        # Quick AABB reject
        vbmin = vpos + np.asarray(vox_col.bounds_min, dtype=np.float32) * scale
        vbmax = vpos + np.asarray(vox_col.bounds_max, dtype=np.float32) * scale
        if np.any(dyn_max <= vbmin) or np.any(dyn_min >= vbmax):
            return False

        # If occupied_cells is empty, fall back to bounding box push-out
        if not vox_col.occupied_cells:
            return self._resolve_aabb_pair(dyn_tr, dyn_rb, dyn_min, dyn_max, vbmin, vbmax, 0.2)

        # Check intersecting integer voxel cells
        local_min = (dyn_min - vpos) / np.maximum(scale, 1e-4) - vox_col.origin
        local_max = (dyn_max - vpos) / np.maximum(scale, 1e-4) - vox_col.origin
        i0 = np.floor(local_min / vs + 0.5).astype(np.int32)
        i1 = np.floor(local_max / vs + 0.5).astype(np.int32)

        # Clamp loop size for safety
        if int(np.prod(np.maximum(1, i1 - i0 + 1))) > 4096:
            return self._resolve_aabb_pair(dyn_tr, dyn_rb, dyn_min, dyn_max, vbmin, vbmax, 0.2)

        collided = False
        half_vs = 0.5 * vs * scale
        for ix in range(int(i0[0]), int(i1[0]) + 1):
            for iy in range(int(i0[1]), int(i1[1]) + 1):
                for iz in range(int(i0[2]), int(i1[2]) + 1):
                    if (ix, iy, iz) not in vox_col.occupied_cells:
                        continue
                    cell_center = vpos + (vox_col.origin + np.array([ix, iy, iz], dtype=np.float32) * vs) * scale
                    cmin = cell_center - half_vs
                    cmax = cell_center + half_vs
                    cur_min = dyn_tr.position - (dyn_max - dyn_min) * 0.5
                    cur_max = dyn_tr.position + (dyn_max - dyn_min) * 0.5
                    # Wait: adjust using delta from original dyn center
                    if self._resolve_aabb_pair(dyn_tr, dyn_rb, dyn_min, dyn_max, cmin, cmax, 0.0):
                        collided = True
                        shift = dyn_tr.position - (dyn_min + dyn_max) * 0.5
                        # Re-compute dyn_min/max after pushout
                        half = (dyn_max - dyn_min) * 0.5
                        dyn_min = dyn_tr.position - half
                        dyn_max = dyn_tr.position + half
        return collided

    @staticmethod
    def _resolve_aabb_pair(
        dyn_tr: Transform3D,
        dyn_rb: Optional[RigidBodyComponent],
        dmin: np.ndarray,
        dmax: np.ndarray,
        smin: np.ndarray,
        smax: np.ndarray,
        restitution: float,
    ) -> bool:
        overlaps = np.minimum(dmax, smax) - np.maximum(dmin, smin)
        if np.any(overlaps <= 0.0):
            return False
        axis = int(np.argmin(overlaps))
        pen = float(overlaps[axis])
        dc = 0.5 * (dmin[axis] + dmax[axis])
        sc = 0.5 * (smin[axis] + smax[axis])
        sign = 1.0 if dc >= sc else -1.0
        dyn_tr.position[axis] += sign * pen
        dyn_tr.mark_dirty()
        if dyn_rb is not None:
            if sign > 0.0 and axis == 1:
                dyn_rb.is_grounded = True
            if dyn_rb.velocity[axis] * sign < 0.0:
                dyn_rb.velocity[axis] = -dyn_rb.velocity[axis] * restitution
                if abs(dyn_rb.velocity[axis]) < 0.05:
                    dyn_rb.velocity[axis] = 0.0
        return True

    def step(self, world: World, fixed_dt: float, event_bus: Optional[EventBus] = None) -> None:
        sync_transform_hierarchy(world)

        # 1. Integrate dynamic rigid bodies
        for eid, (tr, rb) in world.query(Transform3D, RigidBodyComponent):
            if rb.body_type != "dynamic":
                continue
            rb.is_grounded = False
            rb.velocity += self.gravity * rb.gravity_scale * float(fixed_dt)
            damp = max(0.0, 1.0 - rb.linear_damping * float(fixed_dt))
            rb.velocity *= damp
            tr.position += rb.velocity * float(fixed_dt)
            tr.mark_dirty(world)

        sync_transform_hierarchy(world)

        # 2. Collect static & trigger colliders
        colliders_3d: List[Tuple[EntityId, Transform3D, Optional[ColliderComponent], Optional[VoxelChunkCollider], Optional[RigidBodyComponent]]] = []
        for eid, (tr, col) in world.query(Transform3D, ColliderComponent):
            if col.shape in ("rect2d", "circle2d", "polygon2d"):
                continue
            rb = world.get_component(eid, RigidBodyComponent)
            colliders_3d.append((eid, tr, col, None, rb))
        for eid, (tr, vcol) in world.query(Transform3D, VoxelChunkCollider):
            rb = world.get_component(eid, RigidBodyComponent)
            colliders_3d.append((eid, tr, None, vcol, rb))

        # 3. Resolve collisions & triggers
        new_triggers: Set[Tuple[EntityId, EntityId]] = set()
        for i, (eid_a, tr_a, col_a, vcol_a, rb_a) in enumerate(colliders_3d):
            is_mov_a = rb_a is not None and rb_a.body_type in ("dynamic", "kinematic")
            is_trig_a = (col_a.is_trigger if col_a else False) or (vcol_a.is_trigger if vcol_a else False)
            amin, amax = _get_world_aabb(eid_a, tr_a, col_a, vcol_a, world)

            for j, (eid_b, tr_b, col_b, vcol_b, rb_b) in enumerate(colliders_3d):
                if i == j:
                    continue
                is_trig_b = (col_b.is_trigger if col_b else False) or (vcol_b.is_trigger if vcol_b else False)
                if rb_a is not None and rb_b is not None:
                    if not ((rb_a.mask & rb_b.layer) and (rb_b.mask & rb_a.layer)):
                        continue

                bmin, bmax = _get_world_aabb(eid_b, tr_b, col_b, vcol_b, world)

                # Trigger overlap detection
                if is_trig_b and not is_trig_a:
                    if np.all(amax > bmin) and np.all(amin < bmax):
                        new_triggers.add((eid_b, eid_a))
                    continue

                if not is_mov_a or is_trig_a or is_trig_b:
                    continue

                if rb_a is not None and rb_a.body_type == "dynamic" and col_b is not None and col_b.shape == "plane":
                    plane_y = float(tr_b.get_world_position(world)[1] + col_b.offset[1])
                    if amin[1] < plane_y:
                        pen = plane_y - float(amin[1])
                        tr_a.position[1] += pen
                        tr_a.mark_dirty(world)
                        rb_a.is_grounded = True
                        if rb_a.velocity[1] < 0.0:
                            rest = max(rb_a.restitution, rb_b.restitution if rb_b else 0.0)
                            rb_a.velocity[1] = -rb_a.velocity[1] * rest
                            if abs(rb_a.velocity[1]) < 0.08:
                                rb_a.velocity[1] = 0.0
                        amin, amax = _get_world_aabb(eid_a, tr_a, col_a, vcol_a, world)
                elif vcol_b is not None:
                    self._resolve_voxel_collision(tr_a, rb_a, amin, amax, tr_b, vcol_b, world)
                    amin, amax = _get_world_aabb(eid_a, tr_a, col_a, vcol_a, world)
                elif col_b is not None:
                    rest = max(rb_a.restitution if rb_a else 0.0, rb_b.restitution if rb_b else 0.0)
                    self._resolve_aabb_pair(tr_a, rb_a, amin, amax, bmin, bmax, rest)
                    amin, amax = _get_world_aabb(eid_a, tr_a, col_a, vcol_a, world)

        self._emit_triggers(world, new_triggers, event_bus)

        # 4. 2D collision resolution (RectCollider2D / CircleCollider2D)
        cols_2d = list(world.query(Transform2D, ColliderComponent))
        for eid_a, (tr2_a, col2_a) in cols_2d:
            if col2_a.shape not in ("rect2d", "circle2d"):
                continue
            rb_a = world.get_component(eid_a, RigidBodyComponent)
            if rb_a is None or rb_a.body_type not in ("dynamic", "kinematic"):
                continue
            ax0 = float(tr2_a.position[0]) - col2_a.half_extents[0]
            ay0 = float(tr2_a.position[1]) - col2_a.half_extents[1]
            ax1 = float(tr2_a.position[0]) + col2_a.half_extents[0]
            ay1 = float(tr2_a.position[1]) + col2_a.half_extents[1]
            for eid_b, (tr2_b, col2_b) in cols_2d:
                if eid_a == eid_b or col2_b.shape not in ("rect2d", "circle2d") or col2_b.is_trigger:
                    continue
                bx0 = float(tr2_b.position[0]) - col2_b.half_extents[0]
                by0 = float(tr2_b.position[1]) - col2_b.half_extents[1]
                bx1 = float(tr2_b.position[0]) + col2_b.half_extents[0]
                by1 = float(tr2_b.position[1]) + col2_b.half_extents[1]
                ox = min(ax1, bx1) - max(ax0, bx0)
                oy = min(ay1, by1) - max(ay0, by0)
                if ox > 0.0 and oy > 0.0:
                    if ox < oy:
                        sign = 1.0 if tr2_a.position[0] >= tr2_b.position[0] else -1.0
                        tr2_a.position[0] += sign * ox
                    else:
                        sign = 1.0 if tr2_a.position[1] >= tr2_b.position[1] else -1.0
                        tr2_a.position[1] += sign * oy
                        if sign > 0:
                            rb_a.is_grounded = True

    def raycast(
        self,
        world: World,
        origin: Tuple[float, float, float] | np.ndarray,
        direction: Tuple[float, float, float] | np.ndarray,
        max_dist: float = 100.0,
        layer_mask: int = 0xFFFFFFFF,
        ignore_triggers: bool = True,
        ignore_entities: Optional[Set[EntityId]] = None,
    ) -> Optional[RaycastHit]:
        sync_transform_hierarchy(world)
        orig = np.asarray(origin, dtype=np.float32)
        d = np.asarray(direction, dtype=np.float32)
        dn = float(np.linalg.norm(d))
        if dn < 1e-8:
            return None
        d = d / dn

        best: Optional[RaycastHit] = None
        best_t = float(max_dist)

        for eid, (tr, col) in world.query(Transform3D, ColliderComponent):
            if ignore_entities and eid in ignore_entities:
                continue
            if col.shape in ("rect2d", "circle2d", "polygon2d"):
                continue
            if ignore_triggers and col.is_trigger:
                continue
            rb = world.get_component(eid, RigidBodyComponent)
            if rb is not None and not (rb.layer & layer_mask):
                continue
            pos = tr.get_world_position(world) + np.asarray(col.offset, dtype=np.float32)
            hit: Optional[Tuple[float, np.ndarray]] = None
            if col.shape == "sphere":
                hit = _ray_sphere(orig, d, pos, col.radius * float(np.max(np.abs(tr.scale))), best_t)
            elif col.shape == "plane":
                nrm = np.asarray(col.normal, dtype=np.float32)
                denom = float(np.dot(d, nrm))
                if abs(denom) > 1e-6:
                    t = float(np.dot(pos - orig, nrm)) / denom
                    if 0.0 <= t <= best_t:
                        hit = (t, nrm if denom < 0 else -nrm)
            else:
                bmin, bmax = _get_world_aabb(eid, tr, col, None, world)
                hit = _ray_aabb(orig, d, bmin, bmax, best_t)
            if hit is not None and hit[0] < best_t:
                best_t = hit[0]
                best = RaycastHit(entity_id=eid, point=(orig + d * best_t).astype(np.float32), normal=hit[1], distance=best_t)

        for eid, (tr, vcol) in world.query(Transform3D, VoxelChunkCollider):
            if ignore_entities and eid in ignore_entities:
                continue
            if ignore_triggers and vcol.is_trigger:
                continue
            bmin, bmax = _get_world_aabb(eid, tr, None, vcol, world)
            hit = _ray_aabb(orig, d, bmin, bmax, best_t)
            if hit is not None and hit[0] < best_t:
                best_t = hit[0]
                best = RaycastHit(entity_id=eid, point=(orig + d * best_t).astype(np.float32), normal=hit[1], distance=best_t)

        return best

    def overlap_sphere(
        self,
        world: World,
        center: Tuple[float, float, float] | np.ndarray,
        radius: float,
        layer_mask: int = 0xFFFFFFFF,
    ) -> List[EntityId]:
        sync_transform_hierarchy(world)
        c = np.asarray(center, dtype=np.float32)
        r2 = float(radius) * float(radius)
        hits: List[EntityId] = []
        for eid, (tr, col) in world.query(Transform3D, ColliderComponent):
            rb = world.get_component(eid, RigidBodyComponent)
            if rb is not None and not (rb.layer & layer_mask):
                continue
            bmin, bmax = _get_world_aabb(eid, tr, col, None, world)
            clamped = np.clip(c, bmin, bmax)
            if float(np.sum((c - clamped) ** 2)) <= r2:
                hits.append(eid)
        for eid, (tr, vcol) in world.query(Transform3D, VoxelChunkCollider):
            bmin, bmax = _get_world_aabb(eid, tr, None, vcol, world)
            clamped = np.clip(c, bmin, bmax)
            if float(np.sum((c - clamped) ** 2)) <= r2:
                hits.append(eid)
        return hits


def create_physics_backend(backend: str = "auto", gravity: Tuple[float, float, float] = (0.0, -9.81, 0.0)) -> IPhysicsBackend:
    mode = (backend or "auto").lower().strip()
    if mode == "lite":
        return LitePhysicsBackend(gravity=gravity)
    if mode in ("auto", "pybullet"):
        try:
            from .pybullet_backend import PyBulletBackend
            return PyBulletBackend(gravity=gravity)
        except Exception:
            if mode == "pybullet":
                raise
            return LitePhysicsBackend(gravity=gravity)
    raise ValueError(f"Unknown physics backend: {backend!r}")
