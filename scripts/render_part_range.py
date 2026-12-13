#!/usr/bin/env python3
"""Render a slice [start:end] of timeline.json scenes into a standalone video segment using 2 workers."""
import argparse
import json
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJ_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

from render_video import render_chunk_worker


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, required=True)
    ap.add_argument("--end", type=int, required=True)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    tl = json.loads((PROJ_ROOT / "src" / "generated" / "timeline.json").read_text(encoding="utf-8"))
    meta = tl["meta"]
    fps = int(meta.get("fps", 24))
    all_scenes = tl["scenes"]
    total_scenes = len(all_scenes)
    sub_scenes = all_scenes[args.start:args.end]

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_path.parent / f"_tmp_{out_path.stem}"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    mid = len(sub_scenes) // 2
    chunks = [
        (0, sub_scenes[:mid], args.start, total_scenes, fps, tmp_dir / "c0.mp4"),
        (1, sub_scenes[mid:], args.start + mid, total_scenes, fps, tmp_dir / "c1.mp4"),
    ]
    t0 = time.time()
    print(f"[range] Rendering scenes {args.start+1}..{args.end} ({len(sub_scenes)} scenes) with 2 workers...")
    with Pool(processes=2) as pool:
        parts = pool.map(render_chunk_worker, chunks)

    clist = tmp_dir / "concat.txt"
    clist.write_text("\n".join(f"file '{p}'" for p in parts) + "\n", encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(clist), "-c", "copy", str(out_path)],
        check=True,
    )
    print(f"[done] Segment {out_path.name} ({out_path.stat().st_size/1024/1024:.1f} MB) rendered in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
