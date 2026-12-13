"""Dual-Mode HUD Bridge: VideoBeatHUD (v6.3 pixel-faithful) + GameHUD."""
from __future__ import annotations

import math
from typing import Any, Callable, Dict, List, Optional, Tuple
import cairo
import numpy as np

from engine.render.material import STYLE_PRESET_ORDER
from engine.render.vector_bridge_pass import cairo_surface_to_rgba
from .layout import Anchor, HBoxLayout, Panel, Rect, UICanvas, VBoxLayout, _hex_rgba01, blit_rgba_to_cairo, render_text_rgba
from .widgets import Button, Dropdown, Label, ProgressBar


class VideoBeatHUD:
    """
    100% faithful v6.3 cinematic beat-sync HUD:
      - Top 145px gradient scrim, left-aligned 40px headline + 21px subline
      - Top-right beat orb & scene counter (e.g. 01 / 12)
      - Bottom 96px gradient scrim, bottom-left beat dots & bottom-right #highlight
    """

    def render_to_rgba(
        self,
        width: int,
        height: int,
        scene: Dict[str, Any],
        scene_idx: int,
        total_scenes: int,
        beat_idx: int,
        total_beats: int,
        impact: float = 0.0,
        style_profile: Optional[Dict[str, Any]] = None,
    ) -> np.ndarray:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(width), int(height))
        ctx = cairo.Context(surf)
        prof = style_profile or {}
        sr, sg, sb = prof.get("scrim_rgb", (0.035, 0.051, 0.086))
        sa = float(prof.get("scrim_alpha", 0.88))
        accent_hex = scene.get("accent") or prof.get("default_accent", "#F59E0B")
        ar, ag, ab, _ = _hex_rgba01(accent_hex, 1.0)
        accent_255 = (int(ar * 255), int(ag * 255), int(ab * 255), 255)

        scale_y = height / 720.0
        top_h = 145.0 * scale_y
        bot_h = 96.0 * scale_y

        top_scrim = cairo.LinearGradient(0, 0, 0, top_h)
        top_scrim.add_color_stop_rgba(0.0, sr, sg, sb, sa)
        top_scrim.add_color_stop_rgba(1.0, sr, sg, sb, 0.0)
        ctx.set_source(top_scrim)
        ctx.rectangle(0, 0, width, top_h)
        ctx.fill()

        bot_scrim = cairo.LinearGradient(0, height - bot_h, 0, height)
        bot_scrim.add_color_stop_rgba(0.0, sr, sg, sb, 0.0)
        bot_scrim.add_color_stop_rgba(1.0, sr, sg, sb, min(0.95, sa + 0.02))
        ctx.set_source(bot_scrim)
        ctx.rectangle(0, height - bot_h, width, bot_h)
        ctx.fill()

        sx = 56.0 * (width / 1280.0)
        act_text = scene.get("act", "")
        if act_text:
            act_img = render_text_rgba(act_text, font_size=max(12, int(15 * scale_y)), color=(accent_255[0], accent_255[1], accent_255[2], 220), bold=False)
            blit_rgba_to_cairo(ctx, act_img, sx, 16.0 * scale_y)

        headline = scene.get("headline", "")
        if headline:
            hl_img = render_text_rgba(
                headline,
                font_size=max(18, int(40 * scale_y)),
                color=tuple(prof.get("headline_rgba255", (248, 250, 252, 255))),  # type: ignore[arg-type]
                bold=True,
                serif=True,
                glow_color=(accent_255[0], accent_255[1], accent_255[2], 120),
                glow_radius=6,
                max_width=int(width * 0.72),
            )
            blit_rgba_to_cairo(ctx, hl_img, sx, 40.0 * scale_y)

        subline = scene.get("subline", "")
        if subline:
            sl_img = render_text_rgba(
                subline,
                font_size=max(12, int(21 * scale_y)),
                color=tuple(prof.get("subline_rgba255", (203, 213, 225, 240))),  # type: ignore[arg-type]
                bold=False,
                max_width=int(width * 0.76),
            )
            blit_rgba_to_cairo(ctx, sl_img, sx, 94.0 * scale_y)

        # Top-right beat orb & scene counter
        orb_r = 7.0 * scale_y * (1.0 + impact * 0.65)
        ctx.set_source_rgba(ar, ag, ab, 0.95)
        ctx.arc(width - 152.0 * (width / 1280.0), 54.0 * scale_y, orb_r, 0, math.tau)
        ctx.fill()

        cnt_img = render_text_rgba(
            f"{scene_idx + 1:02d} / {max(1, total_scenes):02d}",
            font_size=max(12, int(20 * scale_y)),
            color=tuple(prof.get("counter_rgba255", (148, 163, 184, 255))),  # type: ignore[arg-type]
            bold=True,
        )
        blit_rgba_to_cairo(ctx, cnt_img, width - 56.0 * (width / 1280.0) - cnt_img.shape[1], 42.0 * scale_y)

        # Bottom beat dots
        dx = sx
        for bi in range(max(1, total_beats)):
            bw = (26.0 if bi == beat_idx else 10.0) * scale_y
            if bi <= beat_idx:
                ctx.set_source_rgba(ar, ag, ab, 0.95)
            else:
                ctx.set_source_rgba(1.0, 1.0, 1.0, 0.18)
            ctx.rectangle(dx, height - 46.0 * scale_y, bw, 7.0 * scale_y)
            ctx.fill()
            dx += bw + 7.0 * scale_y

        hl_tag = scene.get("highlight", "")
        if hl_tag:
            tag_img = render_text_rgba(f"#{hl_tag}", font_size=max(12, int(22 * scale_y)), color=accent_255, bold=True)
            blit_rgba_to_cairo(ctx, tag_img, width - sx - tag_img.shape[1], height - 56.0 * scale_y)

        return cairo_surface_to_rgba(surf)


