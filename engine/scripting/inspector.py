"""Built-in F12 Developer Inspector Overlay (Hierarchy, Properties, Perf, Collider Debug)."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
import cairo
import numpy as np

from engine.core.components import LightComponent, PointCloudComponent, VoxelMeshComponent
from engine.core.ecs import EntityId, MetaComponent, World
from engine.core.transform import Transform3D
from engine.render.vector_bridge_pass import cairo_surface_to_rgba
from engine.ui.layout import _rounded_rect, blit_rgba_to_cairo, render_text_rgba


class DevInspector:
    """Toggleable (`F12`) runtime scene inspector, live property editor, and profiler."""

    def __init__(self) -> None:
        self.visible: bool = False
        self.selected_entity: Optional[EntityId] = None
        self.show_colliders: bool = False
        self.mode_label: str = "Game Play"
        self.fps: float = 60.0
        self.frame_ms: float = 16.6
        self.draw_calls: int = 0
        self.voxel_count: int = 0
        self.point_count: int = 0

    def toggle(self) -> bool:
        self.visible = not self.visible
        return self.visible

    def update_stats(self, fps: float, frame_ms: float, draw_calls: int, voxels: int, points: int) -> None:
        self.fps = float(fps)
        self.frame_ms = float(frame_ms)
        self.draw_calls = int(draw_calls)
        self.voxel_count = int(voxels)
        self.point_count = int(points)

    def nudge_selected_position(self, world: World, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0) -> None:
        if self.selected_entity is None:
            return
        tr = world.get_component(self.selected_entity, Transform3D)
        if tr is not None:
            tr.translate(dx, dy, dz, world=world)

    def set_selected_light_intensity(self, world: World, intensity: float) -> None:
        if self.selected_entity is None:
            return
        lc = world.get_component(self.selected_entity, LightComponent)
        if lc is not None:
            lc.intensity = float(intensity)

    def _draw_collider_wireframes(
        self,
        ctx: cairo.Context,
        world: World,
        width: int,
        height: int,
        view: Optional[np.ndarray],
        proj: Optional[np.ndarray],
    ) -> None:
        if not self.show_colliders or view is None or proj is None:
            return
        from engine.core.components import ColliderComponent, VoxelChunkCollider
        from engine.physics.backend import _get_world_aabb

        vp = (proj @ view).astype(np.float32)
        edges = (
            (0, 1), (1, 3), (3, 2), (2, 0),
            (4, 5), (5, 7), (7, 6), (6, 4),
            (0, 4), (1, 5), (2, 6), (3, 7),
        )
        ctx.save()
        ctx.set_source_rgba(0.13, 0.77, 0.37, 0.85)
        ctx.set_line_width(1.4)

        items = []
        for eid, (tr, col) in world.query(Transform3D, ColliderComponent):
            if col.shape not in ("plane", "rect2d", "circle2d", "polygon2d"):
                items.append(_get_world_aabb(eid, tr, col, None, world))
        for eid, (tr, vcol) in world.query(Transform3D, VoxelChunkCollider):
            items.append(_get_world_aabb(eid, tr, None, vcol, world))

        for bmin, bmax in items:
            corners = np.array([
                [bmin[0], bmin[1], bmin[2], 1.0],
                [bmax[0], bmin[1], bmin[2], 1.0],
                [bmin[0], bmax[1], bmin[2], 1.0],
                [bmax[0], bmax[1], bmin[2], 1.0],
                [bmin[0], bmin[1], bmax[2], 1.0],
                [bmax[0], bmin[1], bmax[2], 1.0],
                [bmin[0], bmax[1], bmax[2], 1.0],
                [bmax[0], bmax[1], bmax[2], 1.0],
            ], dtype=np.float32)
            clip = corners @ vp.T
            pts2d = []
            for c in clip:
                if c[3] <= 0.05:
                    pts2d.append(None)
                else:
                    sx = ((c[0] / c[3]) * 0.5 + 0.5) * width
                    sy = (0.5 - (c[1] / c[3]) * 0.5) * height
                    pts2d.append((float(sx), float(sy)))
            for a, b in edges:
                if pts2d[a] is not None and pts2d[b] is not None:
                    ctx.move_to(*pts2d[a])
                    ctx.line_to(*pts2d[b])
        ctx.stroke()
        ctx.restore()

    def render_to_rgba(
        self,
        world: World,
        width: int,
        height: int,
        style_id: str = "epic_sacred_cosmos",
        view: Optional[np.ndarray] = None,
        proj: Optional[np.ndarray] = None,
    ) -> Optional[np.ndarray]:
        if not self.visible and not self.show_colliders:
            return None

        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(width), int(height))
        ctx = cairo.Context(surf)
        self._draw_collider_wireframes(ctx, world, width, height, view, proj)
        if not self.visible:
            return cairo_surface_to_rgba(surf)

        pw, ph = 340.0, min(540.0, height - 40.0)
        px, py = 18.0, 82.0
        _rounded_rect(ctx, px, py, pw, ph, 10.0)
        ctx.set_source_rgba(0.05, 0.07, 0.12, 0.90)
        ctx.fill_preserve()
        ctx.set_source_rgba(0.22, 0.74, 0.97, 0.75)
        ctx.set_line_width(1.5)
        ctx.stroke()

        lines: List[str] = [
            f"[F12 DevInspector] Mode: {self.mode_label}",
            f"Style: {style_id} | Colliders: {'ON' if self.show_colliders else 'OFF'}",
            f"FPS: {self.fps:.1f} ({self.frame_ms:.2f} ms) | DC: {self.draw_calls}",
            f"Voxels: {self.voxel_count} | Points: {self.point_count}",
            "--- Scene Hierarchy ---",
        ]

        entities = world.all_entities(include_disabled=True)
        for eid in entities[:12]:
            meta = world.get_component(eid, MetaComponent)
            name = meta.name if meta else f"Entity_{eid}"
            vis_tag = "" if world.is_enabled(eid) else " [OFF]"
            sel = ">" if eid == self.selected_entity else " "
            lines.append(f"{sel} #{eid} {name}{vis_tag}")

        if self.selected_entity is not None and world.exists(self.selected_entity):
            tr = world.get_component(self.selected_entity, Transform3D)
            lc = world.get_component(self.selected_entity, LightComponent)
            lines.append("--- Selected Inspector ---")
            if tr is not None:
                p = tr.position
                lines.append(f"Pos: ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f})")
            if lc is not None:
                lines.append(f"Light[{lc.light_type}] Int={lc.intensity:.2f}")

        cy = py + 14.0
        for idx, text in enumerate(lines):
            col = (56, 189, 248, 255) if idx == 0 else (226, 232, 240, 255)
            rgba = render_text_rgba(text, font_size=13, color=col, bold=(idx == 0), max_width=int(pw - 24))
            blit_rgba_to_cairo(ctx, rgba, px + 12.0, cy)
            cy += max(20.0, float(rgba.shape[0]))

        return cairo_surface_to_rgba(surf)
