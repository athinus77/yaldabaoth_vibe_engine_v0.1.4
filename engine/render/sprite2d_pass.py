"""Orthographic 2D Sprite, Tilemap, and Texture Overlay Render Pass."""
from __future__ import annotations

from typing import Any, Optional, Tuple
import numpy as np


_SPRITE_VERT = """
#version 330 core
in vec2 in_pos;
in vec2 in_uv;

uniform vec4 u_rect;     // x, y, w, h in pixel coords (top-left origin)
uniform vec2 u_screen;   // viewport width, height
uniform vec4 u_uv_rect;  // u0, v0, u1, v1

out vec2 v_uv;

void main() {
    vec2 px = u_rect.xy + in_pos * u_rect.zw;
    vec2 ndc = vec2(
        (px.x / u_screen.x) * 2.0 - 1.0,
        1.0 - (px.y / u_screen.y) * 2.0
    );
    v_uv = mix(u_uv_rect.xy, u_uv_rect.zw, in_uv);
    gl_Position = vec4(ndc, 0.0, 1.0);
}
"""

_SPRITE_FRAG = """
#version 330 core
in vec2 v_uv;
uniform sampler2D u_tex;
uniform float u_opacity;
out vec4 f_color;
void main() {
    vec4 c = texture(u_tex, v_uv);
    f_color = vec4(c.rgb, c.a * u_opacity);
}
"""


class Sprite2DPass:
    """Draws RGBA images / cached UI / PyCairo vector surfaces in screen pixel coordinates."""

    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx
        self.prog = ctx.program(vertex_shader=_SPRITE_VERT, fragment_shader=_SPRITE_FRAG)
        quad = np.array([
            0.0, 0.0, 0.0, 0.0,
            1.0, 0.0, 1.0, 0.0,
            1.0, 1.0, 1.0, 1.0,
            0.0, 0.0, 0.0, 0.0,
            1.0, 1.0, 1.0, 1.0,
            0.0, 1.0, 0.0, 1.0,
        ], dtype=np.float32)
        self._vbo = ctx.buffer(quad.tobytes())
        self._vao = ctx.vertex_array(self.prog, [(self._vbo, "2f 2f", "in_pos", "in_uv")])
        self._tex_cache: dict[str, Any] = {}
        self._dyn_tex: Any = None

    def draw_rgba(
        self,
        rgba: np.ndarray,
        viewport: Tuple[int, int],
        x: float = 0.0,
        y: float = 0.0,
        w: Optional[float] = None,
        h: Optional[float] = None,
        opacity: float = 1.0,
        uv_rect: Tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0),
        cache_key: Optional[str] = None,
    ) -> None:
        if rgba is None or rgba.size == 0:
            return
        sh, sw = rgba.shape[:2]
        tw = float(w) if w is not None else float(sw)
        th = float(h) if h is not None else float(sh)
        raw = np.ascontiguousarray(rgba, dtype=np.uint8).tobytes()

        if cache_key and cache_key in self._tex_cache and self._tex_cache[cache_key].size == (sw, sh):
            tex = self._tex_cache[cache_key]
            tex.write(raw)
        else:
            tex = self.ctx.texture((sw, sh), 4, raw)
            tex.filter = (self.ctx.LINEAR, self.ctx.LINEAR)
            if cache_key:
                if cache_key in self._tex_cache:
                    self._tex_cache[cache_key].release()
                self._tex_cache[cache_key] = tex
            else:
                if self._dyn_tex is not None:
                    self._dyn_tex.release()
                self._dyn_tex = tex

        tex.use(location=0)
        self.prog["u_tex"].value = 0
        self.prog["u_rect"].value = (float(x), float(y), tw, th)
        self.prog["u_screen"].value = (float(viewport[0]), float(viewport[1]))
        self.prog["u_uv_rect"].value = uv_rect
        self.prog["u_opacity"].value = float(opacity)
        self._vao.render()

    def release(self) -> None:
        for t in self._tex_cache.values():
            t.release()
        self._tex_cache.clear()
        if self._dyn_tex is not None:
            self._dyn_tex.release()
        self._vao.release()
        self._vbo.release()
        self.prog.release()
