"""2048x2048 Directional Shadow Map Pass with PCF Support."""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple
import numpy as np

from engine.core.components import MeshComponent, VoxelMeshComponent
from engine.core.ecs import World
from engine.core.transform import Transform3D, mat4_look_at, mat4_ortho
from .mesh_pass import resolve_mesh_geometry
from .voxel_pass import _CUBE_INDICES, _CUBE_VERTICES


def _mat4_bytes(m: np.ndarray) -> bytes:
    return np.ascontiguousarray(m.T, dtype=np.float32).tobytes()


_SHADOW_VOX_VERT = """
#version 330 core
in vec3 in_pos;
in vec3 in_inst_pos;
uniform mat4 u_model;
uniform mat4 u_light_vp;
uniform float u_voxel_size;
void main() {
    vec3 local = in_pos * (u_voxel_size * 1.035) + in_inst_pos;
    gl_Position = u_light_vp * u_model * vec4(local, 1.0);
}
"""

_SHADOW_MESH_VERT = """
#version 330 core
in vec3 in_pos;
uniform mat4 u_model;
uniform mat4 u_light_vp;
void main() {
    gl_Position = u_light_vp * u_model * vec4(in_pos, 1.0);
}
"""

_SHADOW_FRAG = """
#version 330 core
void main() {}
"""


class ShadowPass:
    """Renders scene shadow casters from the main directional light into a 2048x2048 depth map."""

    def __init__(self, ctx: Any, size: int = 2048) -> None:
        self.ctx = ctx
        self.size = int(size)
        self.depth_tex = ctx.depth_texture((self.size, self.size))
        self.depth_tex.compare_func = ""
        self.depth_tex.filter = (ctx.NEAREST, ctx.NEAREST)
        self.fbo = ctx.framebuffer(depth_attachment=self.depth_tex)

        self._vox_prog = ctx.program(vertex_shader=_SHADOW_VOX_VERT, fragment_shader=_SHADOW_FRAG)
        self._mesh_prog = ctx.program(vertex_shader=_SHADOW_MESH_VERT, fragment_shader=_SHADOW_FRAG)

        # Extract position-only stride from _CUBE_VERTICES (6 floats/vert -> stride 24 bytes)
        pos_only = np.ascontiguousarray(_CUBE_VERTICES.reshape(-1, 6)[:, :3], dtype=np.float32)
        self._cube_vbo = ctx.buffer(pos_only.tobytes())
        self._cube_ibo = ctx.buffer(_CUBE_INDICES.tobytes())
        self._vox_cache: Dict[int, Tuple[Any, Any, int]] = {}
        self._mesh_cache: Dict[int, Tuple[Any, Any, Any]] = {}

    def render(
        self,
        world: World,
        light_dir: Tuple[float, float, float] = (-0.4, -0.8, -0.4),
        ortho_extent: float = 10.0,
    ) -> Tuple[Any, np.ndarray]:
        ld = np.asarray(light_dir, dtype=np.float32)
        n = float(np.linalg.norm(ld))
        if n > 1e-6:
            ld = ld / n
        eye = -ld * 14.0
        light_view = mat4_look_at(eye, np.array([0.0, 0.0, 0.0], dtype=np.float32), np.array([0.0, 1.0, 0.0], dtype=np.float32))
        light_proj = mat4_ortho(-ortho_extent, ortho_extent, -ortho_extent, ortho_extent, 0.5, 40.0)
        light_vp = (light_proj @ light_view).astype(np.float32)

        self.fbo.use()
        self.ctx.viewport = (0, 0, self.size, self.size)
        self.ctx.enable(self.ctx.DEPTH_TEST)
        self.ctx.clear(depth=1.0)

        lvp_b = _mat4_bytes(light_vp)

        # Cast shadows from meshes
        self._mesh_prog["u_light_vp"].write(lvp_b)
        for eid, (tr, mesh) in world.query(Transform3D, MeshComponent):
            if not mesh.cast_shadow:
                continue
            verts, _, _, idx = resolve_mesh_geometry(mesh)
            if len(verts) == 0:
                continue
            if eid not in self._mesh_cache:
                vbo = self.ctx.buffer(np.ascontiguousarray(verts, dtype=np.float32).tobytes())
                ibo = self.ctx.buffer(np.ascontiguousarray(idx, dtype=np.int32).tobytes())
                vao = self.ctx.vertex_array(self._mesh_prog, [(vbo, "3f", "in_pos")], index_buffer=ibo)
                self._mesh_cache[eid] = (vao, vbo, ibo)
            vao = self._mesh_cache[eid][0]
            self._mesh_prog["u_model"].write(_mat4_bytes(tr.get_world_matrix(world)))
            vao.render()

        # Cast shadows from voxels
        self._vox_prog["u_light_vp"].write(lvp_b)
        for eid, (tr, vox) in world.query(Transform3D, VoxelMeshComponent):
            if not vox.cast_shadow or vox.xyz is None or len(vox.xyz) == 0:
                continue
            cnt = len(vox.xyz)
            if eid not in self._vox_cache or self._vox_cache[eid][2] != cnt:
                if eid in self._vox_cache:
                    self._vox_cache[eid][0].release()
                    self._vox_cache[eid][1].release()
                vbo = self.ctx.buffer(np.ascontiguousarray(vox.xyz, dtype=np.float32).tobytes())
                vao = self.ctx.vertex_array(
                    self._vox_prog,
                    [
                        (self._cube_vbo, "3f", "in_pos"),
                        (vbo, "3f /i", "in_inst_pos"),
                    ],
                    index_buffer=self._cube_ibo,
                )
                self._vox_cache[eid] = (vao, vbo, cnt)
            vao = self._vox_cache[eid][0]
            self._vox_prog["u_model"].write(_mat4_bytes(tr.get_world_matrix(world)))
            self._vox_prog["u_voxel_size"].value = float(vox.voxel_size)
            vao.render(instances=cnt)

        return self.depth_tex, light_vp

    def release(self) -> None:
        for vao, vbo, _ in self._vox_cache.values():
            vao.release()
            vbo.release()
        self._vox_cache.clear()
        for vao, vbo, ibo in self._mesh_cache.values():
            vao.release()
            vbo.release()
            ibo.release()
        self._mesh_cache.clear()
        self._cube_vbo.release()
        self._cube_ibo.release()
        self._vox_prog.release()
        self._mesh_prog.release()
        self.fbo.release()
        self.depth_tex.release()
