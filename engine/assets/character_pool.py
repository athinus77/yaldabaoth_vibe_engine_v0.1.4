#!/usr/bin/env python3
"""
Vibe Engine v7.0 — Random Character Selector Pool (Point-Cloud & Pixel-Art)
===========================================================================
Supports random picking across 35 multicultural characters (5 styles x 7 each):
  - middle_eastern (中东)
  - hebrew         (希伯来)
  - european       (欧洲)
  - east_asian     (东亚)
  - indian         (印度)

Usage (Python):
    from engine.assets.character_pool import CharacterPool
    pool = CharacterPool()
    one = pool.pick_random(style="hebrew", modality="point_cloud")
    team = pool.pick_random(style="中东", count=3, modality="both", seed=42)
    world_cast = pool.pick_balanced(per_style=2, modality="pixel", seed=7)

Usage (CLI):
    python3 engine/assets/character_pool.py --style hebrew --count 3 --modality both
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any

PROJ_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CATALOG_PATH = PROJ_ROOT / "assets" / "character_pool.json"

STYLE_ALIASES: dict[str, str] = {
    "middle_eastern": "middle_eastern",
    "middle-east": "middle_eastern",
    "middle_east": "middle_eastern",
    "me": "middle_eastern",
    "中东": "middle_eastern",
    "中东风格": "middle_eastern",
    "hebrew": "hebrew",
    "hb": "hebrew",
    "希伯来": "hebrew",
    "希伯来风格": "hebrew",
    "european": "european",
    "europe": "european",
    "eu": "european",
    "欧洲": "european",
    "欧洲风格": "european",
    "east_asian": "east_asian",
    "east-asian": "east_asian",
    "east_asia": "east_asian",
    "ea": "east_asian",
    "东亚": "east_asian",
    "东亚风格": "east_asian",
    "indian": "indian",
    "india": "indian",
    "in": "indian",
    "印度": "indian",
    "印度风格": "indian",
    "any": "any",
    "all": "any",
    "random": "any",
    "随机": "any",
}


def normalize_style(style: str | None) -> str | None:
    if not style:
        return None
    key = style.strip().lower()
    if key in STYLE_ALIASES:
        resolved = STYLE_ALIASES[key]
        return None if resolved == "any" else resolved
    raise ValueError(
        f"Unknown character style {style!r}. Supported: middle_eastern(中东), "
        "hebrew(希伯来), european(欧洲), east_asian(东亚), indian(印度), or any."
    )


class CharacterPool:
    """Thread-safe random & filtered selector for the 35-character library."""

    def __init__(self, catalog_path: Path | str | None = None):
        self.catalog_path = Path(catalog_path) if catalog_path else DEFAULT_CATALOG_PATH
        with open(self.catalog_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self._characters: list[dict[str, Any]] = data.get("characters", [])
        self._by_id: dict[str, dict[str, Any]] = {c["id"]: c for c in self._characters}
        self._by_style: dict[str, list[dict[str, Any]]] = {}
        for c in self._characters:
            self._by_style.setdefault(c["style"], []).append(c)

    @property
    def styles(self) -> list[str]:
        return list(self._by_style.keys())

    def list_characters(self, style: str | None = None) -> list[dict[str, Any]]:
        st = normalize_style(style)
        if st is None:
            return list(self._characters)
        return list(self._by_style.get(st, []))

    def get(self, char_id: str) -> dict[str, Any]:
        if char_id not in self._by_id:
            raise KeyError(f"Character {char_id!r} not found in character pool.")
        return self._by_id[char_id]

    def _format_entry(self, entry: dict[str, Any], modality: str) -> dict[str, Any]:
        base = {
            "id": entry["id"],
            "style": entry["style"],
            "style_zh": entry["style_zh"],
            "name_zh": entry["name_zh"],
            "name_en": entry["name_en"],
            "default_motion": entry["default_motion"],
        }
        if modality == "point_cloud":
            base["point_cloud"] = entry["point_cloud"]
            base["element_id"] = entry["point_cloud"]["element_id"]
        elif modality == "pixel":
            base["pixel"] = entry["pixel"]
            base["sprite_path"] = entry["pixel"]["sprite_path"]
            base["sheet_path"] = entry["pixel"]["sheet_path"]
        elif modality == "both":
            base["point_cloud"] = entry["point_cloud"]
            base["pixel"] = entry["pixel"]
            base["element_id"] = entry["point_cloud"]["element_id"]
            base["sprite_path"] = entry["pixel"]["sprite_path"]
            base["sheet_path"] = entry["pixel"]["sheet_path"]
        else:
            raise ValueError(f"modality must be 'point_cloud', 'pixel', or 'both'; got {modality!r}")
        return base

    def pick_random(
        self,
        style: str | None = None,
        count: int = 1,
        modality: str = "both",
        unique: bool = True,
        exclude: list[str] | None = None,
        seed: int | None = None,
    ) -> dict[str, Any] | list[dict[str, Any]]:
        """Pick 1 (returns dict) or N (returns list[dict]) random characters."""
        rng = random.Random(seed)
        pool = self.list_characters(style)
        if exclude:
            ex = set(exclude)
            pool = [c for c in pool if c["id"] not in ex]
        if not pool:
            raise ValueError(f"No characters available for style={style!r} after exclusions.")
        if unique and count <= len(pool):
            chosen = rng.sample(pool, count)
        else:
            chosen = [rng.choice(pool) for _ in range(count)]
        formatted = [self._format_entry(c, modality) for c in chosen]
        return formatted[0] if count == 1 else formatted

    def pick_balanced(
        self,
        per_style: int = 1,
        styles: list[str] | None = None,
        modality: str = "both",
        seed: int | None = None,
    ) -> list[dict[str, Any]]:
        """Pick an equal number of random characters from each cultural style."""
        rng = random.Random(seed)
        target_styles = [normalize_style(s) for s in styles] if styles else self.styles
        out: list[dict[str, Any]] = []
        for st in target_styles:
            if not st:
                continue
            pool = self._by_style.get(st, [])
            picks = rng.sample(pool, min(per_style, len(pool)))
            out.extend(self._format_entry(c, modality) for c in picks)
        return out


_DEFAULT_POOL: CharacterPool | None = None


def _get_pool() -> CharacterPool:
    global _DEFAULT_POOL
    if _DEFAULT_POOL is None:
        _DEFAULT_POOL = CharacterPool()
    return _DEFAULT_POOL


def pick_random_character(
    style: str | None = None,
    modality: str = "both",
    exclude: list[str] | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    return _get_pool().pick_random(style=style, count=1, modality=modality, exclude=exclude, seed=seed)  # type: ignore


def pick_random_characters(
    style: str | None = None,
    count: int = 3,
    modality: str = "both",
    unique: bool = True,
    exclude: list[str] | None = None,
    seed: int | None = None,
) -> list[dict[str, Any]]:
    res = _get_pool().pick_random(style=style, count=count, modality=modality, unique=unique, exclude=exclude, seed=seed)
    return [res] if isinstance(res, dict) else res


def main():
    ap = argparse.ArgumentParser(description="Randomly pick characters from the 35-model Vibe Engine library.")
    ap.add_argument("--style", default=None, help="Style filter: middle_eastern/中东, hebrew/希伯来, european/欧洲, east_asian/东亚, indian/印度, or any")
    ap.add_argument("--count", type=int, default=1, help="Number of characters to pick")
    ap.add_argument("--modality", default="both", choices=["point_cloud", "pixel", "both"])
    ap.add_argument("--balanced", type=int, default=0, help="If >0, pick N characters per cultural style")
    ap.add_argument("--seed", type=int, default=None, help="Optional RNG seed for reproducibility")
    args = ap.parse_args()

    pool = CharacterPool()
    if args.balanced > 0:
        result = pool.pick_balanced(per_style=args.balanced, modality=args.modality, seed=args.seed)
    else:
        result = pool.pick_random(style=args.style, count=args.count, modality=args.modality, seed=args.seed)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
