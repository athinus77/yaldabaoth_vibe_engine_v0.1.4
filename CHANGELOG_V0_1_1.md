# 亚达巴多-vibe引擎v0.1.1 修改记录

## 版本定位
- **版本号**：`v0.1.1`（在 `v0.1` 全 AI / 全软件安全审计版基础上升级剧本与 3D 场景建模联动规范）

## 核心升级
1. **全新三层结构化场景剧本规范（对象分离 → 主体突出 → 关系与交互）**
   - 写入 `docs/ai_video_production_workflow.md`、`AGENTS.md` 及全软件 AI 规则适配器（`opencode.json`、`.agent/rules/yaldabaoth.md`、`GEMINI.md`、`CLAUDE.md`、`.cursorrules`、`.windsurfrules`、`.clinerules`、`.goosehints`）。
   - **① 对象分离（`layers` / `objects`）**：每个场景必须先逐一拆解出所有独立出现的对象（如 `太一`、`水面`；或 `犹大`、`耶稣`）。
   - **② 主体标注与显眼视觉特征（`subject` + `subject_highlight`）**：明确指定本场视觉主体（如犹大与耶稣交谈，主体为 `犹大`），并为主体配置放大（`scale_boost`）、提亮（`brightness_boost`）、粒子增强（`size_boost`）、3D 实体光圈/光环（`halo_ring`：`crown` / `ground_ring` / `double_orbit`）及非主体微压暗（`dim_others`）。
   - **③ 对象关系与交互建模（`interactions`）**：在剧本中显式规划对象间的交互关系及其具象几何形式（如“太一凝视水面 → `light_beam` 一道光柱 + `ripple_ring` 水面涟漪”），并直接反馈到 3D 场景建模。
2. **新增 3D 交互与主体光环建模引擎（`scripts/scene_graph/interaction_builder.py`）**
   - 内置 `build_subject_halo()` 与 `build_interaction_cloud()`，支持 5 种可动画化的 3D 点云交互原语：`light_beam`（凝视光柱/神圣光束）、`energy_arc`（交谈/神启能量弧）、`ripple_ring`（水面涟漪/圣言波纹）、`chain_bind`（执政官束缚锁链）、`orbit_stream`（环绕星流）。
3. **场景合成器与渲染管线全链路打通**
   - 升级 `scripts/scene_graph/compositor.py`、`scripts/pointcloud/renderer.py`、`scripts/voxel/renderer.py`：自动读取场景的 `subject`、`subject_highlight` 与 `interactions`，实时反馈到 3D 点云与体素渲染画面。
   - 升级 `scripts/scene_graph/schema.py`：新增 `subject` 与 `interactions` 合法性校验。
