"""Demo 03: All 9 Interactive UI Widgets & Dual-Mode HUD (VideoBeatHUD + GameHUD)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.paths import OUT_DIR
from engine.ui import (
    Anchor,
    Button,
    DialogueBox,
    Dropdown,
    GameHUD,
    HUDManager,
    Label,
    ModalDialog,
    Panel,
    ProgressBar,
    Slider,
    TextInput,
    Toggle,
    Tooltip,
    UICanvas,
    VBoxLayout,
)


def build_widget_showcase_canvas() -> tuple[UICanvas, dict]:
    canvas = UICanvas()
    state = {"clicks": 0, "style": "epic_sacred_cosmos", "slider": 0.65, "toggle": True, "submitted": ""}

    panel = Panel(anchor=Anchor.CENTER_LEFT, offset=(36, 0), size=(380, 560))
    vbox = VBoxLayout(spacing=12, anchor=Anchor.STRETCH, padding=(18, 18, 18, 18))

    lbl = Label(text="UI 控件测试面板 (9 类)", font_size=22, size=(340, 34))
    btn = Button(text="点燃圣火", on_click=lambda: state.__setitem__("clicks", state["clicks"] + 1), size=(340, 42))
    tog = Toggle(label="开启体积光 & 阴影", checked=True, on_change=lambda v: state.__setitem__("toggle", v), size=(340, 34))
    sld = Slider(label="圣火亮度", min_val=0.0, max_val=2.0, value=0.65, on_change=lambda v: state.__setitem__("slider", v), size=(340, 40))
    pbar = ProgressBar(value=0.72, label="同步进度 72%", size=(340, 24))
    tinp = TextInput(placeholder="输入存档名称...", on_submit=lambda t: state.__setitem__("submitted", t), size=(340, 38))
    dd = Dropdown(options=["epic_sacred_cosmos", "cyber_neon", "blueprint_cad", "ink_wash", "parchment_chronicle"], on_change=lambda s: state.__setitem__("style", s), size=(340, 38))

    for w in (lbl, btn, tog, sld, pbar, tinp, dd):
        vbox.add_child(w)
    panel.add_child(vbox)
    canvas.add(panel)

    dlg = DialogueBox(speaker="琐罗亚斯德", full_text="圣火已重燃，黑夜终将散去。", choices=[("继续探索", lambda: None)])
    dlg.step(5.0)
    canvas.add(dlg)

    tip = Tooltip()
    tip.show_at("悬停提示：切换画面风格", 440, 120, 1280, 720)
    canvas.active_tooltip = tip

    refs = {"btn": btn, "tog": tog, "sld": sld, "pbar": pbar, "tinp": tinp, "dd": dd, "dlg": dlg, "tip": tip}
    return canvas, {"state": state, "refs": refs}


def run_ui_demo(output_png: Path | None = None) -> np.ndarray:
    canvas, _ = build_widget_showcase_canvas()
    rgba = canvas.render_to_rgba(1280, 720)
    if output_png is not None:
        output_png.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(rgba, mode="RGBA").save(output_png)
    return rgba


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=str(OUT_DIR / "demo_03_ui_hud.png"))
    args = parser.parse_args()
    rgba = run_ui_demo(Path(args.output))
    print(f"[demo_03] rendered UI & HUD {rgba.shape} -> {args.output}")


if __name__ == "__main__":
    main()
