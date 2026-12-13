"""Anchor-Based Responsive UI Layout Engine, Containers, and CJK Text LRU Cache."""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from enum import Enum
import math
from typing import Any, Callable, Dict, List, Optional, Tuple
import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from engine.render.vector_bridge_pass import cairo_surface_to_rgba, resolve_cjk_font


class Anchor(str, Enum):
    TOP_LEFT = "TOP_LEFT"
    TOP_CENTER = "TOP_CENTER"
    TOP_RIGHT = "TOP_RIGHT"
    CENTER_LEFT = "CENTER_LEFT"
    CENTER = "CENTER"
    CENTER_RIGHT = "CENTER_RIGHT"
    BOTTOM_LEFT = "BOTTOM_LEFT"
    BOTTOM_CENTER = "BOTTOM_CENTER"
    BOTTOM_RIGHT = "BOTTOM_RIGHT"
    STRETCH = "STRETCH"


@dataclass
class Rect:
    x: float
    y: float
    w: float
    h: float

    def contains(self, px: float, py: float) -> bool:
        return self.x <= px <= self.x + self.w and self.y <= py <= self.y + self.h


_FONT_CACHE: Dict[Tuple[str, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}
_TEXT_LRU: "OrderedDict[Tuple[Any, ...], np.ndarray]" = OrderedDict()
_MAX_TEXT_CACHE = 256


def _get_font(size: int, bold: bool = True, serif: bool = False):
    path = resolve_cjk_font(bold=bold, serif=serif)
    key = (path, int(max(8, size)))
    if key not in _FONT_CACHE:
        if path:
            _FONT_CACHE[key] = ImageFont.truetype(path, key[1])
        else:
            _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


def render_text_rgba(
    text: str,
    font_size: int = 20,
    color: Tuple[int, int, int, int] = (248, 250, 252, 255),
    bold: bool = True,
    serif: bool = False,
    glow_color: Optional[Tuple[int, int, int, int]] = None,
    glow_radius: int = 0,
    stroke_color: Optional[Tuple[int, int, int, int]] = None,
    stroke_width: int = 0,
    max_width: Optional[int] = None,
) -> np.ndarray:
    """Render high-DPI CJK/Latin text with optional glow/stroke into a cached RGBA ndarray."""
    if not text:
        return np.zeros((1, 1, 4), dtype=np.uint8)
    key = (text, int(font_size), color, bold, serif, glow_color, int(glow_radius), stroke_color, int(stroke_width), max_width)
    if key in _TEXT_LRU:
        _TEXT_LRU.move_to_end(key)
        return _TEXT_LRU[key]

    font = _get_font(font_size, bold=bold, serif=serif)
    dummy = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(dummy)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = max(4, bbox[2] - bbox[0])
    th = max(4, bbox[3] - bbox[1])

    if max_width is not None and tw > max_width and font_size > 12:
        new_sz = max(12, int(font_size * max_width / tw))
        font = _get_font(new_sz, bold=bold, serif=serif)
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = max(4, bbox[2] - bbox[0])
        th = max(4, bbox[3] - bbox[1])

    pad = max(4, glow_radius * 2 + stroke_width + 2)
    iw, ih = tw + pad * 2, th + pad * 2
    img = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))
    ox = pad - bbox[0]
    oy = pad - bbox[1]

    if glow_color is not None and glow_radius > 0:
        g_img = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))
        ImageDraw.Draw(g_img).text((ox, oy), text, font=font, fill=glow_color)
        g_img = g_img.filter(ImageFilter.GaussianBlur(radius=glow_radius))
        img = Image.alpha_composite(img, g_img)

    d = ImageDraw.Draw(img)
    if stroke_color is not None and stroke_width > 0:
        d.text((ox, oy), text, font=font, fill=color, stroke_width=stroke_width, stroke_fill=stroke_color)
    else:
        d.text((ox, oy), text, font=font, fill=color)

    arr = np.asarray(img, dtype=np.uint8).copy()
    _TEXT_LRU[key] = arr
    if len(_TEXT_LRU) > _MAX_TEXT_CACHE:
        _TEXT_LRU.popitem(last=False)
    return arr


