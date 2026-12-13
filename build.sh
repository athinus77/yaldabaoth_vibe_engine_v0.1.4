#!/usr/bin/env bash
set -euo pipefail
export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8

OUTPUT="${1:-out/video.mp4}"
PY="$(command -v python3 || command -v python)"

echo "=== [0/3] 亚达巴多-vibe引擎v0.1.3 — 环境自检 ==="
"$PY" scripts/doctor.py

echo "=== [1/3] 构建节拍同步 timeline.json ==="
"$PY" scripts/build_beats.py

echo "=== [2/3] 渲染纯 Python 3D/2D 视频 -> $OUTPUT ==="
"$PY" scripts/render_video.py --output "$OUTPUT"

echo "=== [3/3] 完成！输出文件: $OUTPUT ==="