class GameHUD:
    """Interactive Game HUD with status bars, quick-action buttons, style dropdown, and menus."""

    def __init__(
        self,
        on_style_change: Optional[Callable[[str], Any]] = None,
        on_switch_camera: Optional[Callable[[], Any]] = None,
        on_toggle_record: Optional[Callable[[], Any]] = None,
        on_start_game: Optional[Callable[[], Any]] = None,
        on_play_video: Optional[Callable[[], Any]] = None,
        on_quit: Optional[Callable[[], Any]] = None,
    ) -> None:
        self.canvas = UICanvas()
        self.health_bar = ProgressBar(value=1.0, bar_color=(0.90, 0.24, 0.24, 0.95), label="HP 100/100", anchor=Anchor.TOP_LEFT, offset=(24, 20), size=(220, 22))
        self.energy_bar = ProgressBar(value=0.85, bar_color=(0.22, 0.74, 0.97, 0.95), label="圣火能量 85%", anchor=Anchor.TOP_LEFT, offset=(24, 48), size=(220, 16))
        self.prompt_lbl = Label(text="", font_size=18, color=(253, 224, 71, 255), anchor=Anchor.BOTTOM_CENTER, offset=(0, -90), size=(420, 36), align="center", visible=False)

        self.style_dropdown = Dropdown(options=list(STYLE_PRESET_ORDER), selected_index=0, on_change=on_style_change, anchor=Anchor.TOP_RIGHT, offset=(-24, 18), size=(210, 36))
        self.btn_cam = Button(text="切换视角", on_click=on_switch_camera, anchor=Anchor.TOP_RIGHT, offset=(-244, 18), size=(110, 36), font_size=14)
        self.btn_rec = Button(text="录制视频", on_click=on_toggle_record, anchor=Anchor.TOP_RIGHT, offset=(-364, 18), size=(110, 36), font_size=14)

        self.canvas.add(self.health_bar)
        self.canvas.add(self.energy_bar)
        self.canvas.add(self.prompt_lbl)
        self.canvas.add(self.btn_rec)
        self.canvas.add(self.btn_cam)
        self.canvas.add(self.style_dropdown)

        # Optional Main Menu overlay
        self.main_menu = Panel(anchor=Anchor.CENTER, size=(340, 300), z_index=80, visible=False)
        menu_box = VBoxLayout(spacing=14, anchor=Anchor.STRETCH, padding=(24, 24, 24, 24))
        menu_box.add_child(Label(text="Vibe Engine v7.0", font_size=24, align="center", size=(280, 36)))
        menu_box.add_child(Button(text="开始游戏", on_click=on_start_game, size=(280, 44)))
        menu_box.add_child(Button(text="播放节拍影片", on_click=on_play_video, size=(280, 44)))
        menu_box.add_child(Button(text="退出", on_click=on_quit, size=(280, 44)))
        self.main_menu.add_child(menu_box)
        self.canvas.add(self.main_menu)

        # Optional ESC Pause Menu
        self.pause_menu = Panel(anchor=Anchor.CENTER, size=(300, 220), z_index=85, visible=False)
        pbox = VBoxLayout(spacing=12, anchor=Anchor.STRETCH, padding=(20, 20, 20, 20))
        pbox.add_child(Label(text="游戏暂停", font_size=22, align="center", size=(250, 32)))
        pbox.add_child(Button(text="继续游戏", on_click=lambda: self.set_paused(False), size=(250, 42)))
        pbox.add_child(Button(text="退出", on_click=on_quit, size=(250, 42)))
        self.pause_menu.add_child(pbox)
        self.canvas.add(self.pause_menu)

    def set_interact_prompt(self, text: str) -> None:
        self.prompt_lbl.text = text
        self.prompt_lbl.visible = bool(text)

    def set_main_menu_visible(self, visible: bool) -> None:
        self.main_menu.visible = visible
        self.canvas.modal_open = visible or self.pause_menu.visible

    def set_paused(self, paused: bool) -> None:
        self.pause_menu.visible = paused
        self.canvas.modal_open = paused or self.main_menu.visible