def _rounded_rect(ctx: cairo.Context, x: float, y: float, w: float, h: float, r: float) -> None:
    r = min(r, w * 0.5, h * 0.5)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi * 0.5, 0.0)
    ctx.arc(x + w - r, y + h - r, r, 0.0, math.pi * 0.5)
    ctx.arc(x + r, y + h - r, r, math.pi * 0.5, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, math.pi * 1.5)
    ctx.close_path()


def _hex_rgba01(hex_color: str, alpha: float = 1.0) -> Tuple[float, float, float, float]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (0.96, 0.62, 0.04, alpha)
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0, alpha)


def blit_rgba_to_cairo(ctx: cairo.Context, rgba: np.ndarray, x: float, y: float, alpha: float = 1.0) -> None:
    if rgba is None or rgba.size == 0:
        return
    h, w = rgba.shape[:2]
    # Convert straight RGBA -> premultiplied BGRA for Cairo ARGB32
    bgra = np.empty((h, w, 4), dtype=np.uint8)
    a = rgba[:, :, 3:4].astype(np.float32) / 255.0
    bgra[:, :, 0] = np.clip(rgba[:, :, 2] * a[:, :, 0], 0, 255).astype(np.uint8)
    bgra[:, :, 1] = np.clip(rgba[:, :, 1] * a[:, :, 0], 0, 255).astype(np.uint8)
    bgra[:, :, 2] = np.clip(rgba[:, :, 0] * a[:, :, 0], 0, 255).astype(np.uint8)
    bgra[:, :, 3] = rgba[:, :, 3]
    surf = cairo.ImageSurface.create_for_data(bgra, cairo.FORMAT_ARGB32, w, h, w * 4)
    ctx.save()
    ctx.set_source_surface(surf, x, y)
    if alpha < 0.999:
        ctx.paint_with_alpha(alpha)
    else:
        ctx.paint()
    ctx.restore()


