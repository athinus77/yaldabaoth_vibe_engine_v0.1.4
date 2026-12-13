"""Centralized workspace path resolution for Vibe Engine v7.0."""
from __future__ import annotations

from pathlib import Path

ENGINE_PKG_DIR = Path(__file__).resolve().parent
ENGINE_ROOT = ENGINE_PKG_DIR.parent

ASSETS_DIR = ENGINE_ROOT / "assets"
ELEMENTS_DIR = ASSETS_DIR / "elements"
SCRIPTS_DIR = ENGINE_ROOT / "scripts"
DATA_DIR = ENGINE_ROOT / "data"
DOCS_DIR = ENGINE_ROOT / "docs"
PUBLIC_DIR = ENGINE_ROOT / "public"
CONFIG_DIR = ENGINE_ROOT / "config"
OUT_DIR = ENGINE_ROOT / "out"
SAVES_DIR = ENGINE_ROOT / "saves"


def resolve_project_path(rel_or_abs: str | Path) -> Path:
    """Resolve a path relative to ENGINE_ROOT if not already absolute."""
    p = Path(rel_or_abs)
    if p.is_absolute():
        return p
    if p.exists():
        return p.resolve()
    return (ENGINE_ROOT / p).resolve()
