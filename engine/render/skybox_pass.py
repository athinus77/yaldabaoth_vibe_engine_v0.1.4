"""GPU Deep-Space Skybox & Twinkling Starfield Pass."""
from __future__ import annotations

from typing import Any, Dict
import numpy as np


_SKY_VERT = """
#version 330 core
in vec2 in_pos;
out vec2 v_uv;
void main() {
    v_uv = in_pos * 0.5 + 0.5;
    gl_Position = vec4(in_pos, 0.999, 1.0);
}
"""

_SKY_FRAG = """
#version 330 core
in vec2 v_uv;
uniform vec3 u_bg_rgb;
uniform vec3 u_accent_rgb;
uniform float u_impact;
uniform float u_time;
uniform float u_star_density;

out vec4 f_color;

float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

void main() {
    vec2 center = vec2(0.5, 0.54);
    float dist = length((v_uv - center) * vec2(1.4, 1.0));
    float aura = pow(max(0.0, 1.0 - dist), 2.2) * (0.16 + 0.18 * u_impact);
    vec3 col = mix(u_bg_rgb, u_accent_rgb, aura);

    if (u_star_density > 0.0) {
        vec2 grid = v_uv * vec2(80.0, 45.0);
        vec2 id = floor(grid);
        vec2 lv = fract(grid) - 0.5;
        float h = hash21(id);
        if (h > (1.0 - 0.015 * u_star_density)) {
            float d = length(lv);
            float twinkle = 0.55 + 0.45 * sin(u_time * 2.2 + h * 40.0);
            float star = smoothstep(0.18, 0.0, d) * twinkle;
            col += vec3(0.85, 0.92, 1.0) * star * 0.85;
        }
    }
    f_color = vec4(col, 1.0);
}
"""


class SkyboxPass:
    """Fullscreen procedural skybox aligned to StyleProfile bg_rgb + star_count."""

    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx
        self.prog = ctx.program(vertex_shader=_SKY_VERT, fragment_shader=_SKY_FRAG)
        quad = np.array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1], dtype=np.float32)
        self._vbo = ctx.buffer(quad.tobytes())
        self._vao = ctx.simple_vertex_array(self.prog, self._vbo, "in_pos")

    def draw(self, style_profile: Dict[str, Any], t_sec: float = 0.0, impact: float = 0.0) -> None:
        bg = style_profile.get("bg_rgb", (0.035, 0.051, 0.086))
        ah = style_profile.get("default_accent", "#F59E0B").lstrip("#")
        if len(ah) == 6:
            acc = (int(ah[0:2], 16) / 255.0, int(ah[2:4], 16) / 255.0, int(ah[4:6], 16) / 255.0)
        else:
            acc = (0.96, 0.62, 0.04)

        self.prog["u_bg_rgb"].value = tuple(float(x) for x in bg)
        self.prog["u_accent_rgb"].value = acc
        self.prog["u_impact"].value = float(impact)
        self.prog["u_time"].value = float(t_sec)
        self.prog["u_star_density"].value = float(style_profile.get("star_count", 40)) / 40.0
        self._vao.render()

    def release(self) -> None:
        self._vao.release()
        self._vbo.release()
        self.prog.release()
