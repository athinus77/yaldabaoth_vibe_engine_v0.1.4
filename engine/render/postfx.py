"""Ping-Pong HDR Post-Processing Stack (Bloom, Volumetric Sunbeams, ACES, Style FX)."""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple
import numpy as np


_FULLSCREEN_VERT = """
#version 330 core
in vec2 in_pos;
out vec2 v_uv;
void main() {
    v_uv = in_pos * 0.5 + 0.5;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

_BRIGHT_FRAG = """
#version 330 core
in vec2 v_uv;
uniform sampler2D u_tex;
uniform float u_threshold;
out vec4 f_color;
void main() {
    vec3 c = texture(u_tex, v_uv).rgb;
    float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
    float w = smoothstep(u_threshold, u_threshold + 0.35, lum);
    f_color = vec4(c * w, 1.0);
}
"""

_BLUR_FRAG = """
#version 330 core
in vec2 v_uv;
uniform sampler2D u_tex;
uniform vec2 u_dir;
out vec4 f_color;
void main() {
    vec2 texel = u_dir / vec2(textureSize(u_tex, 0));
    vec3 sum = texture(u_tex, v_uv).rgb * 0.227027;
    float weights[4] = float[](0.1945946, 0.1216216, 0.054054, 0.016216);
    for (int i = 1; i <= 4; ++i) {
        vec2 off = texel * float(i * 2);
        sum += texture(u_tex, v_uv + off).rgb * weights[i - 1];
        sum += texture(u_tex, v_uv - off).rgb * weights[i - 1];
    }
    f_color = vec4(sum, 1.0);
}
"""

_COMPOSITE_FRAG = """
#version 330 core
in vec2 v_uv;
uniform sampler2D u_scene;
uniform sampler2D u_bloom;
uniform sampler2D u_depth;
uniform int u_has_depth;
uniform float u_near;
uniform float u_far;
uniform int u_ssao_on;
uniform float u_ssao_int;
uniform int u_fog_on;
uniform vec3 u_fog_col;
uniform float u_fog_density;
uniform float u_bloom_int;
uniform int u_bloom_on;
uniform int u_aces_on;
uniform int u_sunbeams_on;
uniform vec2 u_sun_pos;
uniform float u_sun_int;
uniform int u_scanlines_on;
uniform int u_vignette_on;
uniform int u_blueprint_on;
uniform float u_impact;

out vec4 f_color;

float linearize_depth(float d) {
    float z = d * 2.0 - 1.0;
    return (2.0 * u_near * u_far) / max(0.0001, (u_far + u_near - z * (u_far - u_near)));
}

