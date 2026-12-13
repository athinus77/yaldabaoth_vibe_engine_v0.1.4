# Implementation Tasks: Vibe Engine v7.0 分阶段实施清单（Antigravity 专用）

> **执行原则**：严格按 **Phase 1 → Phase 7** 顺序推进；每完成一个 Phase 必须运行对应的 `pytest` 与 Demo 验收命令并确认通过，再进入下一 Phase。

## Phase 1: 核心骨架、ECS 与 v6.3 兼容层（M1）
- [x] **1.1** 创建 `engine/` 目录结构与 `requirements_v7.txt`，校验 `moderngl`、`glfw`、`PyGLM`、`numpy`、`pycairo`、`pytest` 环境可用。
- [x] **1.2** 实现 `engine/core/ecs.py`（`World`, `Entity`, `Component`, 高速查询与安全延迟销毁）与 `engine/core/transform.py`（`Transform3D`, `Transform2D`, 父子脏标记矩阵传播）。
- [x] **1.3** 实现 `engine/core/clock.py`（双模固定步长时钟 `REALTIME_GAME` / `OFFLINE_VIDEO`）与 `engine/core/event_bus.py`（发布/订阅事件总线）。
- [x] **1.4** 实现 `engine/core/scene_io.py`（`.vscene.json` 场景与 Prefab 序列化/反序列化）。
- [x] **1.5** 实现 `engine/compat/v6_adapter.py`（无缝加载 `assets/elements/*.npz`、v6.3 `timeline.json` 与 `scripts/styles/`）。
- [x] **1.6** 编写并运行 `pytest tests/test_ecs.py`（含 85 个 v6.3 资产全量加载校验）。

## Phase 2: ModernGL GPU 3D & 2D 统一渲染管线（M2）
- [x] **2.1** 定义 `engine/render/backend.py`（`IRenderBackend` 抽象接口与 `--backend auto|gpu|software` 自动回退路由，确保所有 GPU 库采用延迟导入）并实现 `engine/render/context.py`（GLFW 窗口与 Headless 无头上下文）。
- [x] **2.1b** 实现 `engine/render/software_backend.py`（零 GPU 依赖的 `PyCairoSoftwareBackend`，复用 v6.3 体素/点云/兵棋/MG 渲染并支持基础软光照与 Pillow Bloom，保证 Gemini 网页版云端沙盒可直接出片）。
- [x] **2.2** 实现 `engine/render/voxel_pass.py`（GPU Instanced HD Watertight Voxel 渲染器，支持 100k+ 体素与三面受光/AO）。
- [x] **2.3** 实现 `engine/render/pointcloud_pass.py`（GPU 羽化发光点云着色器，精确还原 `4.0/2.0/0.4` 视觉基准）。
- [x] **2.4** 实现 `engine/render/mesh_pass.py`（PBR 3D 网格加载器 `.obj`/`.gltf` 与基础几何体生成器）与 `skybox_pass.py`。
- [x] **2.5** 实现 `engine/render/sprite2d_pass.py`（正交 2D 精灵、帧动画、Tilemap）与 `vector_bridge_pass.py`（桥接 v6.3 `mg_toolkit` 星盘与 `wargame_map` 至 GPU 纹理）。
- [x] **2.6** 编写 `demos/demo_01_render_showcase.py` 与无头渲染回归测试 `pytest tests/test_render.py`（必须同时验证 `--backend gpu` 与 `--backend software` 均通过，且模拟无 `moderngl` 环境不报 `ImportError`）。

## Phase 3: 光照系统、实时阴影、材质与后处理（M3）
- [x] **3.1** 实现 `engine/render/lighting.py`（`DirectionalLight`, `PointLight`, `SpotLight`, `HemisphereLight`, UBO 批处理与节拍闪烁）。
- [x] **3.2** 实现 `engine/render/shadow_pass.py`（主方向光 `2048×2048` 深度阴影图 + PCF 3×3 软阴影）。
- [x] **3.3** 实现 `engine/render/material.py`（PBR 材质、赛璐璐 Toon 着色器、全息扫描材质）并与 `scripts/styles/` Style SDK v7 绑定。
- [x] **3.4** 实现 `engine/render/postfx.py`（Ping-Pong HDR FBO：Bloom 泛光、GPU 体积光 `sunbeam_shafts`、ACES 色调映射、SSAO、距离雾、扫描线/蓝图网格）。
- [x] **3.5** 验证数字键 `1~5` 在实时窗口中 1 帧切换 5 套 Style SDK 风格，编写 `pytest tests/test_lighting_postfx.py`。

