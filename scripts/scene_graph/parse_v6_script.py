#!/usr/bin/env python3
"""
Generic Parser for AI-Generated v6.0 / v6.3 Composable Scripts (docs/ai_script_writing_spec.md).

Parses standard v6.0/v6.3 script text containing:
  - 风格预设：... (optional per-scene Style SDK preset)
  - 场景设计：...
  - 场景元素与动效：
    - <layer_id> | <element_id> | <category> | <motion> | pos=<x,y,z> scale=<s> | <复用|新建> | <desc>
  - 光源设计：
    - <light_id> | <point_light|area_light> | color=#RRGGBB | pos=<x,y,z> | intensity=<i> radius=<r> [size=<w,h> normal=<nx,ny,nz>] | <desc>

Outputs:
  1. Validated data/script.json with native `layers[]`, `lights[]`, and per-scene `style`.
  2. A clean report of reused vs. missing elements and parsed 3D lights.

Usage:
  python3 scripts/scene_graph/parse_v6_script.py my_script.txt --out data/script.json --bpm 80
"""
import argparse
import json
import re

_RAND_CHAR_RE = re.compile(r"^random_char(?:acter)?(?:\(([^)]*)\))?$", re.IGNORECASE)
_CHAR_POOL_SINGLETON = None


def _resolve_random_character_token(element_id: str) -> str:
    global _CHAR_POOL_SINGLETON
    m = _RAND_CHAR_RE.match(element_id.strip())
    if not m:
        return element_id
    if _CHAR_POOL_SINGLETON is None:
        from engine.assets.character_pool import CharacterPool
        _CHAR_POOL_SINGLETON = CharacterPool()
    raw_arg = (m.group(1) or "").strip()
    style = raw_arg if raw_arg else None
    picked = _CHAR_POOL_SINGLETON.pick_random(style=style, count=1, modality="point_cloud")
    return picked["element_id"]

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

from scene_graph.asset_store import ElementAssetStore
from scene_graph.schema import validate_scene_assembly


def _parse_transition(raw: str) -> str:
    t = (raw or "").lower()
    if "voxel_drop_stack" in t or "天降筑城" in t:
        return "voxel_drop_stack"
    if "voxel_layer_print" in t or "逐层打印" in t:
        return "voxel_layer_print"
    if "voxel_explode_assemble" in t or "炸裂重组" in t:
        return "voxel_explode_assemble"
    if "voxel_flip_construct" in t or "翻转筑形" in t:
        return "voxel_flip_construct"
    if "voxel_vortex_coalesce" in t or "旋涡凝块" in t:
        return "voxel_vortex_coalesce"
    if "fly-through" in t or "穿行" in t:
        return "flythrough"
    if "burst" in t or "爆炸" in t:
        return "burst"
    if "flip" in t or "翻转" in t:
        return "flip"
    if "morph" in t or "流形" in t:
        return "morph"
    return "flythrough"


def _parse_transform(tok: str) -> dict:
    tr = {"pos": [0.0, 0.0, 0.0], "rot_deg": [0.0, 0.0, 0.0], "scale": 1.0}
    m_pos = re.search(r"pos\s*=\s*([-\d.,]+)", tok)
    if m_pos:
        vals = [float(x) for x in m_pos.group(1).split(",") if x.strip()]
        if len(vals) == 3:
            tr["pos"] = vals
    m_rot = re.search(r"rot\s*=\s*([-\d.,]+)", tok)
    if m_rot:
        vals = [float(x) for x in m_rot.group(1).split(",") if x.strip()]
        if len(vals) == 3:
            tr["rot_deg"] = vals
    m_sc = re.search(r"scale\s*=\s*([-\d.]+)", tok)
    if m_sc:
        tr["scale"] = float(m_sc.group(1))
    return tr


