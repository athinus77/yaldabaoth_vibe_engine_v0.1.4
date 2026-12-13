# Vibe Beat-Sync Engine v7.3 (Compact & Reusable Clean Edition)

## What's New in v7.3
1. **Parametric Variant & Model Reuse Architecture (`scripts/scene_graph/asset_store.py`)**
   - Added `ElementAssetStore.save_variant()` supporting zero-`.npz` virtual variants (`encoding: "variant_ref"`) that reference a shared `variant_of` base geometry + smooth `palette_remap` color remapping + lightweight `addons` accessory overlays (`~0.6 KB` per variant instead of `~90 KB`).
   - Refactored all 4 Pleroma Luminaries (`luminary_harmozel`, `luminary_oroiael`, `luminary_daveithai`, `luminary_eleleth`) to reuse a single shared `luminary_base_deity` + tiny signature addons (`addon_harmozel_scepter`, `addon_oroiael_astrolabe`, `addon_daveithai_seed`, `addon_eleleth_star`), eliminating 100% of recolor duplication.
2. **Compact `q16_u8` Point-Cloud Quantization (`scripts/scene_graph/asset_store.py`)**
   - Upgraded `save_element()` / `load_element()` to store `xyz` as `uint16` normalized to `[bounds_min, bounds_max]` + `rgb` as `uint8` + `size` as `uint8` (10 bytes/pt vs 28 bytes/pt raw), transparently dequantizing to `float32` on load while remaining 100% backward-compatible with legacy float32 `.npz` files.
   - Re-encoded all 150 `.npz` geometry assets via `scripts/scene_graph/optimize_asset_store.py`, shrinking `assets/elements/` from **8.0 MB down to ~3.1 MB** with zero perceptible visual loss.
3. **Upload & Quota Headroom**
   - Total clean engine zip dropped from **10.10 MB (v7.2)** down to **~5.0 MB (v7.3)** — keeping massive safety margin well below Gemini web upload limits and remote sandbox quotas.
