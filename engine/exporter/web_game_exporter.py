"""Zero-GPU Single-File 3D HTML5 WebGL2 Game Exporter (Gemini Canvas Ready)."""
from __future__ import annotations

import html
import json
from pathlib import Path

from .ir_codec import encode_vgame_bundle, load_game_ir

_RUNTIME_JS_PATH = Path(__file__).resolve().parent / "web_runtime" / "runtime.js"


def build_single_file_html(bundle: dict, runtime_mode: str = "inline") -> str:
    ir = bundle.get("ir", {})
    title = html.escape(str(ir.get("title", "Vibe Engine v7.0 WebGL2 Game")))
    runtime_js = _RUNTIME_JS_PATH.read_text(encoding="utf-8")
    bundle_json = json.dumps(bundle, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    rt_flag = "threejs-compat" if runtime_mode == "threejs" else "inline-webgl2"

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{title}</title>
<style>
  html, body {{ margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: #090D16; font-family: system-ui, -apple-system, "Microsoft YaHei", sans-serif; color: #F8FAFC; }}
  #gl-canvas {{ display: block; width: 100%; height: 100%; }}
  .hud-bar {{ position: fixed; top: 14px; left: 16px; right: 16px; display: flex; justify-content: space-between; align-items: center; pointer-events: none; z-index: 10; flex-wrap: wrap; gap: 8px; }}
  .hud-group {{ display: flex; gap: 8px; align-items: center; pointer-events: auto; flex-wrap: wrap; }}
  .card {{ background: rgba(12, 18, 30, 0.85); border: 1px solid rgba(245, 158, 11, 0.45); border-radius: 10px; padding: 8px 14px; backdrop-filter: blur(6px); }}
  .btn {{ cursor: pointer; background: rgba(20, 28, 45, 0.92); color: #F8FAFC; border: 1px solid rgba(148, 163, 184, 0.45); border-radius: 8px; padding: 7px 12px; font-weight: 600; transition: transform 0.12s, border-color 0.12s, box-shadow 0.12s; }}
  .btn:hover {{ transform: scale(1.03); border-color: #F59E0B; box-shadow: 0 0 12px rgba(245, 158, 11, 0.45); }}
  .btn:active {{ transform: scale(0.97); }}
  select {{ background: #0F172A; color: #F8FAFC; border: 1px solid #F59E0B; border-radius: 8px; padding: 7px 10px; font-weight: 600; }}
  #inspector {{ display: none; position: fixed; left: 16px; top: 74px; width: 340px; background: rgba(10, 15, 25, 0.92); border: 1px solid #38BDF8; border-radius: 10px; padding: 12px; z-index: 20; font-size: 13px; }}
  #dialogue-box {{ display: none; position: fixed; left: 50%; bottom: 24px; transform: translateX(-50%); width: min(680px, 86vw); background: rgba(10, 15, 25, 0.92); border: 1px solid rgba(245, 158, 11, 0.65); border-radius: 12px; padding: 14px 18px; z-index: 15; }}
  #wg-canvas {{ display: none; position: fixed; right: 16px; bottom: 16px; border: 1px solid rgba(56, 189, 248, 0.6); border-radius: 8px; z-index: 12; }}
  #touch-pad {{ position: fixed; left: 22px; bottom: 22px; width: 92px; height: 92px; border-radius: 50%; border: 2px dashed rgba(245, 158, 11, 0.4); background: rgba(15, 23, 42, 0.45); z-index: 10; }}
  #crosshair {{ position: fixed; left: 50%; top: 50%; width: 8px; height: 8px; margin: -4px 0 0 -4px; border-radius: 50%; border: 2px solid rgba(245, 158, 11, 0.85); pointer-events: none; }}
</style>
</head>
<body data-runtime="{rt_flag}">
<canvas id="gl-canvas"></canvas>
<div id="crosshair"></div>
<div class="hud-bar">
  <div class="hud-group card">
    <strong>{title}</strong>
    <span id="status-lbl" style="color:#FBBF24;font-size:13px;">WASD 移动 · 点击拾取/锁定 · E 点燃圣火 · F1-F5 切控制器 · F12 调试</span>
  </div>
  <div class="hud-group">
    <button id="btn-ignite" class="btn">点燃圣火 (E)</button>
    <select id="ctrl-select" title="控制器">
      <option value="FPS">FPS (F1)</option>
      <option value="TPS">TPS (F2)</option>
      <option value="RTS">RTS (F3)</option>
      <option value="2D">2D (F4)</option>
      <option value="FreeCam">FreeCam (F5)</option>
    </select>
    <select id="style-select" title="画面风格"></select>
    <label class="card" style="padding:4px 10px;font-size:12px;">光强 <input id="light-slider" type="range" min="0.2" max="2.5" step="0.1" value="1.0" style="width:70px;vertical-align:middle;" /></label>
    <button id="btn-shot" class="btn">截图</button>
    <button id="btn-json" class="btn">导出 JSON</button>
  </div>
</div>
<div id="inspector">
  <strong style="color:#38BDF8;">[F12 WebGL2 DevInspector]</strong>
  <div id="insp-info" style="margin-top:6px;"></div>
</div>
<div id="dialogue-box">
  <div style="display:flex;justify-content:space-between;align-items:center;">
    <strong id="dlg-speaker" style="color:#F59E0B;"></strong>
    <button id="dlg-close" class="btn" style="padding:3px 10px;font-size:12px;">继续</button>
  </div>
  <p id="dlg-text" style="margin:8px 0 0 0;font-size:14px;color:#E2E8F0;"></p>
</div>
<canvas id="wg-canvas" width="280" height="160"></canvas>
<div id="touch-pad" title="Touch Joystick"></div>
<script>window.__VIBE_GAME_BUNDLE__={bundle_json};</script>
<script>
{runtime_js}
</script>
</body>
</html>
"""


def export_web_game(
    game_path: str | Path,
    output_html: str | Path,
    runtime_mode: str = "inline",
) -> Path:
    """Export a .vgame.json or .vscene.json into a single zero-CDN HTML5 3D WebGL2 game."""
    game_ir = load_game_ir(game_path)
    bundle = encode_vgame_bundle(game_ir)
    html_text = build_single_file_html(bundle, runtime_mode=runtime_mode)
    out = Path(output_html)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_text, encoding="utf-8")
    return out
