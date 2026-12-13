#!/usr/bin/env python3
"""
Parallel PyCairo + FFmpeg Beat-Synced Video Renderer for Vibe Beat Sync Starter (v6.3 Style SDK).
Reads src/generated/timeline.json (produced by scripts/build_beats.py) and
renders all scenes with transitions, camera choreography, beat-synced MG, and pluggable visual styles.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import cairo

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from mg_toolkit import (
    W, H, CX, CY, clamp, lerp, hex_to_rgb, hex_to_rgba255,
    draw_ambient_stars, draw_text_centered, apply_camera,
    apply_transition_overlay, FONT_SANS_BOLD, FONT_SANS_REG, FONT_SERIF_BOLD
)
try:
    from scenes_act1_3 import ACT1_3_SCENES
    from scenes_act4_6 import ACT4_6_SCENES
    ALL_SCENES = {**ACT1_3_SCENES, **ACT4_6_SCENES}
except ImportError:
    ALL_SCENES = {}

from wargame import render_wargame_board
from pointcloud import render_pointcloud_scene
from voxel import render_voxel_scene
from motion.spec import validate_script_spec
from styles import get_style, list_styles

PROJ_ROOT = SCRIPT_DIR.parent


def get_beat_state(local_frame: int, local_beat_frames: list, dur_frames: int):
    beat_idx = 0
    n = len(local_beat_frames)
    for i in range(n):
        if local_frame >= local_beat_frames[i]:
            beat_idx = i
        else:
            break
    last_bf = local_beat_frames[beat_idx] if n > 0 else 0
    next_bf = local_beat_frames[beat_idx + 1] if (beat_idx + 1 < n) else dur_frames
    frames_since = max(0, local_frame - last_bf)
    impact = math.exp(-frames_since * 0.28)
    beat_span = max(1, next_bf - last_bf)
    frac = clamp(frames_since / beat_span)
    beat_f = (beat_idx + 1.0) + frac  # 1-indexed continuous beat
    return beat_idx, beat_f, impact


def draw_kinetic_cosmos_layer(ctx: cairo.Context, t_sec: float, impact: float, beat_idx: int, rgb):
    """Serene, sacred slow-drifting astrolabe, gentle breathing halo, and floating alchemical dust."""
    ctx.save()
    soft_imp = impact * 0.45
    # Slow, dignified counter-rotating astrolabe compass rings
    for r, spd, alpha_r, dash in ((285.0, 0.055, 0.075, [8.0, 12.0]), (390.0, -0.038, 0.055, [4.0, 16.0])):
        ctx.save()
        ctx.translate(CX, CY + 20)
        ctx.rotate(t_sec * spd)
        ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], alpha_r + soft_imp * 0.04)
        ctx.set_line_width(1.1)
        ctx.set_dash(dash)
        ctx.arc(0, 0, r + soft_imp * 4.0, 0, math.tau)
        ctx.stroke()
        ctx.set_dash([])
        for k in range(12):
            ang = k * (math.tau / 12.0)
            ctx.move_to(math.cos(ang) * (r - 5), math.sin(ang) * (r - 5))
            ctx.line_to(math.cos(ang) * (r + 5), math.sin(ang) * (r + 5))
        ctx.stroke()
        ctx.restore()

    # Gentle slow breathing wave only on strong downbeats (every 2 beats)
    if beat_idx % 2 == 0:
        wave_u = clamp(1.0 - impact)
        wave_r = 90.0 + wave_u * 260.0
        wave_a = (1.0 - wave_u) * 0.12
        if wave_a > 0.008:
            ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], wave_a)
            ctx.set_line_width(1.4)
            ctx.arc(CX, CY + 20, wave_r, 0, math.tau)
            ctx.stroke()

    # 16 slow, contemplative rising luminous dust motes
    for i in range(16):
        phase = (t_sec * (0.065 + (i % 5) * 0.015) + i * 0.173) % 1.0
        mx = ((i * 173.7 + math.sin(t_sec * 0.45 + i) * 24.0) % (W - 80)) + 40
        my = lerp(H - 55, 95, phase)
        ma = math.sin(phase * math.pi) * (0.24 + soft_imp * 0.16)
        mr = 1.5 + (i % 3) * 0.8 + soft_imp * 0.6
        ctx.set_source_rgba(lerp(1.0, rgb[0], 0.5), lerp(0.95, rgb[1], 0.5), lerp(0.75, rgb[2], 0.5), ma)
        ctx.arc(mx, my, mr, 0, math.tau)
        ctx.fill()
    ctx.restore()


def render_frame(
    ctx: cairo.Context,
    scene: dict,
    scene_idx: int,
    total_scenes: int,
    local_frame: int,
    fps: int,
    default_style: str | None = None,
):
    dur = int(scene["durationInFrames"])
    local_beats = scene["localBeatFrames"]
    beat_idx, beat_f, impact = get_beat_state(local_frame, local_beats, dur)
    progress = local_frame / max(1, dur - 1)
    t_sec = local_frame / float(fps)

    # Resolve pluggable visual style (per-scene > CLI/meta default > epic_sacred_cosmos)
    style_plugin = get_style(scene.get("style") or default_style)
    prof = style_plugin.profile

    accent_hex = scene.get("accent") or prof.default_accent
    rgb = hex_to_rgb(accent_hex)
    rgba255 = hex_to_rgba255(accent_hex, 255)

    # 1. Style-driven background + beat-pulsing radial aura + stars
    style_plugin.paint_background(ctx, W, H, rgb, impact, t_sec)
    if prof.star_count > 0:
        draw_ambient_stars(ctx, t_sec * 0.60 + scene_idx * 3.1, rgb, count=prof.star_count)
    if scene.get("visual_type") not in ("wargame_map", "point_cloud", "voxel_3d"):
        draw_kinetic_cosmos_layer(ctx, t_sec, impact, beat_idx, rgb)

    # 2. World layer with 【镜头】 camera choreography + 【逐拍动效】
    ctx.save()
    if scene.get("visual_type") not in ("wargame_map", "point_cloud", "voxel_3d"):
        apply_camera(ctx, scene.get("camera", ""), progress, t_sec * 0.5, impact * 0.35, beat_idx)
    sc_num = int(scene.get("sceneNum", scene_idx + 1))
    orig_beats = int(scene.get("origBeats", scene.get("beats", 8)))
    is_wg = (scene.get("visual_type") in ("wargame_map", "point_cloud", "voxel_3d"))
    if is_wg:
        eff_beat_f = beat_f
    elif sc_num == total_scenes:
        dur_sec = dur / float(fps)
        if t_sec < 4.75:
            eff_beat_f = 1.0 + (t_sec / 4.75) * 8.0
        elif t_sec < dur_sec - 1.5:
            eff_beat_f = 9.0
        else:
            eff_beat_f = 9.5 + clamp((t_sec - (dur_sec - 1.5)) / 1.5) * 2.5
    else:
        build_end = float(scene.get("buildEndBeat", orig_beats))
        build_u = clamp(t_sec / 4.75)
        eff_beat_f = 1.0 + build_u * max(1.0, build_end - 1.0)
    st = {
        "beat_idx": beat_idx,
        "beat_f": eff_beat_f,
        "impact": impact if is_wg else (impact * 0.36),
        "progress": progress,
        "t": t_sec if is_wg else (t_sec * 0.40),
        "frame": local_frame,
        "accent": rgb,
        "beats": int(scene.get("beats", 8)) if is_wg else orig_beats,
        "style_id": style_plugin.style_id,
    }
    if scene.get("visual_type") == "wargame_map" and scene.get("visual_params", {}).get("wargame"):
        wg_cfg = style_plugin.enrich_visual_params("wargame_map", scene["visual_params"]["wargame"])
        render_wargame_board(ctx, wg_cfg, st, PROJ_ROOT)
    elif scene.get("visual_type") == "voxel_3d":
        v_cfg = style_plugin.enrich_visual_params("voxel_3d", scene.get("visual_params", {}).get("voxel", {}))
        v_cfg.setdefault("accent", accent_hex)
        render_voxel_scene(ctx, v_cfg, st, PROJ_ROOT)
    elif scene.get("visual_type") == "point_cloud":
        pc_cfg = style_plugin.enrich_visual_params("point_cloud", scene.get("visual_params", {}).get("point_cloud", {}))
        pc_cfg.setdefault("headline", scene.get("headline", ""))
        pc_cfg.setdefault("subline", scene.get("subline", ""))
        pc_cfg.setdefault("highlight", scene.get("highlight", ""))
        pc_cfg.setdefault("accent", accent_hex)
        render_pointcloud_scene(ctx, pc_cfg, st, PROJ_ROOT)
    else:
        fn = ALL_SCENES.get(sc_num)
        if fn is not None:
            fn(ctx, st)
    ctx.restore()

    # 2.5 Style-specific screen-space post-processing overlay (vignette, scanlines, blueprint_grid, etc.)
    style_plugin.apply_post_overlay(ctx, W, H, rgb, impact, t_sec)

    # 3. Top & bottom subtle gradient scrims so typography stays ultra-legible
    sr, sg, sb = prof.scrim_rgb
    sa = prof.scrim_alpha
    top_scrim = cairo.LinearGradient(0, 0, 0, 145)
    top_scrim.add_color_stop_rgba(0.0, sr, sg, sb, sa)
    top_scrim.add_color_stop_rgba(1.0, sr, sg, sb, 0.0)
    ctx.set_source(top_scrim)
    ctx.rectangle(0, 0, W, 145); ctx.fill()

    bot_scrim = cairo.LinearGradient(0, H - 96, 0, H)
    bot_scrim.add_color_stop_rgba(0.0, sr, sg, sb, 0.0)
    bot_scrim.add_color_stop_rgba(1.0, sr, sg, sb, min(0.95, sa + 0.02))
    ctx.set_source(bot_scrim)
    ctx.rectangle(0, H - 96, W, 96); ctx.fill()

    # 4. Kinetic Top HUD (matching VibeBeatVideo.tsx)
    hl_scale = 1.0 + impact * 0.022
    hl_alpha = 1.0
    if sc_num == 1 and beat_f < 11.0:
        hl_alpha = lerp(0.55, 0.85, clamp((beat_f - 1.0) / 10.0))

    act_text = scene.get("act", "")
    if act_text:
        draw_text_centered(ctx, act_text, 56, 26, 15, (rgba255[0], rgba255[1], rgba255[2], 215), FONT_SANS_REG, align="left")

    draw_text_centered(
        ctx, scene.get("headline", ""), 56, 66, 40, prof.headline_rgba255,
        FONT_SERIF_BOLD, alpha=hl_alpha, scale=hl_scale,
        glow_color=(rgba255[0], rgba255[1], rgba255[2], 120), glow_radius=6,
        align="left", max_width=940,
    )
    draw_text_centered(
        ctx, scene.get("subline", ""), 56, 108, 21, prof.subline_rgba255,
        FONT_SANS_REG, alpha=hl_alpha, align="left", max_width=980,
    )

    # Top-right beat orb & scene counter
    orb_r = 7.0 * (1.0 + impact * 0.65)
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.95)
    ctx.arc(W - 152, 54, orb_r, 0, math.tau); ctx.fill()
    draw_text_centered(
        ctx, f"{scene_idx + 1:02d} / {total_scenes:02d}", W - 56, 54, 20,
        prof.counter_rgba255, FONT_SANS_BOLD, align="right"
    )

    # 5. Bottom beat-indicator dots & #重点词
    dx = 56.0
    for b_i in range(len(local_beats)):
        bw = 26.0 if b_i == beat_idx else 10.0
        if b_i <= beat_idx:
            ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.95)
        else:
            ctx.set_source_rgba(1.0, 1.0, 1.0, 0.18)
        ctx.rectangle(dx, H - 46, bw, 7.0); ctx.fill()
        dx += bw + 7.0

    hl_tag = scene.get("highlight", "")
    if hl_tag:
        draw_text_centered(
            ctx, f"#{hl_tag}", W - 56, H - 42, 22, rgba255,
            FONT_SANS_BOLD, scale=1.0 + impact * 0.03, align="right"
        )

    # 6. 【转场】 Entry / Exit transition overlay
    apply_transition_overlay(ctx, scene.get("transition", ""), local_frame, dur, rgb, fps=fps)


def render_chunk_worker(args):
    worker_id, scenes_slice, start_idx, total_scenes, fps, out_part, default_style = args
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(fps),
        "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
        "-pix_fmt", "yuv420p",
        str(out_part),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    frames_done = 0
    total_chunk_frames = sum(int(s["durationInFrames"]) for s in scenes_slice)

    for offset, sc in enumerate(scenes_slice):
        sc_idx = start_idx + offset
        dur = int(sc["durationInFrames"])
        for lf in range(dur):
            render_frame(ctx, sc, sc_idx, total_scenes, lf, fps, default_style=default_style)
            proc.stdin.write(surf.get_data())
            frames_done += 1
        if (offset + 1) % 8 == 0 or (offset + 1) == len(scenes_slice):
            elapsed = time.time() - t0
            rate = frames_done / max(0.01, elapsed)
            print(f"[worker {worker_id}] scene {sc_idx+1}/{total_scenes} | {frames_done}/{total_chunk_frames} frames ({rate:.1f} fps)", flush=True)

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg worker {worker_id} exited with code {ret}")
    return str(out_part)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true", help="Render 6 preview PNG frames across all acts")
    parser.add_argument("--list-styles", action="store_true", help="List all registered visual style plugins and exit")
    parser.add_argument("--style", type=str, default=None, help="Global visual style plugin ID (default: epic_sacred_cosmos)")
    parser.add_argument("--output", type=str, default=str(PROJ_ROOT / "out" / "rendered_video.mp4"))
    parser.add_argument("--workers", type=int, default=max(2, min(8, os.cpu_count() or 2)), help="Parallel worker processes")
    args = parser.parse_args()

    if args.list_styles:
        for s in list_styles():
            print(f"- {s['style_id']}: {s['display_name']} | {s['description']}")
        return

    timeline = json.loads((PROJ_ROOT / "src" / "generated" / "timeline.json").read_text(encoding="utf-8"))
    meta = timeline["meta"]
    fps = int(meta["fps"])
    scenes = timeline["scenes"]
    total_scenes = len(scenes)
    default_style = args.style or meta.get("style") or "epic_sacred_cosmos"

    if args.preview:
        prev_dir = PROJ_ROOT / "out" / "previews"
        prev_dir.mkdir(parents=True, exist_ok=True)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        sample_nums = [i for i in (1, 16, 25, 51, 61, 73) if i <= total_scenes]
        for sn in sample_nums:
            idx = sn - 1
            sc = scenes[idx]
            lf = int(sc["durationInFrames"] * 0.62)
            render_frame(ctx, sc, idx, total_scenes, lf, fps, default_style=default_style)
            out_png = prev_dir / f"preview_scene_{sn:02d}.png"
            surf.write_to_png(str(out_png))
            print(f"[preview] wrote {out_png} (style={default_style})")
        return

    t_start = time.time()
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = PROJ_ROOT / "out" / "parts"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    n_workers = max(1, min(int(args.workers), len(scenes)))
    total_frames = sum(int(s["durationInFrames"]) for s in scenes)
    target = total_frames / float(n_workers)
    chunks = []
    start_i = 0
    acc = 0
    for w_id in range(n_workers):
        if w_id == n_workers - 1:
            end_i = len(scenes)
        else:
            end_i = start_i
            while end_i < len(scenes) - (n_workers - 1 - w_id):
                acc += int(scenes[end_i]["durationInFrames"])
                end_i += 1
                if acc >= target * (w_id + 1):
                    break
        if end_i > start_i:
            chunks.append((w_id, scenes[start_i:end_i], start_i, total_scenes, fps, tmp_dir / f"part{w_id}.mp4", default_style))
        start_i = end_i

    print(f"[render] Starting {len(chunks)}-worker parallel render (style={default_style}): {total_scenes} scenes, {total_frames} frames ({total_frames/fps:.2f}s @ {fps}fps)")
    with Pool(processes=len(chunks)) as pool:
        part_files = pool.map(render_chunk_worker, chunks)

    concat_list = tmp_dir / "concat.txt"
    concat_list.write_text("\n".join(f"file '{p}'" for p in part_files) + "\n", encoding="utf-8")
    bgm_abs = PROJ_ROOT / "public" / meta["bgmFile"]

    mux_cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-i", str(bgm_abs),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        str(out_path),
    ]
    subprocess.run(mux_cmd, check=True)
    dt = time.time() - t_start
    print(f"[done] Rendered {out_path} in {dt:.1f}s!")


if __name__ == "__main__":
    main()
