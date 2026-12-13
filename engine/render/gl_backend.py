"""ModernGL GPU Implementation of IRenderBackend (OpenGL 3.3+ Core Profile)."""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple
import numpy as np

from .backend import IRenderBackend
from .context import RenderContext
from .mesh_pass import MeshRenderPass
from .pointcloud_pass import PointCloudRenderPass
from .skybox_pass import SkyboxPass
from .sprite2d_pass import Sprite2DPass
from .voxel_pass import VoxelRenderPass


def _extract_cam_pos(view: np.ndarray) -> np.ndarray:
    """Recover world camera position from standard right-handed view matrix."""
    r = view[:3, :3]
    t = view[:3, 3]
    return (-r.T @ t).astype(np.float32)


class ModernGLBackend(IRenderBackend):
    """Hardware-accelerated OpenGL 3.3+ backend using ModernGL."""

    backend_name = "gpu"

    def __init__(
        self,
        width: int = 1280,
        height: int = 720,
        headless: bool = True,
        title: str = "Vibe Engine v7.0",
    ) -> None:
        super().__init__(width, height)
        self.render_ctx = RenderContext(width=width, height=height, headless=headless, title=title)
        self.ctx = self.render_ctx.ctx
        self.ctx.enable(self.ctx.DEPTH_TEST | self.ctx.BLEND)
        self.ctx.blend_func = (self.ctx.SRC_ALPHA, self.ctx.ONE_MINUS_SRC_ALPHA)

        # HDR scene FBO (RGBA16F + readable Depth Texture for SSAO/Fog) + final LDR FBO (RGBA8)
        self._hdr_tex = self.ctx.texture((self.width, self.height), 4, dtype="f2")
        self._hdr_depth = self.ctx.depth_texture((self.width, self.height))
        self._hdr_depth.compare_func = ""
        self._hdr_depth.filter = (self.ctx.NEAREST, self.ctx.NEAREST)
        self._hdr_fbo = self.ctx.framebuffer(color_attachments=[self._hdr_tex], depth_attachment=self._hdr_depth)

        self._ldr_tex = self.ctx.texture((self.width, self.height), 4)
        self._ldr_fbo = self.ctx.framebuffer(color_attachments=[self._ldr_tex])
        self._bg_rgb: Tuple[float, float, float] = (0.035, 0.051, 0.086)
        self._light_ubo = self.ctx.buffer(reserve=17 * 32)

        self.skybox_pass = SkyboxPass(self.ctx)
        self.voxel_pass = VoxelRenderPass(self.ctx)
        self.pointcloud_pass = PointCloudRenderPass(self.ctx)
        self.mesh_pass = MeshRenderPass(self.ctx)
        self.sprite2d_pass = Sprite2DPass(self.ctx)

        # Optional Phase 3 extensions attached lazily
        self.shadow_pass: Any = None
        self.postfx_stack: Any = None
        self._last_shadow_tex: Any = None
        self._last_light_vp: Optional[np.ndarray] = None
        self._postfx_applied: bool = False

    def _ensure_fbos(self, w: int, h: int) -> None:
        if w == self.width and h == self.height:
            return
        self.width, self.height = int(w), int(h)
        for obj in (self._hdr_fbo, self._hdr_tex, self._hdr_depth, self._ldr_fbo, self._ldr_tex):
            obj.release()
        self._hdr_tex = self.ctx.texture((self.width, self.height), 4, dtype="f2")
        self._hdr_depth = self.ctx.depth_texture((self.width, self.height))
        self._hdr_depth.compare_func = ""
        self._hdr_depth.filter = (self.ctx.NEAREST, self.ctx.NEAREST)
        self._hdr_fbo = self.ctx.framebuffer(color_attachments=[self._hdr_tex], depth_attachment=self._hdr_depth)
        self._ldr_tex = self.ctx.texture((self.width, self.height), 4)
        self._ldr_fbo = self.ctx.framebuffer(color_attachments=[self._ldr_tex])
        if self.postfx_stack is not None:
            self.postfx_stack.resize(self.width, self.height)

    def begin_frame(
        self,
        width: Optional[int] = None,
        height: Optional[int] = None,
        bg_rgb: Tuple[float, float, float] = (0.035, 0.051, 0.086),
        style_id: str = "epic_sacred_cosmos",
    ) -> None:
        w = width or self.width
        h = height or self.height
        self._ensure_fbos(w, h)
        self._hdr_fbo.use()
        self.ctx.viewport = (0, 0, self.width, self.height)
        self.ctx.enable(self.ctx.DEPTH_TEST | self.ctx.BLEND)
        self.ctx.blend_func = (self.ctx.SRC_ALPHA, self.ctx.ONE_MINUS_SRC_ALPHA)
        self._bg_rgb = bg_rgb
        self.ctx.clear(bg_rgb[0], bg_rgb[1], bg_rgb[2], 1.0, depth=1.0)
        self.draw_calls = 0
        self.rendered_voxels = 0
        self.rendered_points = 0
        self._postfx_applied = False
        self._last_shadow_tex = None
        self._last_light_vp = None

    def draw_skybox(
        self,
        view: np.ndarray,
        proj: np.ndarray,
        style_profile: Dict[str, Any],
        t_sec: float = 0.0,
        impact: float = 0.0,
    ) -> None:
        self._hdr_fbo.use()
        self.ctx.disable(self.ctx.DEPTH_TEST)
        self.skybox_pass.draw(style_profile, t_sec=t_sec, impact=impact)
        self.ctx.enable(self.ctx.DEPTH_TEST)
        self.draw_calls += 1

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
        self._hdr_fbo.use()
        self.ctx.enable(self.ctx.DEPTH_TEST)
        self.ctx.blend_func = (self.ctx.SRC_ALPHA, self.ctx.ONE_MINUS_SRC_ALPHA)
        self._upload_light_ubo(lights)
        cam_pos = _extract_cam_pos(view)
        cnt = self.voxel_pass.draw(
            xyz,
            rgb,
            voxel_size,
            model_mat,
            view,
            proj,
            cam_pos,
            ao=ao,
            lights=lights,
            material_style=material_style,
            emissive=emissive,
            cache_key=cache_key,
            t_sec=t_sec,
            shadow_tex=self._last_shadow_tex,
            light_vp=self._last_light_vp,
        )
        self.draw_calls += 1
        self.rendered_voxels += cnt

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
        self._hdr_fbo.use()
        self.ctx.enable(self.ctx.DEPTH_TEST)
        # Keep depth test enabled, disable depth writes, use additive glow
        self.ctx.depth_mask = False
        self.ctx.blend_func = (self.ctx.ONE, self.ctx.ONE)
        cnt = self.pointcloud_pass.draw(
            xyz,
            rgb,
            size,
            model_mat,
            view,
            proj,
            (self.width, self.height),
            point_size=point_size,
            feather=feather,
            glow=glow,
        )
        self.ctx.depth_mask = True
        self.ctx.blend_func = (self.ctx.SRC_ALPHA, self.ctx.ONE_MINUS_SRC_ALPHA)
        self.draw_calls += 1
        self.rendered_points += cnt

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
        self._hdr_fbo.use()
        self.ctx.enable(self.ctx.DEPTH_TEST)
        self.ctx.blend_func = (self.ctx.SRC_ALPHA, self.ctx.ONE_MINUS_SRC_ALPHA)
        self._upload_light_ubo(lights)
        cam_pos = _extract_cam_pos(view)
        self.mesh_pass.draw(
            vertices,
            normals,
            uvs,
            indices,
            model_mat,
            view,
            proj,
            cam_pos,
            material=material,
            lights=lights,
            cache_key=cache_key,
            shadow_tex=self._last_shadow_tex,
            light_vp=self._last_light_vp,
        )
        self.draw_calls += 1

    def _ensure_ldr_ready(self) -> None:
        if not self._postfx_applied:
            self.apply_postfx({"bloom_enabled": False, "aces_tonemap": True})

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
        self._ensure_ldr_ready()
        self._ldr_fbo.use()
        self.ctx.disable(self.ctx.DEPTH_TEST)
        if additive:
            self.ctx.blend_func = (self.ctx.SRC_ALPHA, self.ctx.ONE)
        else:
            self.ctx.blend_func = (self.ctx.SRC_ALPHA, self.ctx.ONE_MINUS_SRC_ALPHA)
        self.sprite2d_pass.draw_rgba(
            rgba_image,
            (self.width, self.height),
            x=x,
            y=y,
            w=w,
            h=h,
            opacity=opacity,
        )
        self.ctx.blend_func = (self.ctx.SRC_ALPHA, self.ctx.ONE_MINUS_SRC_ALPHA)
        self.ctx.enable(self.ctx.DEPTH_TEST)
        self.draw_calls += 1

    def _upload_light_ubo(self, lights: Optional[Dict[str, Any]]) -> None:
        from .lighting import pack_light_ubo_buffer
        buf = pack_light_ubo_buffer(lights or {})
        self._light_ubo.write(buf)
        self._light_ubo.bind_to_uniform_block(0)

    def apply_postfx(
        self,
        postfx_config: Dict[str, Any],
        t_sec: float = 0.0,
        impact: float = 0.0,
    ) -> None:
        if self.postfx_stack is None:
            from .postfx import PostFXStack
            self.postfx_stack = PostFXStack(self.ctx, self.width, self.height)
        cfg = dict(postfx_config)
        cfg.setdefault("fog_color", self._bg_rgb)
        self.postfx_stack.process(
            src_hdr_tex=self._hdr_tex,
            dst_ldr_fbo=self._ldr_fbo,
            config=cfg,
            t_sec=t_sec,
            impact=impact,
            src_depth_tex=self._hdr_depth,
        )
        self._postfx_applied = True
        self.draw_calls += 1

    def end_frame_to_rgba(self) -> np.ndarray:
        self._ensure_ldr_ready()
        raw = self._ldr_fbo.read(components=4, alignment=1)
        arr = np.frombuffer(raw, dtype=np.uint8).reshape((self.height, self.width, 4))
        return np.flipud(arr).copy()

    def end_frame_to_bgra(self) -> np.ndarray:
        rgba = self.end_frame_to_rgba()
        return rgba[:, :, [2, 1, 0, 3]].copy()

    def present(self) -> None:
        if self.render_ctx.window is not None:
            self._ensure_ldr_ready()
            w, h = self.render_ctx.get_framebuffer_size()
            self.ctx.screen.use()
            self.ctx.viewport = (0, 0, w, h)
            self.ctx.disable(self.ctx.DEPTH_TEST)
            if self.postfx_stack is not None:
                self.postfx_stack.blit_to_screen(self._ldr_tex, (w, h))
            self.ctx.enable(self.ctx.DEPTH_TEST)
            self.render_ctx.swap_buffers()

    def should_close(self) -> bool:
        return self.render_ctx.should_close()

    def poll_events(self) -> None:
        self.render_ctx.poll_events()

    def release(self) -> None:
        for pass_obj in (
            self.skybox_pass,
            self.voxel_pass,
            self.pointcloud_pass,
            self.mesh_pass,
            self.sprite2d_pass,
            self.shadow_pass,
            self.postfx_stack,
        ):
            if pass_obj is not None:
                pass_obj.release()
        for obj in (self._hdr_fbo, self._hdr_tex, self._hdr_depth, self._ldr_fbo, self._ldr_tex, self._light_ubo):
            if obj is not None:
                obj.release()
        self.render_ctx.release()
