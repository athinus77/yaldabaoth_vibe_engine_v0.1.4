# Change Proposal: 将 Vibe Beat-Sync v6.3 升级为 v7.0 双模 2D/3D 游戏与视频引擎

## Why（改造动机）
v6.3 已具备优秀的程序化资产库（85 个 3D 元素）、`HDVoxelGrid` 高清无缝体素标准、羽化点云、暗夜兵棋与 `Style SDK`，但其底层基于 CPU PyCairo 逐帧离屏绘制，存在三大局限：
1. **无法实时交互**：缺少 GPU 实时渲染、实时多光源/阴影、物理碰撞、玩家控制与可点击 UI 按钮，无法直接作为游戏引擎使用。
2. **渲染吞吐受限**：复杂体素与点云在 CPU 端难以突破 20 FPS，且缺少 PBR、Bloom、SSAO 等现代 3D 引擎标准光影。
3. **游戏与视频割裂**：无法让用户在 3D 历史/奇幻场景中自由漫游或游玩，再一键录制为电影级节拍视频。

## What Changes（核心升级范围）
在不破坏 v6.3 任何现有资产与工作流的前提下，新增 `engine/` 双模核心层：
- **核心架构**：ECS 实体组件系统 + 3D/2D 层级场景图 + 双模主循环（`REALTIME_GAME` / `OFFLINE_VIDEO`）+ `v6_adapter` 兼容层。
- **GPU 统一渲染**：ModernGL (OpenGL 3.3+) 实例化高清体素、GPU 发光点云、PBR 网格、2D 精灵/瓦片、PyCairo 矢量/兵棋纹理桥接。
- **光影与后处理**：方向光/点光源/聚光灯/半球光、PCF 软阴影、PBR/赛璐璐/全息着色器、HDR Bloom + ACES + 体积光，并与 `Style SDK` 深度联动。
- **物理系统**：3D/2D 固定步长物理（`PyBullet` + 零依赖 `LitePhysicsBackend`）、`VoxelChunkCollider`、触发器、射线拾取、物理粒子。
- **玩家控制与 UI**：动作映射 `InputManager`、5 套内置控制器（FPS/TPS/RTS兵棋/2D/FreeCam）、9 类响应式中文 UI 控件（按钮/滑条/菜单/对话/双模 HUD）。
- **音频与视频桥接**：3D 空间音频、`BeatClock`、确定性 GPU FBO → FFmpeg 录制管线、事件总线、存档、Dev Inspector 与独立打包。

- **全平台游戏导出（Spec 09）**：新增 `WebHTML5Exporter`（零外网单文件 3D/2D WebGL2 HTML5 游戏，支持直接在 Gemini 网页端制作并在 Canvas 实时试玩）、`WindowsExporter`（WebView2 轻量 `.exe` 与 PyInstaller 原生 `.exe`）、`LinuxExporter`（ELF/AppImage）及 GitHub Actions 双平台自动云编译工作流。

## Impact & Non-Breaking Guarantee
- 现有 `scripts/`、`assets/elements/`、`docs/` 全部原样保留并被 `engine/compat/` 复用。
- 旧命令 `python3 scripts/render_video.py` 继续可用，同时新增 `python3 -m engine.cli` 统一入口。
