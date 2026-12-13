"""PBR & Stylized Material Definitions + Style SDK v7 Mapping (Keys 1~5)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

STYLE_PBR_SACRED = "STYLE_PBR_SACRED"
STYLE_TOON_CEL = "STYLE_TOON_CEL"
STYLE_HOLOGRAM_NEON = "STYLE_HOLOGRAM_NEON"
STYLE_BLUEPRINT = "STYLE_BLUEPRINT"

STYLE_PRESET_ORDER: Tuple[str, ...] = (
    "epic_sacred_cosmos",
    "cyber_neon",
    "ink_wash",
    "parchment_chronicle",
    "blueprint_cad",
)

STYLE_SHADER_MODE_MAP: Dict[str, str] = {
    "epic_sacred_cosmos": STYLE_PBR_SACRED,
    "cyber_neon": STYLE_HOLOGRAM_NEON,
    "ink_wash": STYLE_TOON_CEL,
    "parchment_chronicle": STYLE_PBR_SACRED,
    "blueprint_cad": STYLE_BLUEPRINT,
}


@dataclass
class PBRMaterial:
    albedo: Tuple[float, float, float, float] = (0.85, 0.85, 0.85, 1.0)
    metallic: float = 0.0
    roughness: float = 0.6
    emissive: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    emissive_intensity: float = 0.0
    alpha_mode: str = "OPAQUE"  # OPAQUE | MASK | BLEND
    material_style: str = STYLE_PBR_SACRED


def style_id_from_hotkey(key_num: int) -> str:
    """Map numeric hotkeys 1..5 to the 5 Style SDK presets."""
    idx = max(0, min(len(STYLE_PRESET_ORDER) - 1, int(key_num) - 1))
    return STYLE_PRESET_ORDER[idx]


def shader_mode_for_style(style_id: str) -> str:
    return STYLE_SHADER_MODE_MAP.get(style_id, STYLE_PBR_SACRED)
