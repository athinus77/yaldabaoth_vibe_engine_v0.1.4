"""3D & 2D Transform hierarchy with dirty-flag world matrix propagation."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple
import numpy as np

from .ecs import Component, EntityId, World, register_component


def quat_identity() -> np.ndarray:
    return np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float32)


def quat_normalize(q: Sequence[float] | np.ndarray) -> np.ndarray:
    arr = np.asarray(q, dtype=np.float32)
    n = float(np.linalg.norm(arr))
    if n < 1e-8:
        return quat_identity()
    return (arr / n).astype(np.float32)


def quat_mul(q1: np.ndarray, q2: np.ndarray) -> np.ndarray:
    x1, y1, z1, w1 = float(q1[0]), float(q1[1]), float(q1[2]), float(q1[3])
    x2, y2, z2, w2 = float(q2[0]), float(q2[1]), float(q2[2]), float(q2[3])
    return np.array([
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
    ], dtype=np.float32)


def quat_from_euler(rx: float, ry: float, rz: float, degrees: bool = True) -> np.ndarray:
    """Intrinsic XYZ / extrinsic ZYX quaternion (x, y, z, w)."""
    if degrees:
        rx = math.radians(rx)
        ry = math.radians(ry)
        rz = math.radians(rz)
    cx, sx = math.cos(rx * 0.5), math.sin(rx * 0.5)
    cy, sy = math.cos(ry * 0.5), math.sin(ry * 0.5)
    cz, sz = math.cos(rz * 0.5), math.sin(rz * 0.5)
    # q = qz * qy * qx (standard Tait-Bryan ZYX -> applied X then Y then Z)
    # Wait: for Y-up games, Euler(rx, ry, rz) commonly means Yaw(Y) * Pitch(X) * Roll(Z)
    # or XYZ. For single-axis rotations like (0, 90, 0) both are identical!
    qx = np.array([sx, 0.0, 0.0, cx], dtype=np.float32)
    qy = np.array([0.0, sy, 0.0, cy], dtype=np.float32)
    qz = np.array([0.0, 0.0, sz, cz], dtype=np.float32)
    return quat_normalize(quat_mul(qy, quat_mul(qx, qz)))


def quat_to_euler(q: np.ndarray, degrees: bool = True) -> np.ndarray:
    x, y, z, w = quat_normalize(q)
    # Match Y * X * Z order approximately via rotation matrix
    m = quat_to_mat4(np.array([x, y, z, w], dtype=np.float32))
    sin_p = max(-1.0, min(1.0, -float(m[1, 2])))
    pitch = math.asin(sin_p)
    if abs(math.cos(pitch)) > 1e-5:
        yaw = math.atan2(float(m[0, 2]), float(m[2, 2]))
        roll = math.atan2(float(m[1, 0]), float(m[1, 1]))
    else:
        yaw = math.atan2(-float(m[2, 0]), float(m[0, 0]))
        roll = 0.0
    if degrees:
        return np.array([math.degrees(pitch), math.degrees(yaw), math.degrees(roll)], dtype=np.float32)
    return np.array([pitch, yaw, roll], dtype=np.float32)


def quat_slerp(q1: np.ndarray, q2: np.ndarray, t: float) -> np.ndarray:
    q1 = quat_normalize(q1)
    q2 = quat_normalize(q2)
    dot = float(np.dot(q1, q2))
    if dot < 0.0:
        q2 = -q2
        dot = -dot
    if dot > 0.9995:
        return quat_normalize(q1 + (q2 - q1) * t)
    theta_0 = math.acos(max(-1.0, min(1.0, dot)))
    theta = theta_0 * t
    sin_t0 = math.sin(theta_0)
    s0 = math.cos(theta) - dot * math.sin(theta) / sin_t0
    s1 = math.sin(theta) / sin_t0
    return quat_normalize(s0 * q1 + s1 * q2)


def quat_rotate_vec3(q: np.ndarray, v: np.ndarray) -> np.ndarray:
    qx, qy, qz, qw = float(q[0]), float(q[1]), float(q[2]), float(q[3])
    uv = np.cross(np.array([qx, qy, qz], dtype=np.float32), v)
    uuv = np.cross(np.array([qx, qy, qz], dtype=np.float32), uv)
    return (v + 2.0 * (qw * uv + uuv)).astype(np.float32)


def quat_to_mat4(q: Sequence[float] | np.ndarray) -> np.ndarray:
    x, y, z, w = quat_normalize(q)
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    return np.array([
        [1.0 - 2.0 * (yy + zz), 2.0 * (xy - wz),       2.0 * (xz + wy),       0.0],
        [2.0 * (xy + wz),       1.0 - 2.0 * (xx + zz), 2.0 * (yz - wx),       0.0],
        [2.0 * (xz - wy),       2.0 * (yz + wx),       1.0 - 2.0 * (xx + yy), 0.0],
        [0.0,                   0.0,                   0.0,                   1.0],
    ], dtype=np.float32)


def mat4_trs(pos: np.ndarray, rot_q: np.ndarray, scale: np.ndarray) -> np.ndarray:
    m = quat_to_mat4(rot_q)
    m[0, :3] *= float(scale[0])
    m[1, :3] *= float(scale[1])
    m[2, :3] *= float(scale[2])
    m[:3, 3] = pos[:3]
    return m


def mat4_perspective(fov_y_deg: float, aspect: float, near: float, far: float) -> np.ndarray:
    f = 1.0 / math.tan(math.radians(fov_y_deg) * 0.5)
    nf = 1.0 / (near - far)
    return np.array([
        [f / max(1e-6, aspect), 0.0, 0.0, 0.0],
        [0.0, f, 0.0, 0.0],
        [0.0, 0.0, (far + near) * nf, 2.0 * far * near * nf],
        [0.0, 0.0, -1.0, 0.0],
    ], dtype=np.float32)


def mat4_ortho(left: float, right: float, bottom: float, top: float, near: float, far: float) -> np.ndarray:
    rl = 1.0 / (right - left)
    tb = 1.0 / (top - bottom)
    fn = 1.0 / (far - near)
    return np.array([
        [2.0 * rl, 0.0, 0.0, -(right + left) * rl],
        [0.0, 2.0 * tb, 0.0, -(top + bottom) * tb],
        [0.0, 0.0, -2.0 * fn, -(far + near) * fn],
        [0.0, 0.0, 0.0, 1.0],
    ], dtype=np.float32)


def mat4_look_at(eye: Sequence[float] | np.ndarray, target: Sequence[float] | np.ndarray, up: Sequence[float] | np.ndarray = (0.0, 1.0, 0.0)) -> np.ndarray:
    eye_v = np.asarray(eye, dtype=np.float32)
    tgt_v = np.asarray(target, dtype=np.float32)
    up_v = np.asarray(up, dtype=np.float32)
    f = tgt_v - eye_v
    fn = float(np.linalg.norm(f))
    if fn < 1e-7:
        f = np.array([0.0, 0.0, -1.0], dtype=np.float32)
    else:
        f = f / fn
    s = np.cross(f, up_v)
    sn = float(np.linalg.norm(s))
    if sn < 1e-7:
        s = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    else:
        s = s / sn
    u = np.cross(s, f)
    m = np.eye(4, dtype=np.float32)
    m[0, :3] = s
    m[1, :3] = u
    m[2, :3] = -f
    m[0, 3] = -float(np.dot(s, eye_v))
    m[1, 3] = -float(np.dot(u, eye_v))
    m[2, 3] = float(np.dot(f, eye_v))
    return m


@register_component
@dataclass
class Transform3D(Component):
    """3D hierarchical transform with dirty-flag cached local & world matrices."""
    position: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0, 0.0], dtype=np.float32))
    rotation: np.ndarray = field(default_factory=quat_identity)
    scale: np.ndarray = field(default_factory=lambda: np.array([1.0, 1.0, 1.0], dtype=np.float32))
    parent: Optional[EntityId] = None

    def __post_init__(self) -> None:
        self.position = np.asarray(self.position, dtype=np.float32).reshape(3)
        self.rotation = quat_normalize(self.rotation)
        if isinstance(self.scale, (int, float)):
            s = float(self.scale)
            self.scale = np.array([s, s, s], dtype=np.float32)
        else:
            self.scale = np.asarray(self.scale, dtype=np.float32).reshape(3)
        self._children: List[EntityId] = []
        self._dirty: bool = True
        self._local_matrix: np.ndarray = np.eye(4, dtype=np.float32)
        self._world_matrix: np.ndarray = np.eye(4, dtype=np.float32)
        self._world_version: int = 0

    def mark_dirty(self, world: Optional[World] = None) -> None:
        self._dirty = True
        if world is not None:
            for cid in self._children:
                ctr = world.get_component(cid, Transform3D)
                if ctr is not None and not ctr._dirty:
                    ctr.mark_dirty(world)

    def set_position(self, x: float, y: float, z: float, world: Optional[World] = None) -> None:
        self.position[0] = x
        self.position[1] = y
        self.position[2] = z
        self.mark_dirty(world)

    def translate(self, dx: float, dy: float, dz: float, world: Optional[World] = None) -> None:
        self.position[0] += dx
        self.position[1] += dy
        self.position[2] += dz
        self.mark_dirty(world)

    def set_rotation_euler(self, rx: float, ry: float, rz: float, degrees: bool = True, world: Optional[World] = None) -> None:
        self.rotation = quat_from_euler(rx, ry, rz, degrees=degrees)
        self.mark_dirty(world)

    def set_rotation_quat(self, q: Sequence[float] | np.ndarray, world: Optional[World] = None) -> None:
        self.rotation = quat_normalize(q)
        self.mark_dirty(world)

    def set_scale(self, sx: float, sy: Optional[float] = None, sz: Optional[float] = None, world: Optional[World] = None) -> None:
        if sy is None or sz is None:
            self.scale[:] = float(sx)
        else:
            self.scale[0], self.scale[1], self.scale[2] = float(sx), float(sy), float(sz)
        self.mark_dirty(world)

    def set_parent(self, world: World, self_id: EntityId, parent_id: Optional[EntityId]) -> None:
        if self.parent == parent_id:
            return
        if self.parent is not None:
            old_p = world.get_component(self.parent, Transform3D)
            if old_p is not None and self_id in old_p._children:
                old_p._children.remove(self_id)
        self.parent = parent_id
        if parent_id is not None:
            new_p = world.get_component(parent_id, Transform3D)
            if new_p is not None and self_id not in new_p._children:
                new_p._children.append(self_id)
        self.mark_dirty(world)

    @property
    def local_matrix(self) -> np.ndarray:
        if self._dirty:
            self._local_matrix = mat4_trs(self.position, self.rotation, self.scale)
        return self._local_matrix

    @property
    def world_matrix(self) -> np.ndarray:
        """Cached world matrix (call update_world_matrices or get_world_matrix(world) when parented)."""
        if self._dirty and self.parent is None:
            self._world_matrix = self.local_matrix.copy()
            self._dirty = False
            self._world_version += 1
        return self._world_matrix

    def get_world_matrix(self, world: Optional[World] = None) -> np.ndarray:
        if not self._dirty:
            return self._world_matrix
        self._local_matrix = mat4_trs(self.position, self.rotation, self.scale)
        if self.parent is not None and world is not None:
            ptr = world.get_component(self.parent, Transform3D)
            if ptr is not None:
                pmat = ptr.get_world_matrix(world)
                self._world_matrix = (pmat @ self._local_matrix).astype(np.float32)
            else:
                self._world_matrix = self._local_matrix.copy()
        else:
            self._world_matrix = self._local_matrix.copy()
        self._dirty = False
        self._world_version += 1
        return self._world_matrix

    def get_world_position(self, world: Optional[World] = None) -> np.ndarray:
        m = self.get_world_matrix(world)
        return m[:3, 3].copy()

    def get_world_rotation(self, world: Optional[World] = None) -> np.ndarray:
        if self.parent is not None and world is not None:
            ptr = world.get_component(self.parent, Transform3D)
            if ptr is not None:
                return quat_mul(ptr.get_world_rotation(world), self.rotation)
        return self.rotation.copy()

    def forward(self) -> np.ndarray:
        return quat_rotate_vec3(self.rotation, np.array([0.0, 0.0, -1.0], dtype=np.float32))

    def right(self) -> np.ndarray:
        return quat_rotate_vec3(self.rotation, np.array([1.0, 0.0, 0.0], dtype=np.float32))

    def up(self) -> np.ndarray:
        return quat_rotate_vec3(self.rotation, np.array([0.0, 1.0, 0.0], dtype=np.float32))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "position": [float(v) for v in self.position],
            "rotation": [float(v) for v in self.rotation],
            "scale": [float(v) for v in self.scale],
            "parent": self.parent,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Transform3D":
        return cls(
            position=np.array(data.get("position", [0.0, 0.0, 0.0]), dtype=np.float32),
            rotation=np.array(data.get("rotation", [0.0, 0.0, 0.0, 1.0]), dtype=np.float32),
            scale=np.array(data.get("scale", [1.0, 1.0, 1.0]), dtype=np.float32),
            parent=data.get("parent"),
        )


def sync_transform_hierarchy(world: World) -> None:
    """Propagate dirty flags and compute world matrices for all Transform3D entities."""
    # Rebuild children links lazily if needed, then compute world_matrix
    for eid, (tr,) in world.query(Transform3D, include_disabled=True):
        if tr.parent is not None:
            ptr = world.get_component(tr.parent, Transform3D)
            if ptr is not None and eid not in ptr._children:
                ptr._children.append(eid)
                tr.mark_dirty(world)
    for _, (tr,) in world.query(Transform3D, include_disabled=True):
        if tr._dirty:
            tr.get_world_matrix(world)


@register_component
@dataclass
class Transform2D(Component):
    """2D hierarchical transform with z_index and 3x3 affine matrix."""
    position: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0], dtype=np.float32))
    rotation: float = 0.0  # radians
    scale: np.ndarray = field(default_factory=lambda: np.array([1.0, 1.0], dtype=np.float32))
    z_index: int = 0
    parent: Optional[EntityId] = None

    def __post_init__(self) -> None:
        self.position = np.asarray(self.position, dtype=np.float32).reshape(2)
        if isinstance(self.scale, (int, float)):
            s = float(self.scale)
            self.scale = np.array([s, s], dtype=np.float32)
        else:
            self.scale = np.asarray(self.scale, dtype=np.float32).reshape(2)
        self._dirty: bool = True
        self._local_matrix: np.ndarray = np.eye(3, dtype=np.float32)
        self._world_matrix: np.ndarray = np.eye(3, dtype=np.float32)

    def mark_dirty(self) -> None:
        self._dirty = True

    def get_local_matrix(self) -> np.ndarray:
        c, s = math.cos(self.rotation), math.sin(self.rotation)
        sx, sy = float(self.scale[0]), float(self.scale[1])
        self._local_matrix = np.array([
            [c * sx, -s * sy, float(self.position[0])],
            [s * sx,  c * sy, float(self.position[1])],
            [0.0,     0.0,    1.0],
        ], dtype=np.float32)
        return self._local_matrix

    def get_world_matrix(self, world: Optional[World] = None) -> np.ndarray:
        lm = self.get_local_matrix()
        if self.parent is not None and world is not None:
            ptr = world.get_component(self.parent, Transform2D)
            if ptr is not None:
                self._world_matrix = (ptr.get_world_matrix(world) @ lm).astype(np.float32)
                self._dirty = False
                return self._world_matrix
        self._world_matrix = lm.copy()
        self._dirty = False
        return self._world_matrix

    def to_dict(self) -> Dict[str, Any]:
        return {
            "position": [float(v) for v in self.position],
            "rotation": float(self.rotation),
            "scale": [float(v) for v in self.scale],
            "z_index": int(self.z_index),
            "parent": self.parent,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Transform2D":
        return cls(
            position=np.array(data.get("position", [0.0, 0.0]), dtype=np.float32),
            rotation=float(data.get("rotation", 0.0)),
            scale=np.array(data.get("scale", [1.0, 1.0]), dtype=np.float32),
            z_index=int(data.get("z_index", 0)),
            parent=data.get("parent"),
        )
