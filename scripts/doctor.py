#!/usr/bin/env python3
"""
亚达巴多-vibe引擎v0.1.3 (Yaldabaoth-Vibe Engine v0.1) — Environment & Integrity Doctor.
Run by humans or any AI coding agent (OpenCode, Antigravity, Cursor, Cline, Claude Code, etc.)
to deterministically verify Python, dependencies, ffmpeg, CJK fonts, and asset integrity.

Usage:
    python scripts/doctor.py
    python scripts/doctor.py --json
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import platform
import shutil
import sys
from pathlib import Path
from typing import Any, Dict

ENGINE_ROOT = Path(__file__).resolve().parents[1]
if str(ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(ENGINE_ROOT))
if str(ENGINE_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ENGINE_ROOT / "scripts"))


def _check_module(name: str) -> Dict[str, Any]:
    try:
        mod = importlib.import_module(name)
        ver = getattr(mod, "__version__", "installed")
        return {"ok": True, "version": str(ver)}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def run_doctor() -> Dict[str, Any]:
    core_deps = {
        "numpy": _check_module("numpy"),
        "PIL": _check_module("PIL"),
        "cairo": _check_module("cairo"),
    }
    optional_deps = {
        "moderngl": _check_module("moderngl"),
        "pygame": _check_module("pygame"),
        "glfw": _check_module("glfw"),
        "librosa": _check_module("librosa"),
    }

    ffmpeg_path = shutil.which("ffmpeg")
    ffprobe_path = shutil.which("ffprobe")

    from engine.fonts import resolve_cjk_font

    font_sans_bold = resolve_cjk_font(bold=True, serif=False)
    font_sans_reg = resolve_cjk_font(bold=False, serif=False)
    font_serif_bold = resolve_cjk_font(bold=True, serif=True)

    elements_dir = ENGINE_ROOT / "assets" / "elements"
    sprites_dir = ENGINE_ROOT / "assets" / "sprites"
    meta_files = sorted(elements_dir.glob("*.meta.json")) if elements_dir.exists() else []
    npz_files = sorted(elements_dir.glob("*.npz")) if elements_dir.exists() else []
    sprite_pngs = sorted(sprites_dir.rglob("*.png")) if sprites_dir.exists() else []

    variant_count = 0
    for mf in meta_files:
        try:
            d = json.loads(mf.read_text(encoding="utf-8"))
            if d.get("variant_of"):
                variant_count += 1
        except Exception:
            pass

    ai_rule_files = [
        "AGENTS.md",
        "opencode.json",
        ".agent/rules/yaldabaoth.md",
        "GEMINI.md",
        "CLAUDE.md",
        ".cursorrules",
        ".windsurfrules",
        ".clinerules",
        ".goosehints",
        "docs/ai_video_production_workflow.md",
    ]
    present_rules = [rf for rf in ai_rule_files if (ENGINE_ROOT / rf).exists()]

    core_ok = all(v["ok"] for v in core_deps.values())
    ready_for_video = core_ok and bool(ffmpeg_path) and len(meta_files) > 0

    return {
        "engine_name": "亚达巴多-vibe引擎v0.1.3",
        "edition": "v0.1.3 (全局3D自动画幅适配与防裁切版)",
        "ready_for_video": ready_for_video,
        "system": {
            "os": platform.system(),
            "release": platform.release(),
            "python": sys.version.split()[0],
            "executable": sys.executable,
            "default_encoding": sys.getdefaultencoding(),
            "stdout_encoding": getattr(sys.stdout, "encoding", "unknown"),
            "cwd": str(Path.cwd()),
            "engine_root": str(ENGINE_ROOT),
        },
        "core_dependencies": core_deps,
        "optional_dependencies": optional_deps,
        "binaries": {
            "ffmpeg": ffmpeg_path or "",
            "ffprobe": ffprobe_path or "",
        },
        "fonts": {
            "sans_bold": font_sans_bold,
            "sans_regular": font_sans_reg,
            "serif_bold": font_serif_bold,
        },
        "assets": {
            "3d_models_total": len(meta_files),
            "3d_npz_geometry_files": len(npz_files),
            "3d_zero_npz_variants": variant_count,
            "2d_pixel_sprite_pngs": len(sprite_pngs),
        },
        "ai_instruction_files": {
            "present": len(present_rules),
            "total_expected": len(ai_rule_files),
            "files": present_rules,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="亚达巴多-vibe引擎v0.1.3 (Yaldabaoth-Vibe Engine v0.1) self-check doctor")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON for AI agents")
    args = parser.parse_args()

    report = run_doctor()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"=== {report['engine_name']} — {report['edition']} ===")
        print(f"OS / Python : {report['system']['os']} {report['system']['release']} | Python {report['system']['python']}")
        print(f"Video Ready : {'YES' if report['ready_for_video'] else 'NO (missing core dep or ffmpeg)'}")
        print("Core Deps   :", ", ".join(f"{k}={'OK' if v['ok'] else 'MISSING'}" for k, v in report["core_dependencies"].items()))
        print("Binaries    :", f"ffmpeg={'OK' if report['binaries']['ffmpeg'] else 'MISSING'}, ffprobe={'OK' if report['binaries']['ffprobe'] else 'MISSING'}")
        print("CJK Font    :", report["fonts"]["sans_bold"] or "FALLBACK (default)")
        a = report["assets"]
        print(f"Assets      : {a['3d_models_total']} 3D models ({a['3d_npz_geometry_files']} .npz + {a['3d_zero_npz_variants']} zero-npz variants), {a['2d_pixel_sprite_pngs']} 2D sprites")
        r = report["ai_instruction_files"]
        print(f"AI Rules    : {r['present']}/{r['total_expected']} multi-AI/multi-software instruction files present")
    return 0 if report["ready_for_video"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