## Phase 4: 3D & 2D 物理碰撞与粒子系统（M4）
- [x] **4.1** 定义 `engine/physics/backend.py`（`IPhysicsBackend` 抽象接口）并实现零依赖 `LitePhysicsBackend`（AABB/Sphere/Capsule/Plane/2D 碰撞与 Raycast）。
- [x] **4.2** 实现可选 `PyBulletBackend` 自动切换逻辑（检测到 `pybullet` 时启用全功能刚体动力学）。
- [x] **4.3** 实现 `VoxelChunkCollider`（直接由 `HDVoxelGrid` 生成精准体素阻挡碰撞）与 `TriggerVolume` 触发事件。
- [x] **4.4** 实现 `screen_point_to_ray()` 鼠标 3D 拾取与 `engine/physics/particles.py`（受重力/风场/节拍驱动的物理粒子发射器）。
- [x] **4.5** 编写并运行 `pytest tests/test_physics.py`（自由落体、体素阻挡、触发器、射线精度测试）。

## Phase 5: 输入管理、5 套玩家控制器与响应式 UI/HUD（M5）
- [x] **5.1** 实现 `engine/input/input_manager.py`（键鼠/手柄动作映射、`config/input_map.json`、光标锁定、UI 输入拦截）。
- [x] **5.2** 实现 5 套控制器：`FPSPlayerController`、`TPSPlayerController`（含防穿墙弹簧臂）、`RTSWargameController`、`Player2DController`、`DirectorFreeCamController`。
- [x] **5.3** 实现 `engine/ui/layout.py`（锚点响应布局、`Panel`/`VBox`/`HBox`/`Grid`/`ScrollView`）与 `PyCairo` 高清中文文本纹理缓存。
- [x] **5.4** 实现 9 类核心控件：`Button`（四态+悬停发光）、`Toggle`、`Slider`、`ProgressBar`、`Label`、`TextInput`、`Dropdown`、`ModalDialog/DialogueBox`、`Tooltip`。
- [x] **5.5** 实现 `engine/ui/hud.py`（`VideoBeatHUD` 100% 复刻 v6.3 电影 HUD + `GameHUD` 游戏菜单/快捷栏/小地图）。
- [x] **5.6** 编写并验证 `demos/demo_02_player_controllers.py` 与 `demos/demo_03_ui_and_hud.py` 及 `pytest tests/test_ui_layout.py`。

## Phase 6: 3D 空间音频、双模视频录制、脚本检视器与打包（M6）
- [x] **6.1** 实现 `engine/audio/audio_engine.py`（4 混音总线、BGM/SFX 池、3D 空间衰减与立体声声像）与 `BeatClock` 节拍事件广播。
- [x] **6.2** 实现 `engine/video/capture.py`（确定性 GPU FBO → FFmpeg MP4 离线渲染器，以及游戏内 `F9` 实时录屏）。
- [x] **6.3** 实现 `engine/scripting/behavior.py`（`Behavior` 生命周期、`StateMachine`、`SaveManager` JSON 存档）与 `engine/scripting/inspector.py`（`F12` 开发者调试检视器）。
- [x] **6.4** 实现统一入口 `engine/cli.py`（`play` / `render` / `import-v6` / `build-exe`）。
- [x] **6.5** 打造终极双模验收 Demo `demos/demo_04_sacred_temple_playable_and_video.py`：玩家可在 3D 圣火神殿中自由探索、点击 UI 按钮切换风格、按 `E` 点燃圣火触发光照与 3D 音效、按 `F9` 实时录制电影短片，同时支持 `--mode video` 确定性导出 24fps 节拍影片。
- [x] **6.6** 全量回归测试 `pytest tests/` 全部通过。
## Phase 7: 跨平台游戏导出与 Gemini 网页端制游闭环（M7）
- [x] **7.1** 定义平台无关的游戏工程 IR 规范（`.vgame.json`）及体素/点云紧凑序列化编码器（支持 Greedy Meshing 降面与 Base64/Int16 压缩，确保单文件 HTML5 体积 `< 3 MB`）。
- [x] **7.2** 构建零外网依赖的内联 WebGL2 3D/2D 游戏运行时模板（`engine/exporter/web_runtime/`），实现实例化体素、三面受光+动态点光源、发光点云、2D 兵棋、轻量 JS 碰撞物理、5 套控制器（含触屏摇杆）、响应式 UI 按钮/对话与 Web Audio 音效。
- [x] **7.3** 实现 `engine/exporter/web_game_exporter.py`（`--target web`），支持在无 GPU 的 Gemini 网页端沙盒直接导出单文件 3D HTML5 游戏（并用 `node --check` 校验生成 JS 零语法错误）。
- [x] **7.4** 实现 `engine/exporter/native_exporter.py`（`--target windows|linux|all`）：本地自动调用 `PyInstaller` / `pywebview` 轻量壳直出 `.exe` 或 Linux ELF；云端沙盒自动生成 `build_windows.ps1`、`build_linux.sh` 与 `.github/workflows/build_release.yml` 双平台云编译配置。
- [x] **7.5** 在 `engine/cli.py` 集成 `export --game <file> --target web|windows|linux|all`，并用 `demo_04` 圣火神殿实测一键导出 `sacred_temple_3d.html`（浏览器 60 FPS 畅玩）及双平台发布包。
- [x] **7.6** 编写并运行 `pytest tests/test_exporter.py`（覆盖无 `moderngl` 云端模拟环境全流程导出验证）。
