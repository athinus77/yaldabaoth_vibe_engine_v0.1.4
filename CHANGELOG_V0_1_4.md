# 亚达巴多-vibe引擎 v0.1.4 更新日志（公开发布版）

## 新增功能
- **按秒精确控制构建与运镜停留 (`buildSec` & `camEndSec`)**：
  - 在 `scripts/pointcloud/renderer.py` 与 `scripts/voxel/renderer.py` 中新增原生 `buildSec` 与 `camEndSec` 字段（向后兼容旧版按节拍 `buildBeats` 与全段运镜逻辑）。
  - 当设置 `buildSec: 6.0` 且 `camEndSec: 6.0`（配合约 `8.0s` 单场景时长）时：
    - `0.0s -> 6.0s`：3D 点云/体素从 0% 平滑构建至 100%，同时镜头（`yaw`、`pitch`、`roll`、`camDist`）匀速完成全部视角移动并回正（`roll -> 0°`）。
    - `6.0s -> ~8.0s`：模型与镜头完全静止停留约 2 秒，让观众清晰阅读字幕与观察场景主体后，再平滑切换至下一场景。
- **兼容性与资产保持**：
  - 延续 v0.1.3 公开发布版的全局 3D 自动取景防越界（`autoFrame=True`）、v0.1.1 三层结构化建模规范、170 项 3D 模型与 134 项 2D 像素精灵（全部采用通用原型命名，无任何个人设定或隐私信息）。
