# Vibe Engine v7.0 — 双模统一 2D/3D 游戏与节拍视频引擎（OpenSpec 项目宪章）

## 1. 项目愿景与定位
将现有的 **Vibe Beat-Sync Unified Engine v6.3**（纯离线 PyCairo/FFmpeg 节拍视频渲染引擎）升级为 **完整、成熟、GPU 加速的双模 2D/3D 引擎（Vibe Engine v7.0）**，使其同时胜任：
1. **实时交互游戏引擎（`RuntimeMode.REALTIME_GAME`）**：支持 60+ FPS 实时 3D/2D 渲染、动态光照与阴影、刚体/体素/2D 物理碰撞、玩家控制（FPS/TPS/俯视角RTS/2D平台）、完整 UI 控件（按钮/菜单/HUD/对话）、3D 空间音频与事件脚本。
2. **确定性节拍视频引擎（`RuntimeMode.OFFLINE_VIDEO`）**：100% 向下兼容 v6.3 资产与工作流（85 个 `assets/elements/*.npz`、`HDVoxelGrid`、`point_cloud`、`wargame_map`、`mg_vector`、`timeline.json`、`Style SDK`），利用同一套 GPU 渲染管线确定性输出高画质 24/60fps 节拍同步视频，并支持“把游戏关卡直接录制成电影级视频”或“走进视频场景实时漫游”。

## 2. 技术栈与核心依赖（Windows 本地 Antigravity 友好）
- **核心语言**：Python 3.11+（无缝复用全部 v6.3 脚本与 NumPy 体素/点云算法，AI 代码生成与调试效率极高）。
- **实时 GPU 渲染后端**：`moderngl`（OpenGL 3.3+ Core Profile）+ `glfw`（窗口、上下文与键鼠/手柄输入）+ `PyGLM`（高速矩阵/四元数数学库）。
- **物理引擎后端**：`pybullet`（可选高速 3D 刚体/射线/胶囊体）＋ 内置轻量确定性 `VoxelGridPhysics` & `Physics2D`（零 C++ 编译依赖兜底方案，确保 Windows 开箱即用）。
- **2D 矢量与中文排版桥接**：保留 `pycairo` + `Pillow` 生成高 DPI 中文 HUD/UI 纹理图集、2D 星盘 MG 与 `wargame_map` 矢量瓦片，上传至 GPU 纹理实时合成。
- **音频与节拍时钟**：`pygame.mixer` 或 `sounddevice` + `miniaudio`（实时 BGM/SFX/空间衰减）＋ 确定性 `BeatClock`。
- **离线视频编码**：`FFmpeg`（直接读取 GPU FBO 像素流通过 stdin 管道封装 H.264/AAC MP4）。
- **测试框架**：`pytest`（无头模式 Headless Offscreen Context 单元测试与回归帧比对）。

## 3. 架构铁律与向下兼容契约（不可违背）
1. **双模同源渲染**：禁止为“游戏模式”和“视频模式”写两套割裂的渲染逻辑；两者必须共用同一套 `World`、`RenderPipeline` 与 `StyleProfile`，差异仅在于时钟步进（实时 `dt` vs 固定确定性 `1/fps`）和输出目标（屏幕 SwapChain vs FFmpeg FBO Pipe）。
2. **v6.3 资产 100% 零损耗复用**：现有 `assets/elements/*.npz` + `*.json`（85 个 3D 资产）、`scripts/voxel/hd_grid.py`、`scripts/styles/`、`scripts/wargame/` 与 `src/generated/timeline.json` 必须通过 `engine/compat/v6_adapter.py` 直接加载运行。
3. **固定时间步长（Fixed Timestep）**：物理、碰撞、玩家移动与节拍逻辑运行在固定步长 `fixed_dt = 1/60s`（视频模式按 `1/fps` 精确对齐），渲染层进行状态插值，杜绝帧率波动导致的穿模或音画漂移。
4. **模块解耦与 SDD 驱动**：每个子系统必须先通过 `openspec/specs/<module>/spec.md` 的接口契约与验收测试，再进入下一阶段开发。
5. **四端统一发布（Web 3D HTML5 / Windows / Linux / Video）**：通过平台无关的 `.vgame.json` 中间表示与零 GPU 依赖的 `engine/exporter/`，支持在 **Gemini 网页端直接制作并导出可在线试玩的单文件 3D HTML5 游戏**，并一键输出 Windows `.exe` 与 Linux 可执行程序（本地直编或 GitHub Actions 云端双平台自动编译）。
6. **本地 GPU + 云端沙盒两栖兼容（Zero-GPU Fallback）**：渲染层必须抽象为 `IRenderBackend`，本地 Windows 优先使用 `ModernGLBackend`（GPU 60+ FPS），当运行在无 GPU / 未安装 `moderngl` 的云端沙盒（如 Gemini 网页版）时，必须自动无缝回退至纯 `numpy + pycairo + Pillow + ffmpeg` 实现的 `PyCairoSoftwareBackend`，确保引擎压缩包上传至网页版后仍可直接运行物理、ECS 与确定性视频生成。

## 4. 目录结构规划（v7.0 目标布局）
```text
vibe_beat_sync_engine_v7/
├── engine/                     # v7.0 全新双模核心引擎
│   ├── core/                   # ECS、World、Transform、EventBus、Clock、AssetManager
│   ├── render/                 # ModernGL GPU 渲染管线（Voxel/PointCloud/PBR/2D/Lighting/PostFX）
│   ├── physics/                # 3D/2D 物理世界、碰撞体、VoxelChunkCollider、射线检测、粒子物理
│   ├── input/                  # InputManager、动作映射、FPS/TPS/RTS/2D/FreeCam 控制器
│   ├── ui/                     # 响应式 UI 树、Button/Slider/Label/Panel/Menu、双模 HUD
│   ├── audio/                  # 3D 空间音频、BGM/SFX 混音、BeatClock 节拍同步器
│   ├── video/                  # 离线确定性 FBO 录制管线、Timeline 播放器、FFmpeg 推流
│   ├── scripting/              # Behavior 组件、状态机 FSM、存档系统、Dev Inspector
│   └── compat/                 # v6.3 兼容桥接层（assets/elements、timeline.json、Style SDK）
├── scripts/                    # 保留 v6.3 工具链（hd_grid, wargame, styles, parse_v6_script）
├── assets/                     # 85 个可复用 3D 元素 + 新增 PBR 材质/字体/UI 皮肤/音效
├── docs/                       # 风格指南与参考包（video_style_guide.md + style_reference/）
├── demos/                      # 4 个端到端验收 Demo（3D 漫游/兵棋策略/2D 平台/双模录制）
├── tests/                      # pytest 自动化测试套件
└── openspec/                   # 本 SDD 需求规范与变更追踪目录
```
