"""
Unified RenderPipeline orchestrating ECS World -> Skybox -> Opaque 3D -> Transparent 3D -> PostFX -> 2D -> UI.
"""
from __future__ import annotations

import sys
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from engine.compat.v6_adapter import V6AssetAdapter
from engine.core.components import (
    CameraComponent,
    LightComponent,
    MeshComponent,
    PointCloudComponent,
    Sprite2DComponent,
    VoxelMeshComponent,
)
from engine.core.ecs import World
from engine.core.transform import Transform2D, Transform3D, mat4_look_at, mat4_ortho, mat4_perspective, sync_transform_hierarchy
from engine.paths import SCRIPTS_DIR
from .backend import IRenderBackend
from .mesh_pass import resolve_mesh_geometry
from .vector_bridge_pass import VectorCanvasPass


def _apply_v6_motion(xyz: np.ndarray, rgb: np.ndarray, motion: str, t_sec: float, impact: float, strength: float, speed: float):
    if not motion or motion in ("static", "none"):
        return xyz, rgb
    sdir = str(SCRIPTS_DIR)
    if sdir not in sys.path:
        sys.path.insert(0, sdir)
    from motion.motions import apply_motion  # type: ignore

    return apply_motion(xyz, rgb, t_sec=t_sec, impact=impact, motion=motion, strength=strength, speed=speed)


def _apply_voxel_transition(xyz: np.ndarray, ttype: str, u: float) -> np.ndarray:
    """Apply vectorized 3D voxel entry transition (drop_stack / layer_print / explode / flip / vortex)."""
    if u >= 0.999 or ttype in ("flythrough", "none", ""):
        return xyz
    u_c = max(0.0, min(1.0, float(u)))
    ease = 1.0 - (1.0 - u_c) ** 3
    p = xyz.copy()
    if ttype == "voxel_drop_stack":
        p[:, 1] += (1.0 - ease) * 2.2
    elif ttype == "voxel_layer_print":
        ymax = float(p[:, 1].max()) if len(p) else 1.0
        ymin = float(p[:, 1].min()) if len(p) else 0.0
        cutoff = ymin + (ymax - ymin + 0.05) * ease
        p = p[p[:, 1] <= cutoff]
    elif ttype == "voxel_explode_assemble":
        center = p.mean(axis=0, keepdims=True)
        p = center + (p - center) * (1.0 + (1.0 - ease) * 2.4)
    elif ttype == "voxel_flip_construct":
        ang = (1.0 - ease) * 3.14159
        ca, sa = np.cos(ang), np.sin(ang)
        x = p[:, 0].copy()
        z = p[:, 2].copy()
        p[:, 0] = x * ca - z * sa
        p[:, 2] = x * sa + z * ca
    elif ttype == "voxel_vortex_coalesce":
        ang = (1.0 - ease) * 6.283
        ca, sa = np.cos(ang), np.sin(ang)
        x = p[:, 0].copy() * (1.0 + (1.0 - ease))
        z = p[:, 2].copy() * (1.0 + (1.0 - ease))
        p[:, 0] = x * ca - z * sa
        p[:, 2] = x * sa + z * ca
    return p


