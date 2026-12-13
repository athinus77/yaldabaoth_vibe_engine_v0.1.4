#!/usr/bin/env python3
"""
Standalone CLI for the Vibe Beat Sync 3D Point-Cloud Module.
Usage examples:
  1) Image to 3D Point-Cloud Video:
     python3 scripts/pointcloud_cli.py --image cover.png --headline "波斯圣火" --out out.mp4
  2) Procedural 3D Preset Video:
     python3 scripts/pointcloud_cli.py --preset temple_arch --build-style scanline --out arch.mp4
  3) 3D Point-Cloud Morph Video:
     python3 scripts/pointcloud_cli.py --preset sacred_flame --morph-to cosmic_astrolabe --out morph.mp4
  4) Built-in 3-Scene Showcase Demo (Image-to-3D + Procedural + Morph):
     python3 scripts/pointcloud_cli.py --showcase-image cover.png --bgm music/bgm.mp3 --out demo.mp4
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJ_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

import cairo
from render_video import render_frame
from pointcloud import AVAILABLE_PRESETS


def render_scenes_to_mp4(scenes_spec: list, out_mp4: Path, bgm_path: str = "", fps: int = 24, bpm: float = 80.0):
    beat_sec = 60.0 / bpm
    timeline_scenes = []
    for idx, sc in enumerate(scenes_spec):
        beats = int(sc.get("beats", 9))
        dur_frames = int(round(beats * beat_sec * fps))
        local_beats = [int(round(b * beat_sec * fps)) for b in range(beats)]
        timeline_scenes.append({
            **sc,
            "sceneNum": idx + 1,
            "beats": beats,
            "origBeats": beats,
            "durationInFrames": dur_frames,
            "localBeatFrames": local_beats,
        })

    total_frames = sum(s["durationInFrames"] for s in timeline_scenes)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmp_raw = out_mp4.with_suffix(".video_only.mp4")

    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgra", "-s", "1280x720", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        str(tmp_raw),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1280, 720)
    ctx = cairo.Context(surf)
    total_sc = len(timeline_scenes)

    for s_idx, sc in enumerate(timeline_scenes):
        for lf in range(sc["durationInFrames"]):
            render_frame(ctx, sc, s_idx, total_sc, lf, fps)
            surf.flush()
            proc.stdin.write(surf.get_data())

    proc.stdin.close()
    proc.wait()

    if bgm_path and Path(bgm_path).exists():
        dur_sec = total_frames / float(fps)
        mux_cmd = [
            "ffmpeg", "-y", "-i", str(tmp_raw), "-i", str(bgm_path),
            "-t", f"{dur_sec:.3f}",
            "-af", f"afade=t=in:st=0:d=1.0,afade=t=out:st={max(0.5, dur_sec - 2.0):.3f}:d=2.0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            str(out_mp4),
        ]
        subprocess.run(mux_cmd, check=True, stderr=subprocess.DEVNULL)
        tmp_raw.unlink(missing_ok=True)
    else:
        tmp_raw.rename(out_mp4)

    print(f"[ok] Rendered {out_mp4} ({total_sc} scenes, {total_frames} frames, {total_frames / fps:.2f}s)")


def main():
    ap = argparse.ArgumentParser(description="Vibe Beat Sync 3D Point-Cloud CLI")
    ap.add_argument("--image", default="", help="Path to uploaded image for Image-to-3D point cloud")
    ap.add_argument("--preset", default="sacred_flame", choices=list(AVAILABLE_PRESETS), help="Procedural 3D preset")
    ap.add_argument("--morph-to", default="", help="Optional second preset to morph into")
    ap.add_argument("--build-style", default="swirl", choices=["swirl", "rise", "scanline", "assemble"])
    ap.add_argument("--headline", default="3D 点云建模场景")
    ap.add_argument("--subline", default="Vibe Beat Sync Engine · Point Cloud Module")
    ap.add_argument("--highlight", default="3D 点云建模")
    ap.add_argument("--beats", type=int, default=9)
    ap.add_argument("--points", type=int, default=20000)
    ap.add_argument("--bgm", default="")
    ap.add_argument("--showcase-image", default="", help="Render a 3-scene showcase (Image + Procedural + Morph)")
    ap.add_argument("--out", required=True, help="Output MP4 path")
    args = ap.parse_args()

    if args.showcase_image:
        scenes = [
            {
                "id": "pc_demo_1",
                "act": "点云模块演示 · 模式一：图片转 3D 深度点云重建",
                "headline": "上传图片 → 22,000 粒 3D 全息点云浮雕",
                "subline": "自动提取亮度、边缘轮廓与透视深度，4.75 秒星云旋聚成型 ＋ 2 秒环绕停留",
                "highlight": "Image-to-3D Point Cloud",
                "accent": "#F59E0B",
                "transition": "淡入",
                "camera": "平稳",
                "beats": 9,
                "visual_type": "point_cloud",
                "visual_params": {
                    "point_cloud": {
                        "mode": "image",
                        "imagePath": args.showcase_image,
                        "numPoints": 22000,
                        "depthMode": "hybrid",
                        "depthStrength": 0.62,
                        "buildStyle": "swirl",
                        "yawFrom": -22,
                        "yawTo": 22,
                        "pitchFrom": 6,
                        "pitchTo": 14,
                        "camDistFrom": 3.05,
                        "camDistTo": 2.65,
                        "showGrid": True,
                        "bloom": 0.65,
                    }
                },
            },
            {
                "id": "pc_demo_2",
                "act": "点云模块演示 · 模式二：剧本驱动的程序化 3D 建模",
                "headline": "剧本关键词 → 3D 萨珊泰西封拱门与圣火殿",
                "subline": "内置 8 套程序化 3D 建筑与宇宙模型，支持全息激光逐层扫描构建",
                "highlight": "Script-to-3D · temple_arch",
                "accent": "#38BDF8",
                "transition": "平滑叠化",
                "camera": "平稳",
                "beats": 9,
                "visual_type": "point_cloud",
                "visual_params": {
                    "point_cloud": {
                        "mode": "procedural",
                        "preset": "temple_arch",
                        "numPoints": 18000,
                        "buildStyle": "scanline",
                        "yawFrom": -32,
                        "yawTo": 34,
                        "pitchFrom": 14,
                        "pitchTo": 20,
                        "camDistFrom": 3.25,
                        "camDistTo": 2.80,
                        "showGrid": True,
                        "bloom": 0.72,
                    }
                },
            },
            {
                "id": "pc_demo_3",
                "act": "点云模块演示 · 模式三：3D 点云跨形态流形变形",
                "headline": "圣火祭坛 → 宇宙星盘：节拍同步 3D 粒子变形",
                "subline": "支持任意两个 3D 模型或图片点云按 80 BPM 节拍平滑旋涡过渡",
                "highlight": "3D Morphing · 圣火 → 星盘",
                "accent": "#FBBF24",
                "transition": "平滑叠化",
                "camera": "平稳",
                "beats": 9,
                "visual_type": "point_cloud",
                "visual_params": {
                    "point_cloud": {
                        "mode": "procedural",
                        "preset": "sacred_flame",
                        "numPoints": 18000,
                        "yawFrom": -28,
                        "yawTo": 45,
                        "pitchFrom": 10,
                        "pitchTo": 18,
                        "camDistFrom": 3.10,
                        "camDistTo": 2.75,
                        "showGrid": True,
                        "bloom": 0.75,
                        "morphTo": {
                            "mode": "procedural",
                            "preset": "cosmic_astrolabe",
                            "accent": "#38BDF8",
                        },
                    }
                },
            },
        ]
    else:
        pc_cfg = {
            "mode": "image" if args.image else "procedural",
            "imagePath": args.image,
            "preset": args.preset,
            "numPoints": args.points,
            "buildStyle": args.build_style,
            "yawFrom": -22,
            "yawTo": 24,
            "pitchFrom": 8,
            "pitchTo": 16,
            "showGrid": True,
            "bloom": 0.68,
        }
        if args.morph_to:
            pc_cfg["morphTo"] = {"mode": "procedural", "preset": args.morph_to}
        scenes = [{
            "id": "pc_custom",
            "act": "Vibe 3D 点云建模引擎",
            "headline": args.headline,
            "subline": args.subline,
            "highlight": args.highlight,
            "accent": "#F59E0B",
            "transition": "淡入",
            "camera": "平稳",
            "beats": args.beats,
            "visual_type": "point_cloud",
            "visual_params": {"point_cloud": pc_cfg},
        }]

    render_scenes_to_mp4(scenes, Path(args.out), bgm_path=args.bgm)


if __name__ == "__main__":
    main()
