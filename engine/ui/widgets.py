"""All 9 Core Interactive UI Widgets for Vibe Engine v7.0."""
from __future__ import annotations

import math
from typing import Any, Callable, List, Optional, Tuple
import cairo

from .layout import (
    Anchor,
    Panel,
    Rect,
    UINode,
    _hex_rgba01,
    _rounded_rect,
    blit_rgba_to_cairo,
    render_text_rgba,
)


class Label(UINode):
    """High-DPI PyCairo CJK/Latin text label with optional glow and stroke."""

    def __init__(
        self,
        text: str = "",
        font_size: int = 20,
        color: Tuple[int, int, int, int] = (248, 250, 252, 255),
        bold: bool = True,
        serif: bool = False,
        align: str = "left",  # left | center | right
        glow_color: Optional[Tuple[int, int, int, int]] = None,
        glow_radius: int = 0,
        stroke_color: Optional[Tuple[int, int, int, int]] = None,
        stroke_width: int = 0,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.text = text
        self.font_size = font_size
        self.color = color
        self.bold = bold
        self.serif = serif
        self.align = align
        self.glow_color = glow_color
        self.glow_radius = glow_radius
        self.stroke_color = stroke_color
        self.stroke_width = stroke_width

    def draw_self(self, ctx: cairo.Context, scale: float) -> None:
        if not self.text:
            return
        rgba = render_text_rgba(
            self.text,
            font_size=max(10, int(round(self.font_size * scale))),
            color=self.color,
            bold=self.bold,
            serif=self.serif,
            glow_color=self.glow_color,
            glow_radius=self.glow_radius,
            stroke_color=self.stroke_color,
            stroke_width=self.stroke_width,
            max_width=int(max(40, self.rect.w)),
        )
        th, tw = rgba.shape[:2]
        if self.align == "center":
            tx = self.rect.x + (self.rect.w - tw) * 0.5
        elif self.align == "right":
            tx = self.rect.x + self.rect.w - tw
        else:
            tx = self.rect.x
        ty = self.rect.y + (self.rect.h - th) * 0.5
        blit_rgba_to_cairo(ctx, rgba, tx, ty, alpha=self.opacity)


class Button(UINode):
    """4-state interactive Button (NORMAL, HOVER + glow + 1.03x, PRESSED 0.97x, DISABLED)."""

    def __init__(
        self,
        text: str = "Button",
        icon: str = "",
        on_click: Optional[Callable[[], Any]] = None,
        on_hover_sfx: Optional[Callable[[], Any]] = None,
        on_click_sfx: Optional[Callable[[], Any]] = None,
        disabled: bool = False,
        font_size: int = 18,
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("focusable", True)
        super().__init__(**kwargs)
        self.text = text
        self.icon = icon
        self.on_click = on_click
        self.on_hover_sfx = on_hover_sfx
        self.on_click_sfx = on_click_sfx
        self.disabled = disabled
        self.font_size = font_size
        self._was_hovered = False

    def _interactive(self) -> bool:
        return not self.disabled

    @property
    def state(self) -> str:
        if self.disabled:
            return "DISABLED"
        if self.pressed:
            return "PRESSED"
        if self.hovered or self.focused:
            return "HOVER"
        return "NORMAL"

    def on_mouse_move(self, x: float, y: float) -> Optional[UINode]:
        if not self.visible:
            return None
        inside = self.rect.contains(x, y)
        self.hovered = inside and not self.disabled
        if self.hovered and not self._was_hovered and self.on_hover_sfx:
            self.on_hover_sfx()
        self._was_hovered = self.hovered
        return self if self.hovered else None

    def on_mouse_button(self, x: float, y: float, button: int, pressed: bool) -> Optional[UINode]:
        if not self.visible or self.disabled or button != 0:
            return None
        inside = self.rect.contains(x, y)
        if pressed and inside:
            self.pressed = True
            return self
        if not pressed and self.pressed:
            self.pressed = False
            if inside:
                if self.on_click_sfx:
                    self.on_click_sfx()
                if self.on_click:
                    self.on_click()
            return self if inside else None
        return None

    def on_key(self, key: str, pressed: bool) -> bool:
        if pressed and self.focused and not self.disabled and key in ("ENTER", "SPACE"):
            if self.on_click:
                self.on_click()
            return True
        return False

    def draw_self(self, ctx: cairo.Context, scale: float) -> None:
        st = self.state
        s_mult = 1.03 if st == "HOVER" else (0.97 if st == "PRESSED" else 1.0)
        rw, rh = self.rect.w * s_mult, self.rect.h * s_mult
        rx = self.rect.x - (rw - self.rect.w) * 0.5
        ry = self.rect.y - (rh - self.rect.h) * 0.5

        ar, ag, ab, _ = _hex_rgba01(self.accent_hex, 1.0)
        if st == "DISABLED":
            bg = (0.12, 0.14, 0.18, 0.55)
            border = (0.28, 0.30, 0.36, 0.45)
            tcol = (130, 140, 155, 190)
        elif st == "HOVER":
            bg = (0.14, 0.18, 0.28, 0.94)
            border = (ar, ag, ab, 1.0)
            tcol = (255, 255, 255, 255)
        elif st == "PRESSED":
            bg = (ar * 0.35, ag * 0.35, ab * 0.35, 0.96)
            border = (ar, ag, ab, 1.0)
            tcol = (255, 248, 220, 255)
        else:
            bg = (0.08, 0.12, 0.20, 0.88)
            border = (0.42, 0.52, 0.68, 0.6)
            tcol = (241, 245, 249, 255)

        if st == "HOVER":
            _rounded_rect(ctx, rx - 3 * scale, ry - 3 * scale, rw + 6 * scale, rh + 6 * scale, 11.0 * scale)
            ctx.set_source_rgba(ar, ag, ab, 0.24)
            ctx.fill()

        _rounded_rect(ctx, rx, ry, rw, rh, 8.0 * scale)
        ctx.set_source_rgba(*bg)
        ctx.fill_preserve()
        ctx.set_source_rgba(*border)
        ctx.set_line_width((2.2 if st == "HOVER" else 1.4) * scale)
        ctx.stroke()

        caption = f"{self.icon} {self.text}".strip() if self.icon else self.text
        rgba = render_text_rgba(caption, font_size=max(10, int(round(self.font_size * scale))), color=tcol, bold=True)
        th, tw = rgba.shape[:2]
        blit_rgba_to_cairo(ctx, rgba, rx + (rw - tw) * 0.5, ry + (rh - th) * 0.5, alpha=self.opacity)


class Toggle(UINode):
    """Toggle / Checkbox switch."""

    def __init__(
        self,
        label: str = "Option",
        checked: bool = False,
        on_change: Optional[Callable[[bool], Any]] = None,
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("size", (220.0, 34.0))
        kwargs.setdefault("focusable", True)
        super().__init__(**kwargs)
        self.label = label
        self.checked = bool(checked)
        self.on_change = on_change

    def _interactive(self) -> bool:
        return True

    def on_mouse_button(self, x: float, y: float, button: int, pressed: bool) -> Optional[UINode]:
        if self.visible and button == 0 and pressed and self.rect.contains(x, y):
            self.checked = not self.checked
            if self.on_change:
                self.on_change(self.checked)
            return self
        return None

    def draw_self(self, ctx: cairo.Context, scale: float) -> None:
        box = min(22.0 * scale, self.rect.h - 4.0 * scale)
        bx = self.rect.x + 2.0 * scale
        by = self.rect.y + (self.rect.h - box) * 0.5
        ar, ag, ab, _ = _hex_rgba01(self.accent_hex, 1.0)
        _rounded_rect(ctx, bx, by, box, box, 4.0 * scale)
        ctx.set_source_rgba(*( (ar, ag, ab, 0.9) if self.checked else (0.12, 0.16, 0.24, 0.9) ))
        ctx.fill_preserve()
        ctx.set_source_rgba(0.65, 0.74, 0.88, 0.75)
        ctx.set_line_width(1.4 * scale)
        ctx.stroke()

        if self.checked:
            ctx.set_source_rgba(0.05, 0.08, 0.12, 1.0)
            ctx.set_line_width(2.4 * scale)
            ctx.move_to(bx + box * 0.22, by + box * 0.52)
            ctx.line_to(bx + box * 0.44, by + box * 0.74)
            ctx.line_to(bx + box * 0.80, by + box * 0.28)
            ctx.stroke()

        rgba = render_text_rgba(self.label, font_size=max(10, int(round(16 * scale))), color=(235, 240, 248, 255), bold=False)
        th, _ = rgba.shape[:2]
        blit_rgba_to_cairo(ctx, rgba, bx + box + 10 * scale, self.rect.y + (self.rect.h - th) * 0.5)


Checkbox = Toggle


class Slider(UINode):
    """Draggable range slider."""

    def __init__(
        self,
        label: str = "",
        min_val: float = 0.0,
        max_val: float = 1.0,
        value: float = 0.5,
        on_change: Optional[Callable[[float], Any]] = None,
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("size", (240.0, 36.0))
        kwargs.setdefault("focusable", True)
        super().__init__(**kwargs)
        self.label = label
        self.min_val = float(min_val)
        self.max_val = float(max_val)
        self.value = max(self.min_val, min(self.max_val, float(value)))
        self.on_change = on_change
        self._dragging = False

    def _interactive(self) -> bool:
        return True

    def _set_from_x(self, x: float) -> None:
        t = max(0.0, min(1.0, (x - self.rect.x) / max(1.0, self.rect.w)))
        new_val = self.min_val + t * (self.max_val - self.min_val)
        if abs(new_val - self.value) > 1e-6:
            self.value = new_val
            if self.on_change:
                self.on_change(self.value)

    def on_mouse_move(self, x: float, y: float) -> Optional[UINode]:
        if self._dragging:
            self._set_from_x(x)
            return self
        return super().on_mouse_move(x, y)

    def on_mouse_button(self, x: float, y: float, button: int, pressed: bool) -> Optional[UINode]:
        if not self.visible or button != 0:
            return None
        if pressed and self.rect.contains(x, y):
            self._dragging = True
            self._set_from_x(x)
            return self
        if not pressed and self._dragging:
            self._dragging = False
            return self
        return None

    def draw_self(self, ctx: cairo.Context, scale: float) -> None:
        t = (self.value - self.min_val) / max(1e-6, self.max_val - self.min_val)
        ar, ag, ab, _ = _hex_rgba01(self.accent_hex, 1.0)
        ty = self.rect.y + self.rect.h * 0.65
        th = 6.0 * scale
        _rounded_rect(ctx, self.rect.x, ty - th * 0.5, self.rect.w, th, 3.0 * scale)
        ctx.set_source_rgba(0.20, 0.26, 0.36, 0.9)
        ctx.fill()

        _rounded_rect(ctx, self.rect.x, ty - th * 0.5, max(2.0, self.rect.w * t), th, 3.0 * scale)
        ctx.set_source_rgba(ar, ag, ab, 0.95)
        ctx.fill()

        kx = self.rect.x + self.rect.w * t
        ctx.arc(kx, ty, 8.0 * scale, 0, math.tau)
        ctx.set_source_rgba(0.98, 0.99, 1.0, 1.0)
        ctx.fill_preserve()
        ctx.set_source_rgba(ar, ag, ab, 1.0)
        ctx.set_line_width(2.0 * scale)
        ctx.stroke()

        if self.label:
            txt = f"{self.label}: {self.value:.2f}"
            rgba = render_text_rgba(txt, font_size=max(10, int(round(13 * scale))), color=(215, 224, 238, 255), bold=False)
            blit_rgba_to_cairo(ctx, rgba, self.rect.x, self.rect.y)


class ProgressBar(UINode):
    """Horizontal or circular progress / health / beat bar."""

    def __init__(
        self,
        value: float = 0.75,
        circular: bool = False,
        bar_color: Optional[Tuple[float, float, float, float]] = None,
        label: str = "",
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("size", (220.0, 20.0))
        super().__init__(**kwargs)
        self.value = max(0.0, min(1.0, float(value)))
        self.circular = circular
        self.bar_color = bar_color
        self.label = label

    def draw_self(self, ctx: cairo.Context, scale: float) -> None:
        col = self.bar_color or _hex_rgba01(self.accent_hex, 0.95)
        if self.circular:
            r = min(self.rect.w, self.rect.h) * 0.42
            cx, cy = self.rect.x + self.rect.w * 0.5, self.rect.y + self.rect.h * 0.5
            ctx.set_line_width(6.0 * scale)
            ctx.set_source_rgba(0.18, 0.24, 0.34, 0.8)
            ctx.arc(cx, cy, r, 0, math.tau)
            ctx.stroke()
            ctx.set_source_rgba(*col)
            ctx.arc(cx, cy, r, -math.pi * 0.5, -math.pi * 0.5 + math.tau * self.value)
            ctx.stroke()
            return

        _rounded_rect(ctx, self.rect.x, self.rect.y, self.rect.w, self.rect.h, 5.0 * scale)
        ctx.set_source_rgba(0.10, 0.14, 0.22, 0.88)
        ctx.fill()
        if self.value > 0.005:
            _rounded_rect(ctx, self.rect.x, self.rect.y, self.rect.w * self.value, self.rect.h, 5.0 * scale)
            ctx.set_source_rgba(*col)
            ctx.fill()
        if self.label:
            rgba = render_text_rgba(self.label, font_size=max(9, int(round(12 * scale))), color=(248, 250, 252, 255))
            th, tw = rgba.shape[:2]
            blit_rgba_to_cairo(ctx, rgba, self.rect.x + (self.rect.w - tw) * 0.5, self.rect.y + (self.rect.h - th) * 0.5)


class TextInput(UINode):
    """Single-line text input box with cursor, backspace, and submit callback."""

    captures_text = True

    def __init__(
        self,
        text: str = "",
        placeholder: str = "输入文本...",
        on_submit: Optional[Callable[[str], Any]] = None,
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("size", (240.0, 38.0))
        kwargs.setdefault("focusable", True)
        super().__init__(**kwargs)
        self.text = text
        self.placeholder = placeholder
        self.on_submit = on_submit

    def _interactive(self) -> bool:
        return True

    def on_mouse_button(self, x: float, y: float, button: int, pressed: bool) -> Optional[UINode]:
        if self.visible and button == 0 and pressed and self.rect.contains(x, y):
            return self
        return None

    def on_key(self, key: str, pressed: bool) -> bool:
        if not pressed or not self.focused:
            return False
        if key == "BACKSPACE":
            self.text = self.text[:-1]
            return True
        if key == "ENTER":
            if self.on_submit:
                self.on_submit(self.text)
            return True
        return False

    def on_char(self, ch: str) -> bool:
        if not self.focused or ord(ch) < 32:
            return False
        self.text += ch
        return True

    def draw_self(self, ctx: cairo.Context, scale: float) -> None:
        ar, ag, ab, _ = _hex_rgba01(self.accent_hex, 1.0)
        _rounded_rect(ctx, self.rect.x, self.rect.y, self.rect.w, self.rect.h, 6.0 * scale)
        ctx.set_source_rgba(0.06, 0.09, 0.14, 0.94)
        ctx.fill_preserve()
        ctx.set_source_rgba(*( (ar, ag, ab, 1.0) if self.focused else (0.38, 0.46, 0.60, 0.75) ))
        ctx.set_line_width(1.6 * scale)
        ctx.stroke()

        disp = self.text if self.text else self.placeholder
        if self.focused:
            disp = f"{self.text}|"
        col = (248, 250, 252, 255) if self.text or self.focused else (140, 155, 175, 220)
        rgba = render_text_rgba(disp, font_size=max(10, int(round(15 * scale))), color=col, bold=False, max_width=int(self.rect.w - 14))
        th, _ = rgba.shape[:2]
        blit_rgba_to_cairo(ctx, rgba, self.rect.x + 10 * scale, self.rect.y + (self.rect.h - th) * 0.5)


class Dropdown(UINode):
    """Expandable option selector (e.g. switching Style SDK presets in real time)."""

    def __init__(
        self,
        options: List[str],
        selected_index: int = 0,
        on_change: Optional[Callable[[str], Any]] = None,
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("size", (220.0, 38.0))
        kwargs.setdefault("focusable", True)
        kwargs.setdefault("z_index", 50)
        super().__init__(**kwargs)
        self.options = list(options)
        self.selected_index = max(0, min(len(self.options) - 1, selected_index)) if self.options else 0
        self.on_change = on_change
        self.expanded = False

    def _interactive(self) -> bool:
        return True

    @property
    def selected_value(self) -> str:
        return self.options[self.selected_index] if self.options else ""

    def select(self, index_or_value: int | str) -> None:
        if isinstance(index_or_value, str):
            if index_or_value in self.options:
                self.selected_index = self.options.index(index_or_value)
        else:
            self.selected_index = max(0, min(len(self.options) - 1, int(index_or_value)))
        if self.on_change and self.options:
            self.on_change(self.selected_value)

    def on_mouse_button(self, x: float, y: float, button: int, pressed: bool) -> Optional[UINode]:
        if not self.visible or button != 0 or not pressed:
            return None
        if self.rect.contains(x, y):
            self.expanded = not self.expanded
            return self
        if self.expanded:
            item_h = self.rect.h
            for idx, _ in enumerate(self.options):
                ir = Rect(self.rect.x, self.rect.y + (idx + 1) * item_h, self.rect.w, item_h)
                if ir.contains(x, y):
                    self.expanded = False
                    self.select(idx)
                    return self
            self.expanded = False
        return None

    def draw_self(self, ctx: cairo.Context, scale: float) -> None:
        ar, ag, ab, _ = _hex_rgba01(self.accent_hex, 1.0)
        _rounded_rect(ctx, self.rect.x, self.rect.y, self.rect.w, self.rect.h, 6.0 * scale)
        ctx.set_source_rgba(0.08, 0.12, 0.20, 0.94)
        ctx.fill_preserve()
        ctx.set_source_rgba(ar, ag, ab, 0.85)
        ctx.set_line_width(1.5 * scale)
        ctx.stroke()

        txt = self.selected_value
        rgba = render_text_rgba(txt, font_size=max(10, int(round(14 * scale))), color=(248, 250, 252, 255), bold=True, max_width=int(self.rect.w - 30 * scale))
        th, _ = rgba.shape[:2]
        blit_rgba_to_cairo(ctx, rgba, self.rect.x + 10 * scale, self.rect.y + (self.rect.h - th) * 0.5)
        # Draw crisp vector chevron arrow on the right
        ax = self.rect.x + self.rect.w - 16 * scale
        ay = self.rect.y + self.rect.h * 0.5
        ctx.set_source_rgba(ar, ag, ab, 0.95)
        ctx.move_to(ax - 5 * scale, ay - 3 * scale)
        ctx.line_to(ax + 5 * scale, ay - 3 * scale)
        ctx.line_to(ax, ay + 4 * scale)
        ctx.close_path()
        ctx.fill()

        if self.expanded:
            for idx, opt in enumerate(self.options):
                iy = self.rect.y + (idx + 1) * self.rect.h
                _rounded_rect(ctx, self.rect.x, iy, self.rect.w, self.rect.h, 4.0 * scale)
                ctx.set_source_rgba(*( (0.16, 0.24, 0.38, 0.98) if idx == self.selected_index else (0.07, 0.10, 0.17, 0.96) ))
                ctx.fill_preserve()
                ctx.set_source_rgba(0.38, 0.48, 0.65, 0.65)
                ctx.stroke()
                orgba = render_text_rgba(opt, font_size=max(10, int(round(14 * scale))), color=(235, 242, 252, 255), bold=False, max_width=int(self.rect.w - 14))
                oth, _ = orgba.shape[:2]
                blit_rgba_to_cairo(ctx, orgba, self.rect.x + 10 * scale, iy + (self.rect.h - oth) * 0.5)


class ModalDialog(Panel):
    """Centered modal popup blocking underlying gameplay input."""

    def __init__(
        self,
        title: str = "提示",
        message: str = "",
        buttons: Optional[List[Tuple[str, Callable[[], Any]]]] = None,
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("anchor", Anchor.CENTER)
        kwargs.setdefault("size", (460.0, 240.0))
        kwargs.setdefault("z_index", 90)
        super().__init__(**kwargs)
        self.title_lbl = Label(text=title, font_size=22, anchor=Anchor.TOP_CENTER, offset=(0, 12), size=(420, 32), align="center")
        self.msg_lbl = Label(text=message, font_size=16, bold=False, anchor=Anchor.CENTER, offset=(0, -8), size=(420, 64), align="center")
        self.add_child(self.title_lbl)
        self.add_child(self.msg_lbl)
        for idx, (lbl, cb) in enumerate(buttons or [("确定", lambda: None)]):
            ox = (idx - 0.5 * ((len(buttons or [1])) - 1)) * 150.0
            self.add_child(Button(text=lbl, on_click=cb, anchor=Anchor.BOTTOM_CENTER, offset=(ox, -16), size=(130, 38)))


class DialogueBox(Panel):
    """RPG/Story dialogue box with typewriter reveal & branching choice buttons."""

    def __init__(
        self,
        speaker: str = "祭司",
        full_text: str = "",
        chars_per_sec: float = 28.0,
        choices: Optional[List[Tuple[str, Callable[[], Any]]]] = None,
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("anchor", Anchor.BOTTOM_CENTER)
        kwargs.setdefault("offset", (0.0, -28.0))
        kwargs.setdefault("size", (780.0, 175.0))
        kwargs.setdefault("z_index", 75)
        super().__init__(**kwargs)
        self.speaker = speaker
        self.full_text = full_text
        self.chars_per_sec = chars_per_sec
        self.revealed_chars: float = 0.0
        self.speaker_lbl = Label(text=speaker, font_size=18, color=(245, 158, 11, 255), anchor=Anchor.TOP_LEFT, offset=(16, 10), size=(260, 28))
        self.body_lbl = Label(text="", font_size=16, bold=False, anchor=Anchor.TOP_LEFT, offset=(16, 42), size=(740, 64))
        self.add_child(self.speaker_lbl)
        self.add_child(self.body_lbl)
        for idx, (lbl, cb) in enumerate(choices or []):
            self.add_child(Button(text=lbl, on_click=cb, anchor=Anchor.BOTTOM_RIGHT, offset=(-16 - idx * 160, -12), size=(145, 34), font_size=14))

    def set_dialogue(self, speaker: str, text: str) -> None:
        self.speaker = speaker
        self.speaker_lbl.text = speaker
        self.full_text = text
        self.revealed_chars = 0.0
        self.body_lbl.text = ""

    def step(self, dt: float) -> None:
        if self.revealed_chars < len(self.full_text):
            self.revealed_chars = min(float(len(self.full_text)), self.revealed_chars + self.chars_per_sec * dt)
        self.body_lbl.text = self.full_text[: int(self.revealed_chars)]


class Tooltip(Panel):
    """Auto-clamped floating tooltip near cursor."""

    def __init__(self, text: str = "", **kwargs: Any) -> None:
        kwargs.setdefault("size", (220.0, 38.0))
        kwargs.setdefault("z_index", 100)
        kwargs.setdefault("visible", False)
        super().__init__(**kwargs)
        self.lbl = Label(text=text, font_size=14, bold=False, anchor=Anchor.STRETCH, align="center")
        self.add_child(self.lbl)

    def show_at(self, text: str, x: float, y: float, viewport_w: int, viewport_h: int) -> None:
        self.lbl.text = text
        self.visible = True
        tx = min(float(viewport_w) - self.size[0] - 8.0, max(8.0, x + 14.0))
        ty = min(float(viewport_h) - self.size[1] - 8.0, max(8.0, y + 18.0))
        self.offset = (tx, ty)