class HUDManager:
    """Bridges VideoBeatHUD and GameHUD with optional dual-mode cinema overlay."""

    def __init__(self, game_hud: Optional[GameHUD] = None) -> None:
        self.video_hud = VideoBeatHUD()
        self.game_hud = game_hud or GameHUD()
        self.cinema_overlay_in_game: bool = False

    def render_rgba(
        self,
        width: int,
        height: int,
        mode: str = "game",  # game | video | dual
        scene: Optional[Dict[str, Any]] = None,
        scene_idx: int = 0,
        total_scenes: int = 1,
        beat_idx: int = 0,
        total_beats: int = 8,
        impact: float = 0.0,
        style_profile: Optional[Dict[str, Any]] = None,
    ) -> np.ndarray:
        if mode == "video":
            return self.video_hud.render_to_rgba(
                width, height, scene or {}, scene_idx, total_scenes, beat_idx, total_beats, impact, style_profile
            )
        ui_rgba = self.game_hud.canvas.render_to_rgba(width, height)
        if mode == "dual" or self.cinema_overlay_in_game:
            vid_rgba = self.video_hud.render_to_rgba(
                width, height, scene or {}, scene_idx, total_scenes, beat_idx, total_beats, impact, style_profile
            )
            # Alpha-composite GameHUD over VideoBeatHUD
            a = ui_rgba[:, :, 3:4].astype(np.float32) / 255.0
            out = vid_rgba.astype(np.float32) * (1.0 - a) + ui_rgba.astype(np.float32) * a
            out[:, :, 3] = np.clip(vid_rgba[:, :, 3].astype(np.float32) + ui_rgba[:, :, 3].astype(np.float32) * (1.0 - vid_rgba[:, :, 3].astype(np.float32) / 255.0), 0, 255)
            return np.clip(out, 0, 255).astype(np.uint8)
        return ui_rgba
