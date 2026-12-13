# 亚达巴多-vibe引擎v0.1.2 修改记录

## 版本定位
- **版本号**：`v0.1.2`（新增 16 个通用神话与宇宙原型 3D/2D 素材包，并修复三层交互建模色彩广播边界问题）

## 核心变更
1. **新增 16 个高复用 3D 点云 + 2D 像素通用原型素材（`scripts/scene_graph/seed_mythic_archetypes.py`、`assets/mythic_archetypes_catalog.json`）**
   - **8 个紧凑 `q16_u8` 3D 基础模型**：`mirror_water_plane`（静水面镜）、`winged_balance_guardian`（双翼天平守护神）、`radiant_solar_sovereign`（日轮光辉尊者）、`abyssal_crimson_serpent`（深渊赤蛇）、`golden_sacred_tree`（黄金圣树）、`ruby_forbidden_berry`（红玉禁果）、`radiant_chimera_beast`（灵光奇美拉神兽）、`layered_cosmos_spire`（多层宇宙星塔）。
   - **8 个零 `.npz` 参数化复用变体（`save_variant`）**：`celestial_golden_serpent`（天界金蛇，复用 `abyssal_crimson_serpent` 几何体）+ 7 尊美德神尊原型变体（`deity_ember_courage`、`deity_emerald_justice`、`deity_sapphire_insight`、`deity_cyan_wisdom`、`deity_violet_truth`、`deity_azure_sovereign`、`deity_obsidian_vitality`，全部复用 `luminary_base_deity`）。
   - **16 张对应 2D 像素精灵图**（`assets/sprites/mythic_archetypes/`）。
2. **修复 `scripts/scene_graph/interaction_builder.py` 色彩数组维度广播缺陷**
   - 修复 `build_subject_halo()` 与 `build_interaction_cloud()` 在合成多对象点云时的 RGB 行数广播不对齐问题，已通过全片长渲染验证。
3. **资产库与纯净版体积基准**
   - 3D 模型总数达到 **170 个**（158 个紧凑 `q16_u8` `.npz` + 12 个零 `.npz` 变体），2D 像素精灵达到 **134 张**。