def _parse_lights(blk: str) -> list:
    lights = []
    m_lt = re.search(r"光源设计：\s*\n((?:\s*-\s+.+\n?)+)", blk)
    if not m_lt:
        return lights
    for line in m_lt.group(1).splitlines():
        line = line.strip()
        if not line.startswith("-"):
            continue
        parts = [p.strip() for p in line[1:].split("|")]
        if len(parts) < 5:
            continue
        light_id = parts[0]
        light_type = parts[1].lower()
        if light_type not in ("point_light", "area_light"):
            continue
        joined = " ".join(parts[2:])
        m_col = re.search(r"color\s*=\s*(#[0-9A-Fa-f]{6})", joined)
        color = m_col.group(1) if m_col else "#FFFFFF"

        pos = [0.0, 0.2, 0.0]
        m_pos = re.search(r"pos\s*=\s*([-\d.,]+)", joined)
        if m_pos:
            vals = [float(x) for x in m_pos.group(1).split(",") if x.strip()]
            if len(vals) == 3:
                pos = vals

        m_int = re.search(r"intensity\s*=\s*([-\d.]+)", joined)
        intensity = float(m_int.group(1)) if m_int else 1.0

        m_rad = re.search(r"radius\s*=\s*([-\d.]+)", joined)
        radius = float(m_rad.group(1)) if m_rad else 1.0

        entry = {
            "id": light_id,
            "type": light_type,
            "color": color,
            "pos": pos,
            "intensity": intensity,
            "radius": radius,
        }
        if light_type == "area_light":
            m_sz = re.search(r"size\s*=\s*([-\d.,]+)", joined)
            if m_sz:
                vals = [float(x) for x in m_sz.group(1).split(",") if x.strip()]
                if len(vals) == 2:
                    entry["size"] = vals
            else:
                entry["size"] = [1.8, 1.0]
            m_norm = re.search(r"normal\s*=\s*([-\d.,]+)", joined)
            if m_norm:
                vals = [float(x) for x in m_norm.group(1).split(",") if x.strip()]
                if len(vals) == 3:
                    entry["normal"] = vals
            else:
                entry["normal"] = [0.0, -1.0, 0.0]
        lights.append(entry)
    return lights


