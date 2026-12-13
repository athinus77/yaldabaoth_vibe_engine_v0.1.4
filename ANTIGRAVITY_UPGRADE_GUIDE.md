# 本地使用 OpenSpec + Antigravity 升级 Vibe Engine v7.0 实操指南

## 1. 解压与目录合并（Windows 本地）
1. 先解压你的基础引擎压缩包 `vibe_beat_sync_unified_engine_v6_3_style_sdk.zip` 到本地工作目录，例如：`D:\Projects\vibe_engine_v7\`。
2. 将本 SDD 规范压缩包 `vibe_engine_v7_sdd_specs.zip` 直接解压覆盖到同一根目录，使目录包含：
   - `openspec/project.md`
   - `openspec/specs/01-...` 至 `08-...`
   - `openspec/changes/v7-unified-engine/{proposal.md, design.md, tasks.md}`
   - `requirements_v7.txt`
   - `ANTIGRAVITY_UPGRADE_GUIDE.md`
3. 安装 v7.0 Python 依赖（建议新建虚拟环境）：
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements_v7.txt
   ```
   *(确保本地已安装 `ffmpeg` 并加入系统 PATH)*

## 2. 使用 Antigravity 按 Phase 推进（防跑偏最佳实践）
**切忌**一次性让 AI 写完整个引擎！请严格按 `openspec/changes/v7-unified-engine/tasks.md` 分 7 个 Phase 逐阶段执行，每阶段结束立刻运行 `pytest` 与 Demo 验收。

### 通用开场提示词（复制到 Antigravity 对话框）
> 请先完整阅读 `openspec/project.md`、`openspec/changes/v7-unified-engine/design.md` 与 `openspec/changes/v7-unified-engine/tasks.md`。
> 严格遵循 SDD 规范，不要破坏现有 `scripts/`、`assets/elements/` 与 `docs/`。现在我们只执行 **Phase 1（M1）**，请先对照 `openspec/specs/01-ecs-scene-graph/spec.md` 完成 1.1~1.6 的代码与 `pytest tests/test_ecs.py`，跑通测试并汇报结果，不要提前进入 Phase 2。

### 后续各阶段接力提示词模板
- **Phase 2（双后端统一渲染：GPU + 云端软渲染回退）**：
  > Phase 1 已验收通过。现在请阅读 `openspec/specs/02-rendering-3d-2d/spec.md`，完成 `tasks.md` 中 **Phase 2（2.1~2.6）**，实现 `IRenderBackend`、`ModernGLBackend`（GPU）与 `PyCairoSoftwareBackend`（无 GPU 云端沙盒回退，严格 Lazy Import），跑通 `demos/demo_01_render_showcase.py` 和 `pytest tests/test_render.py`（含 `--backend software` 测试）。
- **Phase 3（光照与后处理）**：
  > 请阅读 `openspec/specs/03-lighting-materials-postfx/spec.md`，完成 **Phase 3（3.1~3.5）**，实现 4 类光源、PCF 软阴影、HDR Bloom、体积光并与 `scripts/styles/` 联动，支持数字键 1~5 实时切换风格。
- **Phase 4（3D/2D 物理）**：
  > 请阅读 `openspec/specs/04-physics-collision/spec.md`，完成 **Phase 4（4.1~4.5）**，先实现零依赖 `LitePhysicsBackend` 与 `VoxelChunkCollider`、触发器和鼠标射线拾取，跑通 `pytest tests/test_physics.py`。
- **Phase 5（输入、玩家控制与 UI/HUD）**：
  > 请阅读 `openspec/specs/05-input-player-controller/spec.md` 和 `openspec/specs/06-ui-hud-interaction/spec.md`，完成 **Phase 5（5.1~5.6）**，实现 5 套玩家控制器和 9 类高清中文 UI 控件及双模 HUD，跑通 `demo_02` 与 `demo_03`。
- **Phase 6（音频、双模录制、检视器与打包）**：
  > 请阅读 `openspec/specs/07-audio-beat-sequencer/spec.md` 和 `openspec/specs/08-scripting-events-packaging/spec.md`，完成 **Phase 6（6.1~6.6）**，实现 3D 音频、确定性 GPU→FFmpeg 录制、`F12` 调试检视器与 `demo_04` 终极双模验收，并运行全量 `pytest tests/`。

- **Phase 7（跨平台导出：3D HTML5 游戏 + Windows/Linux 可执行程序）**：
  > 请阅读 `openspec/specs/09-cross-platform-web-and-native-export/spec.md`，完成 **Phase 7（7.1~7.6）**，实现零外网依赖的单文件 3D WebGL2 HTML5 游戏导出器（可在 Gemini Canvas 直接试玩）、Windows/Linux 轻量原生壳与 PyInstaller 打包器以及 GitHub Actions 自动双平台构建模板，跑通 `pytest tests/test_exporter.py`。

## 3. 验收里程碑速查
- **M1 验收**：85 个 v6.3 资产全部无报错加载进 ECS World。
- **M2 验收**：窗口 60+ FPS 同时渲染高清体素、点云、PBR 模型与 2D 兵棋地图。
- **M3 验收**：圣火点光源动态照亮石柱并投射软阴影，数字键 `1~5` 一键换肤。
- **M4 验收**：玩家被体素方块精确阻挡，走入触发区弹交互提示，鼠标可点选 3D 物体。
- **M5 验收**：主菜单按钮、风格下拉框、血条、FPS/TPS/RTS 视角切换全部丝滑可用。
- **M6 验收**：同一套圣火神殿既能 `play` 游玩漫游，又能按 `F9` 录片或 `render` 离线导出 24fps 节拍成片。
- **M7 验收**：同一份 `.vgame.json` 在 Gemini 网页端或本地均可 3 秒导出单文件 3D HTML5 游戏直接浏览器/Canvas 试玩，并支持本地直出或 GitHub Actions 一键生成 Windows `.exe` 与 Linux 可执行程序。

## 4. 本地验证 Gemini 网页版云端兼容性（关键命令）
升级完成后，在本地执行以下命令即可模拟“无 GPU / Gemini 网页版沙盒”环境验证能否直接出片：
```powershell
python -m engine.cli render --timeline src/generated/timeline.json --backend software --output out/cloud_compat_test.mp4
```
只要该命令在纯 CPU 软件后端下顺利生成 MP4，且不触发任何 `moderngl`/`glfw`/`pybullet` 导入错误，你把打包好的 v7.0 引擎压缩包传到 Gemini 网页版就能 100% 直接生成视频。
