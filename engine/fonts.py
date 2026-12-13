"""Cross-platform CJK & Latin font resolver for Yaldabaoth (Demiurge) Engine."""
from __future__ import annotations

import os
import platform
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import ImageFont

_FONT_CACHE: Dict[Tuple[str, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}


def _candidate_font_paths(bold: bool = True, serif: bool = False) -> List[Path]:
    candidates: List[Path] = []

    env_override = os.environ.get("YALDABAOTH_FONT_PATH") or os.environ.get("VIBE_FONT_PATH")
    if env_override:
        candidates.append(Path(env_override))

    sys_name = platform.system().lower()
    if os.name == "nt" or "windows" in sys_name:
        win_fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        if serif:
            candidates.extend([
                win_fonts / "simsun.ttc",
                win_fonts / "msyhbd.ttc",
                win_fonts / "msyh.ttc",
                win_fonts / "timesbd.ttf",
            ])
        elif bold:
            candidates.extend([
                win_fonts / "msyhbd.ttc",
                win_fonts / "simhei.ttf",
                win_fonts / "Dengb.ttf",
                win_fonts / "msyh.ttc",
                win_fonts / "arialbd.ttf",
            ])
        else:
            candidates.extend([
                win_fonts / "msyh.ttc",
                win_fonts / "Deng.ttf",
                win_fonts / "simsun.ttc",
                win_fonts / "arial.ttf",
            ])
    elif "darwin" in sys_name:
        mac_fonts = [Path("/System/Library/Fonts"), Path("/Library/Fonts")]
        names = (
            ["Songti.ttc", "STHeiti Medium.ttc", "PingFang.ttc", "Supplemental/Arial Unicode.ttf"]
            if serif
            else ["PingFang.ttc", "STHeiti Medium.ttc", "Hiragino Sans GB.ttc", "Supplemental/Arial Unicode.ttf"]
        )
        for base in mac_fonts:
            for name in names:
                candidates.append(base / name)

    # Linux & WSL / container standard paths
    if serif:
        candidates.extend([
            Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"),
            Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"),
            Path("/usr/share/fonts/noto-cjk/NotoSerifCJK-Bold.ttc"),
        ])
    elif bold:
        candidates.extend([
            Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
            Path("/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc"),
            Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
        ])
    candidates.extend([
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ])
    return candidates


def resolve_cjk_font(bold: bool = True, serif: bool = False) -> str:
    """Return the first existing CJK/Latin font path on Windows, macOS, or Linux, or ''."""
    for path in _candidate_font_paths(bold=bold, serif=serif):
        if path.exists():
            return str(path)
    return ""


def load_cjk_font(
    size: int,
    bold: bool = True,
    serif: bool = False,
    explicit_path: str = "",
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a PIL font safely across Windows, macOS, and Linux without crashing."""
    path = explicit_path if (explicit_path and Path(explicit_path).exists()) else resolve_cjk_font(bold=bold, serif=serif)
    key = (path, int(size))
    if key not in _FONT_CACHE:
        if path:
            try:
                _FONT_CACHE[key] = ImageFont.truetype(path, int(size))
            except Exception:
                _FONT_CACHE[key] = ImageFont.load_default()
        else:
            _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]