def parse_v6_script_text(raw: str, bpm: float = 80.0, bgm_file: str = "music/bgm.mp3", title: str = "Untitled v6 Project"):
    current_act = ""
    scenes = []
    blocks = re.split(r"\n(?=\[分镜\d+\s*\|\s*\d+拍|第[一二三四五六七八九十\d]+幕)", raw)

    for blk in blocks:
        blk = blk.strip()
        if not blk:
            continue
        m_act = re.match(r"^(第[一二三四五六七八九十\d]+幕[^\n（(]*)", blk)
        if m_act:
            current_act = m_act.group(1).strip()
            continue
        m_head = re.match(r"^\[分镜(\d+)\s*\|\s*(\d+)拍([^\]]*)\]", blk)
        if not m_head:
            continue

        sc_num = int(m_head.group(1))
        beats = int(m_head.group(2))

        def grab(key: str, default: str = "") -> str:
            m = re.search(rf"^{key}：(.+)$", blk, re.MULTILINE)
            return m.group(1).strip() if m else default

        headline = grab("大字文案")
        subline = grab("副文案")
        highlight = grab("重点词")
        accent = grab("风格色", "#F59E0B")
        style_preset = grab("风格预设", "")
        model_type_raw = grab("模型类型", "point_cloud")
        scene_design = grab("场景设计")
        trans_type = _parse_transition(grab("3D转场", "Deep-Space Fly-Through"))
        cam_raw = grab("3D运镜", "深空俯冲环绕")

        visual_type = "voxel_3d" if ("voxel_3d" in model_type_raw and "point_cloud" not in model_type_raw) else "point_cloud"

        # Parse bullet lines under 场景元素与动效：
        layers = []
        m_el = re.search(r"场景元素与动效：\s*\n((?:\s*-\s+.+\n?)+)", blk)
        if m_el:
            for line in m_el.group(1).splitlines():
                line = line.strip()
                if not line.startswith("-"):
                    continue
                parts = [p.strip() for p in line[1:].split("|")]
                if len(parts) < 4:
                    continue
                layer_id, element_id, category, motion = parts[0], parts[1], parts[2], parts[3]
                element_id = _resolve_random_character_token(element_id)
                transform = _parse_transform(parts[4]) if len(parts) >= 5 else {"pos": [0, 0, 0], "rot_deg": [0, 0, 0], "scale": 1.0}
                layers.append({
                    "layer_id": layer_id,
                    "element_id": element_id,
                    "category": category,
                    "motion": motion,
                    "transform": transform,
                })

        lights = _parse_lights(blk)

        yaw_from = -30.0 if (sc_num % 2 == 1) else 30.0
        yaw_to = 22.0 if (sc_num % 2 == 1) else -22.0
        param_key = "voxel" if visual_type == "voxel_3d" else "point_cloud"
        vp_inner = {
            "transitionType": trans_type,
            "accent": accent,
            "seed": 600 + sc_num,
            "pointSize": 4.0,
            "feather": 2.0,
            "glow": 0.4,
            "yawFrom": yaw_from,
            "yawTo": yaw_to,
            "pitchFrom": 14.0 if sc_num % 3 == 0 else 7.0,
            "pitchTo": 7.0 if sc_num % 3 == 0 else 14.0,
            "camDistFrom": 3.45,
            "camDistTo": 2.48,
            "layers": layers,
        }
        if lights:
            vp_inner["lights"] = lights

        sc_obj = {
            "id": f"v6_s{sc_num:02d}",
            "sceneNum": sc_num,
            "act": current_act,
            "beats": beats,
            "origBeats": beats,
            "buildEndBeat": float(beats),
            "headline": headline,
            "subline": subline,
            "highlight": highlight,
            "accent": accent,
            "sceneDesign": scene_design,
            "transition": "平滑叠化",
            "camera": cam_raw,
            "visual_type": visual_type,
            "visual_params": {param_key: vp_inner},
        }
        if style_preset:
            sc_obj["style"] = style_preset
        scenes.append(sc_obj)

    scenes.sort(key=lambda s: s["sceneNum"])
    return {
        "meta": {
            "title": title,
            "fps": 24,
            "width": 1280,
            "height": 720,
            "bpm": bpm,
            "offsetSec": 0.0,
            "bgmFile": bgm_file,
            "autoDetectBeats": False,
        },
        "scenes": scenes,
    }


def main():
    ap = argparse.ArgumentParser(description="Parse v6.0/v6.3 composable script txt into data/script.json")
    ap.add_argument("script_txt")
    ap.add_argument("--out", default="data/script.json")
    ap.add_argument("--bpm", type=float, default=80.0)
    ap.add_argument("--bgm", default="music/bgm.mp3")
    ap.add_argument("--title", default="Vibe v6 Composable Project")
    args = ap.parse_args()

    raw = Path(args.script_txt).read_text(encoding="utf-8")
    payload = parse_v6_script_text(raw, bpm=args.bpm, bgm_file=args.bgm, title=args.title)

    store = ElementAssetStore()
    reused, missing = set(), set()
    pt_lights, area_lights = 0, 0
    for sc in payload["scenes"]:
        vp = sc["visual_params"]
        cfg = vp.get("point_cloud") or vp.get("voxel") or {}
        res = validate_scene_assembly(cfg, store=store, strict=False)
        for l in cfg.get("layers", []):
            eid = l["element_id"]
            if store.exists(eid):
                reused.add(eid)
            else:
                missing.add(eid)
        for lt in cfg.get("lights", []):
            if lt.get("type") == "point_light":
                pt_lights += 1
            elif lt.get("type") == "area_light":
                area_lights += 1
        for w in res["warnings"]:
            print(f"[warn] {sc['id']}: {w}")

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[ok] Parsed {len(payload['scenes'])} scenes -> {out_p}")
    print(f"     3D Lights: {pt_lights} point_light + {area_lights} area_light")
    print(f"     Reused elements ({len(reused)}): {sorted(reused)}")
    print(f"     New elements to build ({len(missing)}): {sorted(missing)}")


if __name__ == "__main__":
    main()