vec3 aces_tonemap(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

void main() {
    vec3 col = texture(u_scene, v_uv).rgb;

    if (u_has_depth == 1) {
        float raw_d = texture(u_depth, v_uv).r;
        if (raw_d < 0.9985) {
            float lin_d = linearize_depth(raw_d);
            if (u_ssao_on == 1) {
                vec2 texel = 2.0 / vec2(textureSize(u_depth, 0));
                float occ = 0.0;
                vec2 dirs[8] = vec2[](
                    vec2(1, 0), vec2(-1, 0), vec2(0, 1), vec2(0, -1),
                    vec2(1, 1), vec2(-1, 1), vec2(1, -1), vec2(-1, -1)
                );
                for (int i = 0; i < 8; ++i) {
                    float sd = linearize_depth(texture(u_depth, clamp(v_uv + dirs[i] * texel, 0.0, 1.0)).r);
                    float diff = lin_d - sd;
                    occ += smoothstep(0.02, 0.45, diff) * (1.0 - smoothstep(0.45, 2.5, diff));
                }
                float ao = clamp(1.0 - (occ / 8.0) * u_ssao_int, 0.45, 1.0);
                col *= ao;
            }
            if (u_fog_on == 1) {
                float fog_f = 1.0 - exp(-clamp(lin_d * u_fog_density, 0.0, 5.0));
                col = mix(col, u_fog_col, clamp(fog_f, 0.0, 0.92));
            }
        }
    }

    if (u_bloom_on == 1) {
        col += texture(u_bloom, v_uv).rgb * u_bloom_int;
    }

    if (u_sunbeams_on == 1) {
        vec2 delta = (v_uv - u_sun_pos) / 16.0;
        vec2 uv = v_uv;
        vec3 rays = vec3(0.0);
        float decay = 1.0;
        for (int i = 0; i < 16; ++i) {
            uv -= delta;
            vec3 s = texture(u_bloom, clamp(uv, 0.0, 1.0)).rgb;
            rays += s * decay;
            decay *= 0.90;
        }
        col += rays * (u_sun_int * (1.0 + u_impact * 0.35)) * 0.06;
    }

    if (u_aces_on == 1) {
        col = aces_tonemap(max(col, vec3(0.0)));
    }

    if (u_scanlines_on == 1) {
        float sl = step(0.5, fract(gl_FragCoord.y * 0.25));
        col *= mix(0.82, 1.0, sl);
    }

    if (u_blueprint_on == 1) {
        float gx = step(0.975, fract(gl_FragCoord.x / 40.0));
        float gy = step(0.975, fract(gl_FragCoord.y / 40.0));
        col += vec3(0.22, 0.74, 0.97) * max(gx, gy) * 0.18;
    }

    if (u_vignette_on == 1) {
        float d = length(v_uv - vec2(0.5)) * 1.414;
        col *= clamp(1.0 - 0.38 * d * d, 0.45, 1.0);
    }

    f_color = vec4(clamp(col, 0.0, 1.0), 1.0);
}
"""

_BLIT_FRAG = """
#version 330 core
in vec2 v_uv;
uniform sampler2D u_tex;
out vec4 f_color;
void main() {
    f_color = texture(u_tex, v_uv);
}
"""


def resolve_postfx_for_style(
    style_profile: Dict[str, Any],
    overrides: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    fx_list = set(style_profile.get("post_fx", []))
    vox_fx = set(style_profile.get("voxel_defaults", {}).get("effects", []))
    cfg: Dict[str, Any] = {
        "bloom_enabled": True,
        "bloom_threshold": 0.78,
        "bloom_intensity": 0.55 if style_profile.get("style_id") != "ink_wash" else 0.28,
        "aces_tonemap": True,
        "ssao_enabled": True,
        "ssao_intensity": 0.45,
        "sunbeams_enabled": "sunbeam_shafts" in vox_fx,
        "sunbeams_intensity": 0.85,
        "scanlines": "scanlines" in fx_list,
        "vignette": "vignette" in fx_list,
        "blueprint_grid": "blueprint_grid" in fx_list,
        "fog_enabled": "ambient_mist" in vox_fx,
        "fog_density": 0.035,
        "fog_color": style_profile.get("bg_rgb", (0.035, 0.051, 0.086)),
        "style_post_fx": list(fx_list),
    }
    if overrides:
        cfg.update(overrides)
    return cfg


class PostFXStack:
    """Ping-Pong HDR FBO Post-Processing Stack for ModernGL."""

    def __init__(self, ctx: Any, width: int, height: int) -> None:
        self.ctx = ctx
        self.width = int(width)
        self.height = int(height)

        quad = np.array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1], dtype=np.float32)
        self._vbo = ctx.buffer(quad.tobytes())

        self._bright_prog = ctx.program(vertex_shader=_FULLSCREEN_VERT, fragment_shader=_BRIGHT_FRAG)
        self._blur_prog = ctx.program(vertex_shader=_FULLSCREEN_VERT, fragment_shader=_BLUR_FRAG)
        self._comp_prog = ctx.program(vertex_shader=_FULLSCREEN_VERT, fragment_shader=_COMPOSITE_FRAG)
        self._blit_prog = ctx.program(vertex_shader=_FULLSCREEN_VERT, fragment_shader=_BLIT_FRAG)

        self._bright_vao = ctx.simple_vertex_array(self._bright_prog, self._vbo, "in_pos")
        self._blur_vao = ctx.simple_vertex_array(self._blur_prog, self._vbo, "in_pos")
        self._comp_vao = ctx.simple_vertex_array(self._comp_prog, self._vbo, "in_pos")
        self._blit_vao = ctx.simple_vertex_array(self._blit_prog, self._vbo, "in_pos")

        self._ping_tex: Any = None
        self._ping_fbo: Any = None
        self._pong_tex: Any = None
        self._pong_fbo: Any = None
        self._alloc_ping_pong()

    def _alloc_ping_pong(self) -> None:
        bw = max(1, self.width // 2)
        bh = max(1, self.height // 2)
        self._ping_tex = self.ctx.texture((bw, bh), 4, dtype="f2")
        self._ping_tex.filter = (self.ctx.LINEAR, self.ctx.LINEAR)
        self._ping_fbo = self.ctx.framebuffer(color_attachments=[self._ping_tex])

        self._pong_tex = self.ctx.texture((bw, bh), 4, dtype="f2")
        self._pong_tex.filter = (self.ctx.LINEAR, self.ctx.LINEAR)
        self._pong_fbo = self.ctx.framebuffer(color_attachments=[self._pong_tex])

    def resize(self, width: int, height: int) -> None:
        if width == self.width and height == self.height:
            return
        self.width, self.height = int(width), int(height)
        for obj in (self._ping_fbo, self._ping_tex, self._pong_fbo, self._pong_tex):
            if obj is not None:
                obj.release()
        self._alloc_ping_pong()

    def process(
        self,
        src_hdr_tex: Any,
        dst_ldr_fbo: Any,
        config: Dict[str, Any],
        t_sec: float = 0.0,
        impact: float = 0.0,
        src_depth_tex: Any = None,
    ) -> None:
        self.ctx.disable(self.ctx.DEPTH_TEST)
        self.ctx.disable(self.ctx.BLEND)

        bloom_on = bool(config.get("bloom_enabled", True))
        sun_on = bool(config.get("sunbeams_enabled", False))

        if bloom_on or sun_on:
            bw, bh = max(1, self.width // 2), max(1, self.height // 2)
            self._ping_fbo.use()
            self.ctx.viewport = (0, 0, bw, bh)
            src_hdr_tex.use(location=0)
            self._bright_prog["u_tex"].value = 0
            self._bright_prog["u_threshold"].value = float(config.get("bloom_threshold", 0.78))
            self._bright_vao.render()

            for _ in range(2):
                # Horizontal
                self._pong_fbo.use()
                self._ping_tex.use(location=0)
                self._blur_prog["u_tex"].value = 0
                self._blur_prog["u_dir"].value = (1.0, 0.0)
                self._blur_vao.render()
                # Vertical
                self._ping_fbo.use()
                self._pong_tex.use(location=0)
                self._blur_prog["u_tex"].value = 0
                self._blur_prog["u_dir"].value = (0.0, 1.0)
                self._blur_vao.render()

        dst_ldr_fbo.use()
        self.ctx.viewport = (0, 0, self.width, self.height)
        src_hdr_tex.use(location=0)
        self._ping_tex.use(location=1)
        self._comp_prog["u_scene"].value = 0
        self._comp_prog["u_bloom"].value = 1
        if src_depth_tex is not None and "u_depth" in self._comp_prog:
            src_depth_tex.use(location=2)
            self._comp_prog["u_depth"].value = 2
            self._comp_prog["u_has_depth"].value = 1
        elif "u_has_depth" in self._comp_prog:
            self._comp_prog["u_has_depth"].value = 0
        if "u_near" in self._comp_prog:
            self._comp_prog["u_near"].value = float(config.get("near", 0.05))
            self._comp_prog["u_far"].value = float(config.get("far", 200.0))
            self._comp_prog["u_ssao_on"].value = 1 if config.get("ssao_enabled", True) else 0
            self._comp_prog["u_ssao_int"].value = float(config.get("ssao_intensity", 0.45))
            self._comp_prog["u_fog_on"].value = 1 if config.get("fog_enabled", False) else 0
            fc = config.get("fog_color", (0.035, 0.051, 0.086))
            self._comp_prog["u_fog_col"].value = (float(fc[0]), float(fc[1]), float(fc[2]))
            self._comp_prog["u_fog_density"].value = float(config.get("fog_density", 0.035))
        self._comp_prog["u_bloom_on"].value = 1 if bloom_on else 0
        self._comp_prog["u_bloom_int"].value = float(config.get("bloom_intensity", 0.5))
        self._comp_prog["u_aces_on"].value = 1 if config.get("aces_tonemap", True) else 0
        self._comp_prog["u_sunbeams_on"].value = 1 if sun_on else 0
        self._comp_prog["u_sun_pos"].value = tuple(float(x) for x in config.get("sun_screen_pos", (0.5, 0.65)))
        self._comp_prog["u_sun_int"].value = float(config.get("sunbeams_intensity", 0.85))
        self._comp_prog["u_scanlines_on"].value = 1 if config.get("scanlines", False) else 0
        self._comp_prog["u_vignette_on"].value = 1 if config.get("vignette", False) else 0
        self._comp_prog["u_blueprint_on"].value = 1 if config.get("blueprint_grid", False) else 0
        self._comp_prog["u_impact"].value = float(impact)
        self._comp_vao.render()

        self.ctx.enable(self.ctx.BLEND)
        self.ctx.enable(self.ctx.DEPTH_TEST)

    def blit_to_screen(self, ldr_tex: Any, viewport: Tuple[int, int]) -> None:
        self.ctx.disable(self.ctx.DEPTH_TEST)
        self.ctx.disable(self.ctx.BLEND)
        self.ctx.viewport = (0, 0, viewport[0], viewport[1])
        ldr_tex.use(location=0)
        self._blit_prog["u_tex"].value = 0
        self._blit_vao.render()
        self.ctx.enable(self.ctx.BLEND)
        self.ctx.enable(self.ctx.DEPTH_TEST)

    def release(self) -> None:
        for obj in (
            self._ping_fbo, self._ping_tex, self._pong_fbo, self._pong_tex,
            self._bright_vao, self._blur_vao, self._comp_vao, self._blit_vao,
            self._bright_prog, self._blur_prog, self._comp_prog, self._blit_prog,
            self._vbo,
        ):
            if obj is not None:
                obj.release()
