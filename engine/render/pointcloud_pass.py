"""GPU Feathered Luminous Point-Cloud Renderer (v6.3 4.0 / 2.0 / 0.4 baseline)."""
from __future__ import annotations

from typing import Any, Optional
import numpy as np


def _mat4_bytes(m: np.ndarray) -> bytes:
    return np.ascontiguousarray(m.T, dtype=np.float32).tobytes()


_QUAD_VERTS = np.array([
    -1.0, -1.0,
     1.0, -1.0,
     1.0,  1.0,
    -1.0,  1.0,
], dtype=np.float32)

_QUAD_INDICES = np.array([0, 1, 2, 0, 2, 3], dtype=np.int32)

_PC_VERT = """
#version 330 core
in vec2 in_quad;
in vec3 in_pt_pos;
in vec3 in_pt_col;
in float in_pt_size;

uniform mat4 u_model;
uniform mat4 u_view;
uniform mat4 u_proj;
uniform vec2 u_viewport;
uniform float u_point_size;

out vec2 v_uv;
out vec3 v_col;

void main() {
    vec4 clip = u_proj * u_view * u_model * vec4(in_pt_pos, 1.0);
    float px = max(2.0, u_point_size * in_pt_size * (2.6 / max(clip.w, 0.35)));
    vec2 ndc_offset = in_quad * (px / u_viewport) * 2.0 * clip.w;
    clip.xy += ndc_offset;
    v_uv = in_quad;
    v_col = in_pt_col;
    gl_Position = clip;
}
"""

_PC_FRAG = """
#version 330 core
in vec2 v_uv;
in vec3 v_col;

uniform float u_feather;
uniform float u_glow;

out vec4 f_color;

void main() {
    float d = length(v_uv);
    if (d > 1.0) discard;
    float radial = pow(max(0.0, 1.0 - d), max(0.5, u_feather));
    float gauss = exp(-(d * d) * 3.2);
    float alpha = (0.45 * radial + 0.55 * gauss * (1.0 - d * 0.55)) * (0.75 + u_glow * 1.15);
    vec3 col = v_col * (1.0 + u_glow * 0.85 * gauss);
    f_color = vec4(col * alpha, alpha);
}
"""


class PointCloudRenderPass:
    """Renders feathered luminous 3D point clouds via instanced camera-aligned quads."""

    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx
        self.prog = ctx.program(vertex_shader=_PC_VERT, fragment_shader=_PC_FRAG)
        self._quad_vbo = ctx.buffer(_QUAD_VERTS.tobytes())
        self._quad_ibo = ctx.buffer(_QUAD_INDICES.tobytes())
        self._dyn_vbo: Any = None
        self._dyn_vao: Any = None
        self._dyn_cap: int = 0

    def draw(
        self,
        xyz: np.ndarray,
        rgb: np.ndarray,
        size: Optional[np.ndarray],
        model_mat: np.ndarray,
        view: np.ndarray,
        proj: np.ndarray,
        viewport: tuple[int, int],
        point_size: float = 4.0,
        feather: float = 2.0,
        glow: float = 0.4,
    ) -> int:
        n = len(xyz)
        if n == 0:
            return 0
        sz = size if (size is not None and len(size) == n) else np.ones((n,), dtype=np.float32)
        inst = np.column_stack([xyz.astype(np.float32), rgb.astype(np.float32), sz.astype(np.float32)])
        raw = np.ascontiguousarray(inst, dtype=np.float32).tobytes()

        if self._dyn_vbo is not None and len(raw) <= self._dyn_cap:
            self._dyn_vbo.orphan(self._dyn_cap)
            self._dyn_vbo.write(raw)
        else:
            if self._dyn_vao is not None:
                self._dyn_vao.release()
            if self._dyn_vbo is not None:
                self._dyn_vbo.release()
            self._dyn_cap = max(len(raw), 4096)
            self._dyn_vbo = self.ctx.buffer(reserve=self._dyn_cap)
            self._dyn_vbo.write(raw)
            self._dyn_vao = self.ctx.vertex_array(
                self.prog,
                [
                    (self._quad_vbo, "2f", "in_quad"),
                    (self._dyn_vbo, "3f 3f 1f /i", "in_pt_pos", "in_pt_col", "in_pt_size"),
                ],
                index_buffer=self._quad_ibo,
            )

        self.prog["u_model"].write(_mat4_bytes(model_mat))
        self.prog["u_view"].write(_mat4_bytes(view))
        self.prog["u_proj"].write(_mat4_bytes(proj))
        self.prog["u_viewport"].value = (float(viewport[0]), float(viewport[1]))
        self.prog["u_point_size"].value = float(point_size)
        self.prog["u_feather"].value = float(feather)
        self.prog["u_glow"].value = float(glow)
        self._dyn_vao.render(instances=n)
        return n

    def release(self) -> None:
        if self._dyn_vao is not None:
            self._dyn_vao.release()
        if self._dyn_vbo is not None:
            self._dyn_vbo.release()
        self._quad_vbo.release()
        self._quad_ibo.release()
        self.prog.release()
