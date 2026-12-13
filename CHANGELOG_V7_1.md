# Vibe Beat-Sync Engine v7.1 (Clean Edition)

## What's New in v7.1
1. **3D Point-Cloud Lighting & Volumetric Engine Upgrade (`scripts/pointcloud/renderer.py`)**
   - Native 3D `point_light` (distance attenuation + beat-synced star flare) and `area_light` (directional diffuse illumination + canopy wash) support.
   - `cairo.OPERATOR_SCREEN` compositing so per-scene style backgrounds (`parchment_chronicle`, `epic_sacred_cosmos`, etc.) shine cleanly through point clouds.
2. **Script Parser Enhancements (`scripts/scene_graph/parse_v6_script.py`)**
   - Native parsing of `风格预设：` (per-scene Style SDK switching) and `光源设计：` (`point_light` / `area_light` blocks).
   - Native `random_character(<style>)` token resolution (e.g., `random_character(希伯来)`, `random_character(middle_eastern)`, `random_character()`).
3. **5 New Sacred / Gnostic Point-Cloud Elements (`assets/elements/`)**
   - `luminous_cloud_canopy`, `mortal_shell_husk`, `silver_coins_stack`, `thirteenth_star_core`, `twelve_archons_ring` (generator: `scripts/scene_graph/seed_judas_elements.py`).
4. **35 Multicultural Character Models — 3D Point-Cloud + 2D Pixel-Art (`assets/elements/` & `assets/sprites/characters/`)**
   - 5 cultural styles × 7 archetypes each: `middle_eastern` (中东), `hebrew` (希伯来), `european` (欧洲), `east_asian` (东亚), `indian` (印度).
   - Every character includes a 3,170–4,740 pt 3D point cloud (`.npz` + `.meta.json`) and a 32×48 RGBA pixel sprite + 4-frame animated spritesheet (`128×48`).
5. **Random Character Selector (`engine/assets/character_pool.py` + `assets/character_pool.json`)**
   - `CharacterPool.pick_random(style=..., count=..., modality="point_cloud"|"pixel"|"both", seed=...)`
   - `CharacterPool.pick_balanced(per_style=1, modality="both", seed=...)`
   - CLI: `python3 engine/assets/character_pool.py --style 希伯来 --count 3 --modality both`

## Clean Edition Guarantees
- Zero pre-rendered videos (`out/` excluded)
- Zero BGM audio files (`public/music/` excluded)
- Zero project-specific scripts or timelines (`data/script.json`, `src/generated/timeline.json` excluded)
- Zero Python bytecode caches (`__pycache__`, `*.pyc` excluded)