class RenderPipeline:
    """
    Dual-mode unified RenderPipeline consuming an ECS World and producing frames
    on either ModernGLBackend or PyCairoSoftwareBackend.
    """

    def __init__(self, backend: IRenderBackend) -> None:
        self.backend = backend
        self.vector_pass = VectorCanvasPass()
        self._style_cache: Dict[str, Dict[str, Any]] = {}

    def _get_style(self, style_id: str) -> Dict[str, Any]:
        if style_id not in self._style_cache:
            self._style_cache[style_id] = V6AssetAdapter.get_style(style_id)
        return self._style_cache[style_id]

    def _collect_lights(self, world: World, t_sec: float, impact: float) -> Dict[str, Any]:
        out: Dict[str, List[Dict[str, Any]]] = {
            "directional": [],
            "point": [],
            "spot": [],
            "hemisphere": [],
        }
        for _, (tr, lc) in world.query(Transform3D, LightComponent):
            wpos = tr.get_world_position(world)
            intensity = float(lc.intensity)
            if lc.flicker:
                import math
                intensity *= 1.0 + lc.flicker_amount * math.sin(t_sec * lc.flicker_speed + float(wpos[0]))
            if lc.beat_sync:
                intensity *= 1.0 + 0.35 * impact
            entry = {
                "position": tuple(float(v) for v in wpos),
                "color": lc.color,
                "ground_color": lc.ground_color,
                "intensity": intensity,
                "radius": lc.radius,
                "direction": lc.direction,
                "inner_cone_deg": lc.inner_cone_deg,
                "outer_cone_deg": lc.outer_cone_deg,
                "cast_shadow": lc.cast_shadow,
            }
            if lc.light_type in out:
                out[lc.light_type].append(entry)
        return out

    def _resolve_camera(self, world: World, width: int, height: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        aspect = float(width) / max(1.0, float(height))
        cam_tr: Optional[Transform3D] = None
        cam_comp: Optional[CameraComponent] = None
        for _, (tr, cam) in world.query(Transform3D, CameraComponent):
            if cam.is_main:
                cam_tr, cam_comp = tr, cam
                break
            if cam_tr is None:
                cam_tr, cam_comp = tr, cam

        if cam_tr is None or cam_comp is None:
            eye = np.array([0.0, 1.0, 3.2], dtype=np.float32)
            view = mat4_look_at(eye, np.array([0.0, 0.35, 0.0], dtype=np.float32))
            proj = mat4_perspective(48.0, aspect, 0.05, 200.0)
            return view, proj, eye

        eye = cam_tr.get_world_position(world)
        fwd = cam_tr.forward()
        up = cam_tr.up()
        view = mat4_look_at(eye, eye + fwd, up)
        if cam_comp.projection == "orthographic":
            hs = cam_comp.ortho_size
            proj = mat4_ortho(-hs * aspect, hs * aspect, -hs, hs, cam_comp.near, cam_comp.far)
        else:
            proj = mat4_perspective(cam_comp.fov_deg, aspect, cam_comp.near, cam_comp.far)
        return view, proj, eye

    def render_world(
        self,
        world: World,
        style_id: str = "epic_sacred_cosmos",
        t_sec: float = 0.0,
        impact: float = 0.0,
        beat_f: float = 1.0,
        postfx_overrides: Optional[Dict[str, Any]] = None,
        ui_rgba: Optional[np.ndarray] = None,
        debug_rgba: Optional[np.ndarray] = None,
        material_style_override: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ) -> None:
        sync_transform_hierarchy(world)
        w = width or self.backend.width
        h = height or self.backend.height
        style_prof = self._get_style(style_id)
        bg = tuple(float(x) for x in style_prof.get("bg_rgb", (0.035, 0.051, 0.086)))

        self.backend.begin_frame(width=w, height=h, bg_rgb=bg, style_id=style_id)
        view, proj, _ = self._resolve_camera(world, w, h)
        lights = self._collect_lights(world, t_sec, impact)

        # Optional Shadow Pass on GPU backend
        if hasattr(self.backend, "ctx") and lights["directional"]:
            dl0 = lights["directional"][0]
            if dl0.get("cast_shadow", False):
                if self.backend.shadow_pass is None:
                    from .shadow_pass import ShadowPass
                    self.backend.shadow_pass = ShadowPass(self.backend.ctx)
                self.backend._last_shadow_tex, self.backend._last_light_vp = self.backend.shadow_pass.render(
                    world, dl0["direction"]
                )
                # Restore viewport/FBO after shadow pass
                self.backend._hdr_fbo.use()
                self.backend.ctx.viewport = (0, 0, self.backend.width, self.backend.height)

        # 1. Skybox
        self.backend.draw_skybox(view, proj, style_prof, t_sec=t_sec, impact=impact)

        # 2. Opaque 3D: Meshes & Voxels
        for eid, (tr, mesh) in world.query(Transform3D, MeshComponent):
            verts, norms, uvs, idx = resolve_mesh_geometry(mesh)
            mat_dict = {
                "albedo": mesh.albedo,
                "metallic": mesh.metallic,
                "roughness": mesh.roughness,
                "emissive": mesh.emissive,
                "emissive_intensity": mesh.emissive_intensity,
                "material_style": material_style_override or mesh.material_style,
            }
            self.backend.draw_mesh(
                verts,
                norms,
                uvs,
                idx,
                tr.get_world_matrix(world),
                view,
                proj,
                material=mat_dict,
                lights=lights,
                cache_key=f"mesh_{eid}" if not mesh.source_path else f"mesh_{mesh.source_path}",
            )

        for eid, (tr, vox) in world.query(Transform3D, VoxelMeshComponent):
            if vox.xyz is None or vox.rgb is None or len(vox.xyz) == 0:
                continue
            xyz_anim, rgb_anim = _apply_v6_motion(
                vox.xyz, vox.rgb, vox.motion, t_sec, impact, vox.motion_strength, vox.motion_speed
            )
            xyz_anim = _apply_voxel_transition(xyz_anim, vox.transition_type, vox.transition_progress)
            if len(xyz_anim) == 0:
                continue
            if len(xyz_anim) != len(rgb_anim):
                rgb_anim = rgb_anim[:len(xyz_anim)]
            is_static = vox.motion in ("static", "none") and vox.transition_progress >= 0.999
            self.backend.draw_voxels(
                xyz_anim,
                rgb_anim,
                vox.voxel_size,
                tr.get_world_matrix(world),
                view,
                proj,
                ao=vox.ao[:len(xyz_anim)] if vox.ao is not None else None,
                lights=lights,
                material_style=material_style_override or vox.material_style,
                emissive=vox.emissive,
                cache_key=f"vox_{eid}" if is_static else None,
                t_sec=t_sec,
                impact=impact,
            )

        # 3. Transparent 3D: PointClouds & ParticleEmitters
        for _, (tr, pc) in world.query(Transform3D, PointCloudComponent):
            if pc.xyz is None or pc.rgb is None or len(pc.xyz) == 0:
                continue
            xyz_anim, rgb_anim = _apply_v6_motion(
                pc.xyz, pc.rgb, pc.motion, t_sec, impact, pc.motion_strength, pc.motion_speed
            )
            self.backend.draw_pointcloud(
                xyz_anim,
                rgb_anim,
                pc.size,
                tr.get_world_matrix(world),
                view,
                proj,
                point_size=pc.point_size,
                feather=pc.feather,
                glow=pc.glow,
                t_sec=t_sec,
                impact=impact,
            )

        # Render any attached ParticleEmitters if physics particles module is loaded
        try:
            from engine.physics.particles import ParticleEmitterComponent
            for _, (tr, emitter) in world.query(Transform3D, ParticleEmitterComponent):
                if emitter.active_count > 0:
                    pxyz, prgb, psize = emitter.get_render_arrays()
                    self.backend.draw_pointcloud(
                        pxyz,
                        prgb,
                        psize,
                        np.eye(4, dtype=np.float32),
                        view,
                        proj,
                        point_size=emitter.point_size,
                        feather=1.8,
                        glow=0.65,
                        t_sec=t_sec,
                        impact=impact,
                    )
        except ImportError:
            pass

        # 4. PostFX
        from .postfx import resolve_postfx_for_style
        pfx_cfg = resolve_postfx_for_style(style_prof, overrides=postfx_overrides)
        self.backend.apply_postfx(pfx_cfg, t_sec=t_sec, impact=impact)

        # 5. 2D World / Wargame / Vector Layers (sorted by z_index)
        layers_2d = sorted(
            list(world.query(Transform2D, Sprite2DComponent)),
            key=lambda item: item[1][0].z_index,
        )
        for _, (tr2, sp) in layers_2d:
            if sp.kind == "wargame":
                rgba = self.vector_pass.render_wargame_to_rgba(
                    sp.payload,
                    beat_f=beat_f,
                    impact=impact,
                    width=int(sp.width),
                    height=int(sp.height),
                    t_sec=t_sec,
                )
                self.backend.draw_2d_layer(
                    rgba,
                    x=float(tr2.position[0]),
                    y=float(tr2.position[1]),
                    w=sp.width * float(tr2.scale[0]),
                    h=sp.height * float(tr2.scale[1]),
                    additive=sp.additive,
                )
            elif sp.kind == "mg_vector":
                rgba = self.vector_pass.render_astrolabe_mg_to_rgba(
                    width=int(sp.width),
                    height=int(sp.height),
                    t_sec=t_sec,
                    impact=impact,
                )
                self.backend.draw_2d_layer(
                    rgba,
                    x=float(tr2.position[0]),
                    y=float(tr2.position[1]),
                    additive=True,
                )
            elif "rgba" in sp.payload:
                self.backend.draw_2d_layer(
                    sp.payload["rgba"],
                    x=float(tr2.position[0]),
                    y=float(tr2.position[1]),
                    w=sp.width * float(tr2.scale[0]),
                    h=sp.height * float(tr2.scale[1]),
                    additive=sp.additive,
                )

        # 6. UI / HUD & DevInspector overlay
        if ui_rgba is not None:
            self.backend.draw_2d_layer(ui_rgba, x=0.0, y=0.0, w=float(w), h=float(h))
        if debug_rgba is not None:
            self.backend.draw_2d_layer(debug_rgba, x=0.0, y=0.0, w=float(w), h=float(h))
