"""Unified CLI Entrypoint for Vibe Engine v7.0 (`python -m engine.cli ...`)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from engine.compat import V6AssetAdapter
from engine.core import RuntimeMode, load_scene, save_scene
from engine.paths import ENGINE_ROOT, OUT_DIR


def cmd_play(args: argparse.Namespace) -> int:
    from engine.app import EngineApp

    world, meta = load_scene(args.scene)
    app = EngineApp(
        world,
        mode=RuntimeMode.REALTIME_GAME,
        style_id=args.style or meta.get("style_id", "epic_sacred_cosmos"),
        backend_mode=args.backend,
        headless=args.headless,
    )
    app.run(max_frames=args.frames)
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    from engine.video import render_timeline_to_mp4

    out = render_timeline_to_mp4(
        timeline_path=args.timeline,
        output_path=args.output,
        style_id=args.style,
        backend_mode=args.backend,
        max_frames=args.max_frames,
    )
    print(f"[render] wrote {out}")
    return 0


def cmd_import_v6(args: argparse.Namespace) -> int:
    adapter = V6AssetAdapter()
    tl = adapter.load_v6_timeline(args.timeline)
    idx = max(0, min(len(tl["scenes"]) - 1, int(args.scene_index)))
    world, meta = adapter.import_v6_scene(tl["scenes"][idx], style_id=args.style)
    out = save_scene(world, args.out, scene_meta=meta)
    print(f"[import-v6] converted scene #{idx} -> {out}")
    return 0


def cmd_build_exe(args: argparse.Namespace) -> int:
    from engine.exporter.native_exporter import export_native_bundle

    out = export_native_bundle(
        game_or_scene_path=args.entry_scene,
        target="windows",
        output_dir=args.out,
        run_pyinstaller=args.compile,
    )
    print(f"[build-exe] generated Windows packaging bundle -> {out}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    from engine.exporter.web_game_exporter import export_web_game
    from engine.exporter.native_exporter import export_native_bundle

    target = args.target.lower()
    if target == "web":
        out = export_web_game(args.game, args.output, runtime_mode=args.web_runtime)
        print(f"[export:web] wrote {out}")
        return 0
    if target in ("windows", "linux", "all"):
        out = export_native_bundle(
            game_or_scene_path=args.game,
            target=target,
            output_dir=args.output,
            run_pyinstaller=args.compile,
        )
        print(f"[export:{target}] wrote {out}")
        return 0
    raise ValueError(f"Unsupported export target: {args.target}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="engine.cli", description="Vibe Engine v7.0 Unified CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_play = sub.add_parser("play", help="Launch real-time interactive game window")
    p_play.add_argument("scene", help="Path to .vscene.json")
    p_play.add_argument("--style", default=None)
    p_play.add_argument("--backend", default="auto", choices=["auto", "gpu", "software"])
    p_play.add_argument("--headless", action="store_true")
    p_play.add_argument("--frames", type=int, default=None)
    p_play.set_defaults(func=cmd_play)

    p_ren = sub.add_parser("render", help="Render timeline deterministically to MP4")
    p_ren.add_argument("--timeline", required=True, help="Path to timeline.json or script.json")
    p_ren.add_argument("--style", default=None)
    p_ren.add_argument("--backend", default="auto", choices=["auto", "gpu", "software"])
    p_ren.add_argument("--output", default=str(OUT_DIR / "v7_render.mp4"))
    p_ren.add_argument("--max-frames", type=int, default=None)
    p_ren.set_defaults(func=cmd_render)

    p_imp = sub.add_parser("import-v6", help="Convert v6.3 timeline/script JSON to .vscene.json")
    p_imp.add_argument("timeline", help="Path to v6.3 timeline.json or script.json")
    p_imp.add_argument("--scene-index", type=int, default=0)
    p_imp.add_argument("--style", default=None)
    p_imp.add_argument("--out", required=True, help="Output .vscene.json")
    p_imp.set_defaults(func=cmd_import_v6)

    p_exe = sub.add_parser("build-exe", help="Generate Windows PyInstaller / WebView2 build bundle")
    p_exe.add_argument("entry_scene", help="Entry .vscene.json or .vgame.json")
    p_exe.add_argument("--out", default=str(ENGINE_ROOT / "dist"))
    p_exe.add_argument("--compile", action="store_true")
    p_exe.set_defaults(func=cmd_build_exe)

    p_exp = sub.add_parser("export", help="Export .vgame.json / .vscene.json to Web HTML5, Windows, Linux, or All")
    p_exp.add_argument("--game", required=True, help="Input .vgame.json or .vscene.json")
    p_exp.add_argument("--target", required=True, choices=["web", "windows", "linux", "all"])
    p_exp.add_argument("--output", required=True, help="Output .html file or release bundle directory")
    p_exp.add_argument("--web-runtime", default="inline", choices=["inline", "threejs"])
    p_exp.add_argument("--compile", action="store_true")
    p_exp.set_defaults(func=cmd_export)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
