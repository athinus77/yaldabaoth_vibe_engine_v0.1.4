"""
Zero-GPU PyCairo + NumPy + Pillow Software Render Backend.

Enables 100% cloud-sandbox / Gemini-Web compatibility (when moderngl/glfw/OpenGL
are unavailable) while sharing the exact same ECS World, physics, lighting state,
v6.3 assets, wargame maps, and Style SDK presets as ModernGLBackend.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Optional, Tuple
import cairo
import numpy as np
from PIL import Image, ImageFilter

from .backend import IRenderBackend


def _transform_points(pts: np.ndarray, mat4: np.ndarray) -> np.ndarray:
    """Apply 4x4 column-vector transform matrix to (N, 3) float32 points."""
    rot_scale = mat4[:3, :3].T
    trans = mat4[:3, 3]
    return pts @ rot_scale + trans


class PyCairoSoftwareBackend(IRenderBackend):
    """Pure CPU software fallback implementing IRenderBackend using NumPy, PyCairo, and Pillow."""

    backend_name = "software"

    def __init__(self, width: int = 1280, height: int = 720) -> None:
        super().__init__(width, height)
        self._color: np.ndarray = np.zeros((self.height, self.width, 3), dtype=np.float32)
        self._depth: np.ndarray = np.full((self.height, self.width), np.inf, dtype=np.float32)
        self._bg_rgb: Tuple[float, float, float] = (0.035, 0.051, 0.086)
        self._style_id: str = "epic_sacred_cosmos"
        self._star_cache: Optional[Tuple[np.ndarray, np.ndarray]] = None

    def _ensure_buffers(self, w: int, h: int) -> None:
        if w != self.width or h != self.height or self._color.shape[0] != h or self._color.shape[1] != w:
            self.width, self.height = int(w), int(h)
            self._color = np.zeros((self.height, self.width, 3), dtype=np.float32)
            self._depth = np.full((self.height, self.width), np.inf, dtype=np.float32)

    def begin_frame(
        self,
        width: Optional[int] = None,
        height: Optional[int] = None,
        bg_rgb: Tuple[float, float, float] = (0.035, 0.051, 0.086),
        style_id: str = "epic_sacred_cosmos",
    ) -> None:
        w = width or self.width
        h = height or self.height
        self._ensure_buffers(w, h)
        self._bg_rgb = bg_rgb
        self._style_id = style_id
        self._color[:, :, 0] = bg_rgb[0]
        self._color[:, :, 1] = bg_rgb[1]
        self._color[:, :, 2] = bg_rgb[2]
        self._depth.fill(np.inf)
        self.draw_calls = 0
        self.rendered_voxels = 0
        self.rendered_points = 0

    def draw_skybox(
        self,
        view: np.ndarray,
        proj: np.ndarray,
        style_profile: Dict[str, Any],
        t_sec: float = 0.0,
        impact: float = 0.0,
    ) -> None:
        self.draw_calls += 1
        bg = style_profile.get("bg_rgb", self._bg_rgb)
        accent_hex = style_profile.get("default_accent", "#F59E0B").lstrip("#")
        if len(accent_hex) == 6:
            ar = int(accent_hex[0:2], 16) / 255.0
            ag = int(accent_hex[2:4], 16) / 255.0
            ab = int(accent_hex[4:6], 16) / 255.0
        else:
            ar, ag, ab = 0.96, 0.62, 0.04

        # Subtle radial background glow via numpy meshgrid (fast)
        yy, xx = np.mgrid[0:self.height, 0:self.width]
        dx = (xx - self.width * 0.5) / max(1.0, self.width * 0.55)
        dy = (yy - self.height * 0.46) / max(1.0, self.height * 0.55)
        dist = np.sqrt(dx * dx + dy * dy).astype(np.float32)
        glow_w = np.clip(1.0 - dist, 0.0, 1.0) ** 2 * (0.14 + 0.16 * impact)

        self._color[:, :, 0] = bg[0] + (ar - bg[0]) * glow_w
        self._color[:, :, 1] = bg[1] + (ag - bg[1]) * glow_w
        self._color[:, :, 2] = bg[2] + (ab - bg[2]) * glow_w

        # Ambient stars
        star_count = int(style_profile.get("star_count", 40))
        if star_count > 0:
            if self._star_cache is None or len(self._star_cache[0]) != star_count:
                rng = np.random.default_rng(2026)
                sx = rng.integers(8, max(9, self.width - 8), size=star_count)
                sy = rng.integers(8, max(9, self.height - 8), size=star_count)
                phase = rng.uniform(0.0, math.tau, size=star_count)
                self._star_cache = (np.stack([sx, sy], axis=-1), phase)
            coords, phases = self._star_cache
            twinkle = 0.45 + 0.45 * np.sin(t_sec * 1.8 + phases)
            for i in range(star_count):
                x0 = int(coords[i, 0]) % self.width
                y0 = int(coords[i, 1]) % self.height
                b = float(twinkle[i])
                self._color[y0, x0] = np.clip(
                    self._color[y0, x0] + np.array([b, b, b * 1.05], dtype=np.float32), 0.0, 1.0
                )

    def _project(
        self,
        pts_world: np.ndarray,
        view: np.ndarray,
        proj: np.ndarray,
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Project world (N, 3) -> screen (sx, sy, depth_ndc, valid_mask)."""
        n = len(pts_world)
        ones = np.ones((n, 1), dtype=np.float32)
        hom = np.hstack([pts_world, ones])
        vp = proj @ view
        clip = hom @ vp.T
        w = clip[:, 3]
        valid = w > 0.05
        inv_w = np.where(valid, 1.0 / np.maximum(w, 1e-5), 0.0)
        ndc_x = clip[:, 0] * inv_w
        ndc_y = clip[:, 1] * inv_w
        ndc_z = clip[:, 2] * inv_w
        valid = valid & (ndc_z >= -1.0) & (ndc_z <= 1.0) & (ndc_x >= -1.15) & (ndc_x <= 1.15) & (ndc_y >= -1.15) & (ndc_y <= 1.15)
        sx = (ndc_x * 0.5 + 0.5) * self.width
        sy = (0.5 - ndc_y * 0.5) * self.height
        return sx, sy, w, valid

    def _compute_simple_lighting(
        self,
        pts_world: np.ndarray,
        base_rgb: np.ndarray,
        lights: Optional[Dict[str, Any]],
    ) -> np.ndarray:
        if not lights:
            return base_rgb
        lit = base_rgb * 0.45
        dir_lights = lights.get("directional", [])
        if dir_lights:
            dl = dir_lights[0]
            col = np.asarray(dl.get("color", (1.0, 0.95, 0.88)), dtype=np.float32) * float(dl.get("intensity", 1.2))
            lit = lit + base_rgb * col * 0.55
        for pl in lights.get("point", []):
            ppos = np.asarray(pl.get("position", (0.0, 1.0, 0.0)), dtype=np.float32)
            pcol = np.asarray(pl.get("color", (1.0, 0.65, 0.2)), dtype=np.float32)
            intensity = float(pl.get("intensity", 2.0))
            rad = max(0.5, float(pl.get("radius", 6.0)))
            d2 = np.sum((pts_world - ppos[None, :]) ** 2, axis=1)
            att = np.clip(1.0 - np.sqrt(d2) / rad, 0.0, 1.0) ** 2 * intensity
            lit = lit + base_rgb * (att[:, None] * pcol[None, :])
        return np.clip(lit, 0.0, 1.5)

    def draw_voxels(
        self,
        xyz: np.ndarray,
        rgb: np.ndarray,
        voxel_size: float,
        model_mat: np.ndarray,
        view: np.ndarray,
        proj: np.ndarray,
        ao: Optional[np.ndarray] = None,
        lights: Optional[Dict[str, Any]] = None,
        material_style: str = "STYLE_PBR_SACRED",
        emissive: float = 0.0,
        cache_key: Optional[str] = None,
        t_sec: float = 0.0,
        impact: float = 0.0,
    ) -> None:
        if len(xyz) == 0:
            return
        self.draw_calls += 1
        self.rendered_voxels += len(xyz)

        pts_w = _transform_points(xyz, model_mat)
        sx, sy, depth_w, valid = self._project(pts_w, view, proj)
        if not np.any(valid):
            return

        pts_w = pts_w[valid]
        sx = sx[valid]
        sy = sy[valid]
        depth_w = depth_w[valid]
        col = rgb[valid].copy()
        if ao is not None and len(ao) == len(xyz):
            col *= ao[valid][:, None]
        col = self._compute_simple_lighting(pts_w, col, lights)
        if emissive > 0.0:
            col = np.clip(col + rgb[valid] * emissive, 0.0, 1.5)

        if material_style == "STYLE_TOON_CEL":
            col = np.floor(col * 3.5 + 0.5) / 3.5
        elif material_style == "STYLE_BLUEPRINT":
            col = col * 0.25 + np.array([0.18, 0.65, 0.95], dtype=np.float32) * 0.65

        # Depth-sort back-to-front and splat square voxel blocks scaled by perspective
        order = np.argsort(-depth_w)
        focal = max(self.width, self.height) * 0.85
        scale_xyz = float(np.linalg.norm(model_mat[:3, 0]))
        half_px_arr = np.clip(np.round(0.55 * voxel_size * scale_xyz * focal / np.maximum(depth_w, 0.1)), 1, 14).astype(np.int32)

        ix_arr = np.round(sx).astype(np.int32)
        iy_arr = np.round(sy).astype(np.int32)
        h, w = self.height, self.width

        for idx in order:
            cx, cy = int(ix_arr[idx]), int(iy_arr[idx])
            r = int(half_px_arr[idx])
            x0, x1 = max(0, cx - r), min(w, cx + r + 1)
            y0, y1 = max(0, cy - r), min(h, cy + r + 1)
            if x0 >= x1 or y0 >= y1:
                continue
            z = float(depth_w[idx])
            sub_d = self._depth[y0:y1, x0:x1]
            mask = z < sub_d
            if np.any(mask):
                sub_d[mask] = z
                self._color[y0:y1, x0:x1][mask] = col[idx]

    def draw_pointcloud(
        self,
        xyz: np.ndarray,
        rgb: np.ndarray,
        size: Optional[np.ndarray],
        model_mat: np.ndarray,
        view: np.ndarray,
        proj: np.ndarray,
        point_size: float = 4.0,
        feather: float = 2.0,
        glow: float = 0.4,
        t_sec: float = 0.0,
        impact: float = 0.0,
    ) -> None:
        if len(xyz) == 0:
            return
        self.draw_calls += 1
        self.rendered_points += len(xyz)

        pts_w = _transform_points(xyz, model_mat)
        sx, sy, depth_w, valid = self._project(pts_w, view, proj)
        if not np.any(valid):
            return

        sx = sx[valid]
        sy = sy[valid]
        depth_w = depth_w[valid]
        col = rgb[valid]
        rad = max(1, min(5, int(round(point_size * 0.55))))
        offsets = []
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                d = math.sqrt(dx * dx + dy * dy) / (rad + 0.35)
                if d <= 1.0:
                    w_k = ((1.0 - d) ** max(0.5, feather)) * (0.65 + glow * 0.9)
                    if w_k > 0.02:
                        offsets.append((dy, dx, float(w_k)))

        ix = np.round(sx).astype(np.int32)
        iy = np.round(sy).astype(np.int32)
        h, w = self.height, self.width

        for dy, dx, wk in offsets:
            px = ix + dx
            py = iy + dy
            inb = (px >= 0) & (px < w) & (py >= 0) & (py < h)
            if not np.any(inb):
                continue
            px_v = px[inb]
            py_v = py[inb]
            z_v = depth_w[inb]
            # Occlusion check against opaque geometry (with slight bias)
            vis = z_v <= (self._depth[py_v, px_v] + 0.08)
            if np.any(vis):
                np.add.at(self._color, (py_v[vis], px_v[vis]), col[inb][vis] * wk)

    def draw_mesh(
        self,
        vertices: np.ndarray,
        normals: np.ndarray,
        uvs: np.ndarray,
        indices: np.ndarray,
        model_mat: np.ndarray,
        view: np.ndarray,
        proj: np.ndarray,
        material: Optional[Dict[str, Any]] = None,
        lights: Optional[Dict[str, Any]] = None,
        cache_key: Optional[str] = None,
    ) -> None:
        if len(vertices) == 0 or len(indices) == 0:
            return
        self.draw_calls += 1
        pts_w = _transform_points(vertices, model_mat)
        n_verts = len(pts_w)
        hom = np.hstack([pts_w, np.ones((n_verts, 1), dtype=np.float32)])
        vp = (proj @ view).astype(np.float32)
        clip_all = hom @ vp.T

        mat = material or {}
        albedo = np.asarray(mat.get("albedo", (0.75, 0.75, 0.78, 1.0))[:3], dtype=np.float32)
        emissive = np.asarray(mat.get("emissive", (0.0, 0.0, 0.0)), dtype=np.float32) * float(mat.get("emissive_intensity", 0.0))

        # Rasterize triangles with near-plane clipping (w >= 0.05) + screen clamping
        tris = indices.reshape(-1, 3)
        light_dir = np.array([0.4, 0.8, 0.4], dtype=np.float32)
        light_dir /= np.linalg.norm(light_dir)
        rot_m = model_mat[:3, :3]
        nrms_w = normals @ rot_m.T

        near_w = 0.05
        h, w = self.height, self.width

        def _clip_near(poly):
            out = []
            for idx_k in range(len(poly)):
                c1, p1 = poly[idx_k]
                c2, p2 = poly[(idx_k + 1) % len(poly)]
                in1 = float(c1[3]) >= near_w
                in2 = float(c2[3]) >= near_w
                if in1 and in2:
                    out.append((c2, p2))
                elif in1 and not in2:
                    t = (float(c1[3]) - near_w) / max(1e-6, float(c1[3] - c2[3]))
                    out.append((c1 + t * (c2 - c1), p1 + t * (p2 - p1)))
                elif (not in1) and in2:
                    t = (near_w - float(c1[3])) / max(1e-6, float(c2[3] - c1[3]))
                    out.append((c1 + t * (c2 - c1), p1 + t * (p2 - p1)))
                    out.append((c2, p2))
            return out

        for i0, i1, i2 in tris:
            c0, c1, c2 = clip_all[i0], clip_all[i1], clip_all[i2]
            if float(c0[3]) < near_w and float(c1[3]) < near_w and float(c2[3]) < near_w:
                continue

            face_n = (nrms_w[i0] + nrms_w[i1] + nrms_w[i2]) / 3.0
            fn_len = float(np.linalg.norm(face_n))
            if fn_len > 1e-6:
                face_n /= fn_len
            ndotl = max(0.22, float(np.dot(face_n, light_dir)))
            tri_center = (pts_w[i0] + pts_w[i1] + pts_w[i2]) / 3.0
            shaded = self._compute_simple_lighting(tri_center[None, :], albedo[None, :] * (0.45 + 0.65 * ndotl), lights)[0] + emissive

            clipped = _clip_near([(c0, pts_w[i0]), (c1, pts_w[i1]), (c2, pts_w[i2])])
            if len(clipped) < 3:
                continue

            for fan_i in range(1, len(clipped) - 1):
                vc = [clipped[0][0], clipped[fan_i][0], clipped[fan_i + 1][0]]
                sx_t = [((float(c[0]) / float(c[3])) * 0.5 + 0.5) * w for c in vc]
                sy_t = [(0.5 - (float(c[1]) / float(c[3])) * 0.5) * h for c in vc]
                z_t = [float(c[3]) for c in vc]
                x0, x1, x2 = sx_t
                y0, y1, y2 = sy_t
                z0, z1, z2 = z_t

                area = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
                if abs(area) < 0.2:
                    continue

                bx0 = max(0, int(math.floor(min(x0, x1, x2))))
                bx1 = min(w - 1, int(math.ceil(max(x0, x1, x2))))
                by0 = max(0, int(math.floor(min(y0, y1, y2))))
                by1 = min(h - 1, int(math.ceil(max(y0, y1, y2))))
                if bx0 > bx1 or by0 > by1:
                    continue

                gx, gy = np.meshgrid(np.arange(bx0, bx1 + 1, dtype=np.float32), np.arange(by0, by1 + 1, dtype=np.float32))
                w0 = ((x1 - gx) * (y2 - gy) - (y1 - gy) * (x2 - gx)) / area
                w1 = ((x2 - gx) * (y0 - gy) - (y2 - gy) * (x0 - gx)) / area
                w2 = 1.0 - w0 - w1
                inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
                if not np.any(inside):
                    continue
                z_interp = w0 * z0 + w1 * z1 + w2 * z2
                sub_d = self._depth[by0:by1 + 1, bx0:bx1 + 1]
                mask = inside & (z_interp < sub_d)
                if np.any(mask):
                    sub_d[mask] = z_interp[mask]
                    self._color[by0:by1 + 1, bx0:bx1 + 1][mask] = shaded

    def draw_2d_layer(
        self,
        rgba_image: np.ndarray,
        x: float = 0.0,
        y: float = 0.0,
        w: Optional[float] = None,
        h: Optional[float] = None,
        additive: bool = False,
        opacity: float = 1.0,
    ) -> None:
        if rgba_image is None or rgba_image.size == 0:
            return
        self.draw_calls += 1
        src = rgba_image
        sh, sw = src.shape[:2]
        tw = int(round(w)) if w is not None else sw
        th = int(round(h)) if h is not None else sh
        if tw <= 0 or th <= 0:
            return
        if (tw, th) != (sw, sh):
            pil_src = Image.fromarray(src.astype(np.uint8), mode="RGBA").resize((tw, th), Image.BILINEAR)
            src = np.asarray(pil_src)
        ix, iy = int(round(x)), int(round(y))
        x0 = max(0, ix)
        y0 = max(0, iy)
        x1 = min(self.width, ix + tw)
        y1 = min(self.height, iy + th)
        if x0 >= x1 or y0 >= y1:
            return
        sx0, sy0 = x0 - ix, y0 - iy
        sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)
        patch = src[sy0:sy1, sx0:sx1].astype(np.float32) / 255.0
        alpha = patch[:, :, 3:4] * float(opacity)
        rgb = patch[:, :, :3]
        dst = self._color[y0:y1, x0:x1]
        if additive:
            self._color[y0:y1, x0:x1] = np.clip(dst + rgb * alpha, 0.0, 2.0)
        else:
            self._color[y0:y1, x0:x1] = dst * (1.0 - alpha) + rgb * alpha

    def apply_postfx(
        self,
        postfx_config: Dict[str, Any],
        t_sec: float = 0.0,
        impact: float = 0.0,
    ) -> None:
        if not postfx_config:
            return
        # Distance fog
        if postfx_config.get("fog_enabled", False):
            fog_col = np.asarray(postfx_config.get("fog_color", self._bg_rgb), dtype=np.float32)
            fog_density = float(postfx_config.get("fog_density", 0.04))
            finite = np.isfinite(self._depth)
            fog_f = np.zeros((self.height, self.width, 1), dtype=np.float32)
            fog_f[finite, 0] = 1.0 - np.exp(-np.clip(self._depth[finite] * fog_density, 0.0, 5.0))
            self._color = self._color * (1.0 - fog_f) + fog_col[None, None, :] * fog_f

        # Soft Bloom via Pillow GaussianBlur on HDR highlights
        if postfx_config.get("bloom_enabled", True):
            thresh = float(postfx_config.get("bloom_threshold", 0.85))
            strength = float(postfx_config.get("bloom_intensity", 0.45))
            bright = np.clip((self._color - thresh) * 255.0, 0.0, 255.0).astype(np.uint8)
            if np.any(bright > 5):
                pil_b = Image.fromarray(bright, mode="RGB").filter(ImageFilter.GaussianBlur(radius=6))
                bloom_arr = np.asarray(pil_b, dtype=np.float32) / 255.0
                self._color = self._color + bloom_arr * strength

        # ACES Filmic Tone Mapping
        if postfx_config.get("aces_tonemap", True):
            x = np.maximum(self._color, 0.0)
            self._color = np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0)

        # Style overlays (scanlines, blueprint_grid, vignette)
        fx_list = set(postfx_config.get("style_post_fx", []))
        if "scanlines" in fx_list or postfx_config.get("scanlines", False):
            self._color[::4, :, :] *= 0.80
        if "blueprint_grid" in fx_list or postfx_config.get("blueprint_grid", False):
            self._color[::40, :, :] = np.clip(self._color[::40, :, :] + np.array([0.04, 0.14, 0.22], dtype=np.float32), 0.0, 1.0)
            self._color[:, ::40, :] = np.clip(self._color[:, ::40, :] + np.array([0.04, 0.14, 0.22], dtype=np.float32), 0.0, 1.0)
        if "vignette" in fx_list or postfx_config.get("vignette", False):
            yy, xx = np.mgrid[0:self.height, 0:self.width]
            dx = (xx - self.width * 0.5) / max(1.0, self.width * 0.5)
            dy = (yy - self.height * 0.5) / max(1.0, self.height * 0.5)
            vig = np.clip(1.0 - 0.38 * (dx * dx + dy * dy), 0.45, 1.0).astype(np.float32)
            self._color *= vig[:, :, None]

    def end_frame_to_bgra(self) -> np.ndarray:
        rgb_u8 = np.clip(self._color * 255.0, 0.0, 255.0).astype(np.uint8)
        bgra = np.empty((self.height, self.width, 4), dtype=np.uint8)
        bgra[:, :, 0] = rgb_u8[:, :, 2]
        bgra[:, :, 1] = rgb_u8[:, :, 1]
        bgra[:, :, 2] = rgb_u8[:, :, 0]
        bgra[:, :, 3] = 255
        return bgra

    def end_frame_to_rgba(self) -> np.ndarray:
        rgb_u8 = np.clip(self._color * 255.0, 0.0, 255.0).astype(np.uint8)
        rgba = np.empty((self.height, self.width, 4), dtype=np.uint8)
        rgba[:, :, :3] = rgb_u8
        rgba[:, :, 3] = 255
        return rgba
