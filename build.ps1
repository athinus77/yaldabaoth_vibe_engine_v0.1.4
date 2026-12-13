param(
    [string]$Script = "data/script.json",
    [string]$Output = "out/video.mp4"
)
$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"

$py = if (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { "python3" }

Write-Host "=== [0/3] 亚达巴多-vibe引擎v0.1.3 — 环境自检 ===" -ForegroundColor Yellow
& $py scripts/doctor.py

Write-Host "=== [1/3] 构建节拍同步 timeline.json ===" -ForegroundColor Cyan
& $py scripts/build_beats.py

Write-Host "=== [2/3] 渲染纯 Python 3D/2D 视频 -> $Output ===" -ForegroundColor Cyan
& $py scripts/render_video.py --output $Output

Write-Host "=== [3/3] 完成！输出文件: $Output ===" -ForegroundColor Green