class UINode:
    """Base node in the responsive retained-mode UI tree."""

    def __init__(
        self,
        node_id: str = "",
        anchor: Anchor = Anchor.TOP_LEFT,
        offset: Tuple[float, float] = (0.0, 0.0),
        size: Tuple[float, float] = (160.0, 44.0),
        size_pct: Optional[Tuple[float, float]] = None,
        padding: Tuple[float, float, float, float] = (8.0, 8.0, 8.0, 8.0),
        margin: float = 0.0,
        z_index: int = 0,
        visible: bool = True,
        opacity: float = 1.0,
        accent_hex: str = "#F59E0B",
        focusable: bool = False,
    ) -> None:
        self.node_id = node_id
        self.anchor = anchor
        self.offset = offset
        self.size = size
        self.size_pct = size_pct
        self.padding = padding  # left, top, right, bottom
        self.margin = margin
        self.z_index = z_index
        self.visible = visible
        self.opacity = opacity
        self.accent_hex = accent_hex
        self.focusable = focusable
        self.parent: Optional[UINode] = None
        self.children: List[UINode] = []
        self.rect: Rect = Rect(0.0, 0.0, size[0], size[1])
        self.hovered: bool = False
        self.pressed: bool = False
        self.focused: bool = False

    def add_child(self, child: "UINode") -> "UINode":
        child.parent = self
        self.children.append(child)
        return child

    def clear_children(self) -> None:
        for c in self.children:
            c.parent = None
        self.children.clear()

    def layout(self, parent_rect: Rect, scale: float = 1.0) -> None:
        if not self.visible:
            return
        if self.anchor == Anchor.STRETCH:
            w = max(1.0, parent_rect.w - self.margin * 2.0 * scale)
            h = max(1.0, parent_rect.h - self.margin * 2.0 * scale)
            self.rect = Rect(parent_rect.x + self.margin * scale, parent_rect.y + self.margin * scale, w, h)
        else:
            if self.size_pct is not None:
                w = parent_rect.w * self.size_pct[0]
                h = parent_rect.h * self.size_pct[1]
            else:
                w = self.size[0] * scale
                h = self.size[1] * scale
            ox = self.offset[0] * scale
            oy = self.offset[1] * scale
            px, py, pw, ph = parent_rect.x, parent_rect.y, parent_rect.w, parent_rect.h

            ax_map = {
                Anchor.TOP_LEFT: (px + ox, py + oy),
                Anchor.TOP_CENTER: (px + (pw - w) * 0.5 + ox, py + oy),
                Anchor.TOP_RIGHT: (px + pw - w + ox, py + oy),
                Anchor.CENTER_LEFT: (px + ox, py + (ph - h) * 0.5 + oy),
                Anchor.CENTER: (px + (pw - w) * 0.5 + ox, py + (ph - h) * 0.5 + oy),
                Anchor.CENTER_RIGHT: (px + pw - w + ox, py + (ph - h) * 0.5 + oy),
                Anchor.BOTTOM_LEFT: (px + ox, py + ph - h + oy),
                Anchor.BOTTOM_CENTER: (px + (pw - w) * 0.5 + ox, py + ph - h + oy),
                Anchor.BOTTOM_RIGHT: (px + pw - w + ox, py + ph - h + oy),
            }
            rx, ry = ax_map[self.anchor]
            self.rect = Rect(rx, ry, w, h)

        self.layout_children(scale)

    def layout_children(self, scale: float) -> None:
        inner = Rect(
            self.rect.x + self.padding[0] * scale,
            self.rect.y + self.padding[1] * scale,
            max(1.0, self.rect.w - (self.padding[0] + self.padding[2]) * scale),
            max(1.0, self.rect.h - (self.padding[1] + self.padding[3]) * scale),
        )
        for ch in sorted(self.children, key=lambda c: c.z_index):
            ch.layout(inner, scale)

    def draw(self, ctx: cairo.Context, scale: float = 1.0) -> None:
        if not self.visible:
            return
        self.draw_self(ctx, scale)
        for ch in sorted(self.children, key=lambda c: c.z_index):
            ch.draw(ctx, scale)

    def draw_self(self, ctx: cairo.Context, scale: float) -> None:
        pass

    def on_mouse_move(self, x: float, y: float) -> Optional["UINode"]:
        if not self.visible:
            return None
        for ch in sorted(self.children, key=lambda c: -c.z_index):
            hit = ch.on_mouse_move(x, y)
            if hit is not None:
                return hit
        self.hovered = self.rect.contains(x, y)
        return self if self.hovered and self._interactive() else None

    def on_mouse_button(self, x: float, y: float, button: int, pressed: bool) -> Optional["UINode"]:
        if not self.visible:
            return None
        for ch in sorted(self.children, key=lambda c: -c.z_index):
            hit = ch.on_mouse_button(x, y, button, pressed)
            if hit is not None:
                return hit
        return None

    def on_scroll(self, x: float, y: float, dy: float) -> bool:
        for ch in sorted(self.children, key=lambda c: -c.z_index):
            if ch.visible and ch.on_scroll(x, y, dy):
                return True
        return False

    def on_key(self, key: str, pressed: bool) -> bool:
        return False

    def on_char(self, ch: str) -> bool:
        return False

    def _interactive(self) -> bool:
        return False


