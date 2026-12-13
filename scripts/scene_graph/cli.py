#!/usr/bin/env python3
"""
Human & AI CLI for Composable 3D Scene-Graph & Reusable Element Library.

Usage:
  python3 scripts/scene_graph/cli.py seed
  python3 scripts/scene_graph/cli.py list [--category architecture]
  python3 scripts/scene_graph/cli.py search flame
  python3 scripts/scene_graph/cli.py inspect stone_altar_base
  python3 scripts/scene_graph/cli.py validate data/scene_assembly_demo.json
"""
import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

from scene_graph.asset_store import ElementAssetStore, seed_starter_elements
from scene_graph.schema import validate_scene_assembly


def main():
    parser = argparse.ArgumentParser(description="Vibe Engine Composable 3D Element & Scene-Graph CLI")
    parser.add_argument("--store", default=None, help="Optional custom assets/elements directory")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("seed", help="Seed starter atomic reusable 3D elements into assets/elements/")

    p_list = sub.add_parser("list", help="List all saved reusable elements")
    p_list.add_argument("--category", default=None)
    p_list.add_argument("--tag", default=None)

    p_search = sub.add_parser("search", help="Search reusable elements by keyword")
    p_search.add_argument("query")

    p_insp = sub.add_parser("inspect", help="Show full metadata & bounding box of an element")
    p_insp.add_argument("element_id")

    p_val = sub.add_parser("validate", help="Validate a scene assembly JSON against engineering rules")
    p_val.add_argument("json_path")

    args = parser.parse_args()
    store = ElementAssetStore(args.store)

    if args.cmd == "seed":
        ids = seed_starter_elements(store)
        print(f"[ok] Seeded {len(ids)} reusable atomic elements into {store.store_dir}:")
        for eid in ids:
            m = store.get_meta(eid)
            print(f"  - {eid:24s} | {m['category']:14s} | motion={m['default_motion']:16s} | pts={m['point_count']}")

    elif args.cmd == "list":
        items = store.list_elements(category=args.category, tag=args.tag)
        print(f"Total elements: {len(items)}")
        for m in items:
            print(f"  - {m['element_id']:24s} | {m['category']:14s} | default_motion={m['default_motion']:16s} | {m.get('description','')}")

    elif args.cmd == "search":
        items = store.search_elements(args.query)
        print(f"Matched {len(items)} elements for '{args.query}':")
        for m in items:
            print(f"  - {m['element_id']:24s} | {m['category']:14s} | default_motion={m['default_motion']:16s} | {m.get('description','')}")

    elif args.cmd == "inspect":
        m = store.get_meta(args.element_id)
        print(json.dumps(m, ensure_ascii=False, indent=2))

    elif args.cmd == "validate":
        data = json.loads(Path(args.json_path).read_text(encoding="utf-8"))
        scenes = data.get("scenes", [data])
        total_err = 0
        for sc in scenes:
            # Support both direct assembly dict and full script.json scene wrapper
            cfg = sc
            if "visual_params" in sc:
                vp = sc["visual_params"]
                cfg = vp.get("point_cloud") or vp.get("voxel") or sc
            if "layers" not in cfg:
                continue
            res = validate_scene_assembly(cfg, store=store, strict=False)
            sid = sc.get("id", sc.get("scene_id", "scene"))
            print(f"[validate] {sid}: {len(res['errors'])} errors, {len(res['warnings'])} warnings")
            for e in res["errors"]:
                print(f"  ERROR: {e}")
                total_err += 1
            for w in res["warnings"]:
                print(f"  WARN : {w}")
        sys.exit(1 if total_err else 0)


if __name__ == "__main__":
    main()
