#!/usr/bin/env python3
"""
Built-in Visual Style Presets & Registry for Vibe Beat-Sync Engine (v6.3).

Default flagship style:
  - `epic_sacred_cosmos` (当前《拜火教》史诗深空点云＋高清无缝体素＋暗夜兵棋风格)

Ready-to-use extensible style presets (demonstrating how to switch or add new styles):
  - `cyber_neon`          (赛博霓虹全息风)
  - `ink_wash`            (东方水墨宣纸风)
  - `parchment_chronicle` (古典羊皮纸史书风)
  - `blueprint_cad`       (工业工程蓝图风)
"""
from typing import Dict, List
from .base import StyleProfile, BaseStylePlugin


_STYLE_REGISTRY: Dict[str, BaseStylePlugin] = {}


def register_style(plugin: BaseStylePlugin) -> BaseStylePlugin:
    _STYLE_REGISTRY[plugin.style_id] = plugin
    return plugin


def get_style(style_id: str | None = None) -> BaseStylePlugin:
    if not style_id or style_id not in _STYLE_REGISTRY:
        return _STYLE_REGISTRY["epic_sacred_cosmos"]
    return _STYLE_REGISTRY[style_id]


def list_styles() -> List[Dict[str, str]]:
    return [
        {
            "style_id": p.style_id,
            "display_name": p.profile.display_name,
            "description": p.profile.description,
        }
        for p in _STYLE_REGISTRY.values()
    ]


# 1. Flagship Current Style: Epic Sacred Cosmos (Default)
register_style(BaseStylePlugin(StyleProfile(
    style_id="epic_sacred_cosmos",
    display_name="深空史诗圣火风（当前默认旗舰风格）",
    description="深空玄蓝 #090D16 基底＋暖金/星蓝/赤红高对比、4.0/2.0/0.4 羽化发光点云、Minecraft 级 0.025 高清无缝体素（丁达尔光柱＋三面受光）与 topo_night 矢量军事兵棋。",
    bg_rgb=(0.035, 0.051, 0.086),
    default_accent="#F59E0B",
    star_count=40,
    point_cloud_defaults={"pointSize": 4.0, "feather": 2.0, "glow": 0.4},
    voxel_defaults={"voxelSize": 0.025, "maxVoxels": 18000, "effects": ["sunbeam_shafts", "ember_sparks"]},
    wargame_defaults={"mapTheme": "topo_night"},
    post_fx=[],
)))

# 2. Cyber Neon Hologram
register_style(BaseStylePlugin(StyleProfile(
    style_id="cyber_neon",
    display_name="赛博霓虹全息风",
    description="深紫黑 #060714 基底＋电青 #00F0FF / 洋红 #FF2E93 霓虹光效、CRT 扫描线、体素强晶边描线与蓝图扫描带。",
    bg_rgb=(0.024, 0.027, 0.078),
    default_accent="#00F0FF",
    scrim_rgb=(0.024, 0.027, 0.078),
    star_count=55,
    point_cloud_defaults={"pointSize": 3.8, "feather": 2.2, "glow": 0.55},
    voxel_defaults={"voxelSize": 0.025, "maxVoxels": 18000, "effects": ["block_edge_glow", "scanline_blueprint"]},
    wargame_defaults={"mapTheme": "topo_night"},
    post_fx=["scanlines", "vignette"],
)))

# 3. Eastern Ink Wash (水墨宣纸)
register_style(BaseStylePlugin(StyleProfile(
    style_id="ink_wash",
    display_name="东方水墨玄雅风",
    description="墨韵深青灰 #11151C 基底＋朱砂红 #DC2626 / 玉白 #E2E8F0 点缀、克制辉光与水墨暗角留白，适合中国历史与哲学纪录片。",
    bg_rgb=(0.067, 0.082, 0.110),
    default_accent="#DC2626",
    scrim_rgb=(0.067, 0.082, 0.110),
    star_count=18,
    point_cloud_defaults={"pointSize": 4.2, "feather": 2.6, "glow": 0.28},
    voxel_defaults={"voxelSize": 0.025, "maxVoxels": 18000, "effects": ["ambient_mist", "sunbeam_shafts"]},
    wargame_defaults={"mapTheme": "topo_night"},
    post_fx=["vignette"],
)))

# 4. Medieval Parchment Chronicle (古典史书羊皮卷)
register_style(BaseStylePlugin(StyleProfile(
    style_id="parchment_chronicle",
    display_name="古典史书羊皮卷风",
    description="暗古铜棕 #17120C 基底＋琥珀鎏金 #EAB308、柔和火光边缘反射与古典暗角，适合编年史、考古与帝国志。",
    bg_rgb=(0.090, 0.071, 0.047),
    default_accent="#EAB308",
    scrim_rgb=(0.090, 0.071, 0.047),
    star_count=24,
    point_cloud_defaults={"pointSize": 4.0, "feather": 2.0, "glow": 0.36},
    voxel_defaults={"voxelSize": 0.025, "maxVoxels": 18000, "effects": ["rim_firelight", "sunbeam_shafts", "ambient_mist"]},
    wargame_defaults={"mapTheme": "topo_night"},
    post_fx=["vignette"],
)))

# 5. Engineering Blueprint CAD (工业蓝图风)
register_style(BaseStylePlugin(StyleProfile(
    style_id="blueprint_cad",
    display_name="工业工程蓝图风",
    description="普鲁士深蓝 #081A33 基底＋纯白/工程青 #38BDF8 线条、全屏工程方格网＋体素激光扫描带，适合科普拆解与机械/建筑解析。",
    bg_rgb=(0.031, 0.102, 0.200),
    default_accent="#38BDF8",
    scrim_rgb=(0.031, 0.102, 0.200),
    star_count=12,
    point_cloud_defaults={"pointSize": 3.4, "feather": 1.6, "glow": 0.32},
    voxel_defaults={"voxelSize": 0.025, "maxVoxels": 18000, "effects": ["scanline_blueprint", "block_edge_glow"]},
    wargame_defaults={"mapTheme": "topo_night"},
    post_fx=["blueprint_grid"],
)))