class Panel(UINode):
    """Styled rounded-rectangle container panel."""

    def __init__(
        self,
        bg_rgba: Tuple[float, float, float, float] = (0.06, 0.09, 0.15, 0.86),
        border_rgba: Optional[Tuple[float, float, float, float]] = (0.35, 0.45, 0.62, 0.45),
        radius: float = 12.0,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.bg_rgba = bg_rgba
        self.border_rgba = border_rgba
        self.radius = radius

    def draw_self(self, ctx: cairo.Context, scale: float) -> None:
        r = self.rect
        _rounded_rect(ctx, r.x, r.y, r.w, r.h, self.radius * scale)
        ctx.set_source_rgba(self.bg_rgba[0], self.bg_rgba[1], self.bg_rgba[2], self.bg_rgba[3] * self.opacity)
        ctx.fill_preserve()
        if self.border_rgba is not None:
            ctx.set_source_rgba(self.border_rgba[0], self.border_rgba[1], self.border_rgba[2], self.border_rgba[3] * self.opacity)
            ctx.set_line_width(1.5 * scale)
            ctx.stroke()
        else:
            ctx.new_path()


class VBoxLayout(Panel):
    """Vertical auto-stacking container."""

    def __init__(self, spacing: float = 8.0, **kwargs: Any) -> None:
        kwargs.setdefault("bg_rgba", (0.0, 0.0, 0.0, 0.0))
        kwargs.setdefault("border_rgba", None)
        super().__init__(**kwargs)
        self.spacing = spacing

    def layout_children(self, scale: float) -> None:
        cx = self.rect.x + self.padding[0] * scale
        cy = self.rect.y + self.padding[1] * scale
        inner_w = max(1.0, self.rect.w - (self.padding[0] + self.padding[2]) * scale)
        for ch in self.children:
            if not ch.visible:
                continue
            cw = ch.size[0] * scale if ch.anchor != Anchor.STRETCH else inner_w
            ch_h = ch.size[1] * scale
            ch.rect = Rect(cx, cy, min(inner_w, cw), ch_h)
            ch.layout_children(scale)
            cy += ch_h + self.spacing * scale


class HBoxLayout(Panel):
    """Horizontal auto-stacking container."""

    def __init__(self, spacing: float = 8.0, **kwargs: Any) -> None:
        kwargs.setdefault("bg_rgba", (0.0, 0.0, 0.0, 0.0))
        kwargs.setdefault("border_rgba", None)
        super().__init__(**kwargs)
        self.spacing = spacing

    def layout_children(self, scale: float) -> None:
        cx = self.rect.x + self.padding[0] * scale
        cy = self.rect.y + self.padding[1] * scale
        inner_h = max(1.0, self.rect.h - (self.padding[1] + self.padding[3]) * scale)
        for ch in self.children:
            if not ch.visible:
                continue
            cw = ch.size[0] * scale
            ch_h = ch.size[1] * scale if ch.anchor != Anchor.STRETCH else inner_h
            ch.rect = Rect(cx, cy, cw, min(inner_h, ch_h))
            ch.layout_children(scale)
            cx += cw + self.spacing * scale


class GridLayout(Panel):
    """Uniform grid container."""

    def __init__(self, columns: int = 3, spacing: float = 8.0, **kwargs: Any) -> None:
        kwargs.setdefault("bg_rgba", (0.0, 0.0, 0.0, 0.0))
        kwargs.setdefault("border_rgba", None)
        super().__init__(**kwargs)
        self.columns = max(1, int(columns))
        self.spacing = spacing

    def layout_children(self, scale: float) -> None:
        ix = self.rect.x + self.padding[0] * scale
        iy = self.rect.y + self.padding[1] * scale
        sp = self.spacing * scale
        vis = [c for c in self.children if c.visible]
        for idx, ch in enumerate(vis):
            col = idx % self.columns
            row = idx // self.columns
            cw = ch.size[0] * scale
            ch_h = ch.size[1] * scale
            ch.rect = Rect(ix + col * (cw + sp), iy + row * (ch_h + sp), cw, ch_h)
            ch.layout_children(scale)


class ScrollView(Panel):
    """Scrollable viewport container."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.scroll_y: float = 0.0

    def layout_children(self, scale: float) -> None:
        cx = self.rect.x + self.padding[0] * scale
        cy = self.rect.y + self.padding[1] * scale - self.scroll_y
        inner_w = max(1.0, self.rect.w - (self.padding[0] + self.padding[2]) * scale)
        for ch in self.children:
            if not ch.visible:
                continue
            ch_h = ch.size[1] * scale
            ch.rect = Rect(cx, cy, inner_w, ch_h)
            ch.layout_children(scale)
            cy += ch_h + 6.0 * scale

    def on_scroll(self, x: float, y: float, dy: float) -> bool:
        if self.rect.contains(x, y):
            self.scroll_y = max(0.0, self.scroll_y - dy * 24.0)
            return True
        return super().on_scroll(x, y, dy)

    def draw(self, ctx: cairo.Context, scale: float = 1.0) -> None:
        if not self.visible:
            return
        self.draw_self(ctx, scale)
        ctx.save()
        ctx.rectangle(self.rect.x, self.rect.y, self.rect.w, self.rect.h)
        ctx.clip()
        for ch in sorted(self.children, key=lambda c: c.z_index):
            ch.draw(ctx, scale)
        ctx.restore()


class UICanvas:
    """Top-level responsive UI manager dispatching layout, events, focus, and Cairo rasterization."""

    def __init__(self, ref_width: int = 1280, ref_height: int = 720) -> None:
        self.ref_width = int(ref_width)
        self.ref_height = int(ref_height)
        self.root = UINode(node_id="root", anchor=Anchor.STRETCH, size=(float(ref_width), float(ref_height)))
        self.focused_node: Optional[UINode] = None
        self.hovered_node: Optional[UINode] = None
        self.active_tooltip: Optional[Any] = None
        self.modal_open: bool = False
        self._accent_hex: str = "#F59E0B"

    def add(self, node: UINode) -> UINode:
        return self.root.add_child(node)

    def set_theme_accent(self, accent_hex: str) -> None:
        self._accent_hex = accent_hex
        def _walk(n: UINode) -> None:
            n.accent_hex = accent_hex
            for c in n.children:
                _walk(c)
        _walk(self.root)

    def update_layout(self, viewport_w: int, viewport_h: int) -> float:
        scale = min(float(viewport_w) / self.ref_width, float(viewport_h) / self.ref_height)
        self.root.rect = Rect(0.0, 0.0, float(viewport_w), float(viewport_h))
        for ch in sorted(self.root.children, key=lambda c: c.z_index):
            ch.layout(self.root.rect, scale)
        return scale

    def _clear_hover(self, node: UINode) -> None:
        node.hovered = False
        for c in node.children:
            self._clear_hover(c)

    def handle_mouse_move(self, x: float, y: float) -> Optional[UINode]:
        self._clear_hover(self.root)
        hit = self.root.on_mouse_move(x, y)
        self.hovered_node = hit
        return hit

    def handle_mouse_button(self, x: float, y: float, button: int, pressed: bool) -> Optional[UINode]:
        hit = self.root.on_mouse_button(x, y, button, pressed)
        if pressed:
            if self.focused_node is not None and self.focused_node is not hit:
                self.focused_node.focused = False
            if hit is not None and hit.focusable:
                self.focused_node = hit
                hit.focused = True
            elif hit is None:
                self.focused_node = None
        return hit

    def handle_scroll(self, x: float, y: float, dy: float) -> bool:
        return self.root.on_scroll(x, y, dy)

    def handle_key(self, key: str, pressed: bool) -> bool:
        if self.focused_node is not None and self.focused_node.on_key(key, pressed):
            return True
        if pressed and key == "TAB":
            focusables: List[UINode] = []
            def _collect(n: UINode) -> None:
                if n.visible and n.focusable:
                    focusables.append(n)
                for c in n.children:
                    _collect(c)
            _collect(self.root)
            if focusables:
                if self.focused_node in focusables:
                    idx = (focusables.index(self.focused_node) + 1) % len(focusables)
                    self.focused_node.focused = False
                else:
                    idx = 0
                self.focused_node = focusables[idx]
                self.focused_node.focused = True
                return True
        return False

    def handle_char(self, ch: str) -> bool:
        if self.focused_node is not None:
            return self.focused_node.on_char(ch)
        return False

    def blocks_gameplay_input(self) -> bool:
        if self.modal_open:
            return True
        if self.focused_node is not None and getattr(self.focused_node, "captures_text", False):
            return True
        return False

    def render_to_rgba(self, viewport_w: int, viewport_h: int) -> np.ndarray:
        scale = self.update_layout(viewport_w, viewport_h)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(viewport_w), int(viewport_h))
        ctx = cairo.Context(surf)
        for ch in sorted(self.root.children, key=lambda c: c.z_index):
            ch.draw(ctx, scale)
        if self.active_tooltip is not None and self.active_tooltip.visible:
            self.active_tooltip.layout(self.root.rect, scale)
            self.active_tooltip.draw(ctx, scale)
        return cairo_surface_to_rgba(surf)
