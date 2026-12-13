# Spec 02: 统一 GPU 3D & 2D 渲染管线

## 1. 模块目标
使用 `ModernGL`（OpenGL 3.3+）构建高性能统一渲染管线，在同一帧内无缝合成 **3D 实体（高清体素、发光点云、PBR 网格、天空盒）** 与 **2D 图层（精灵/瓦片地图、矢量星盘 MG、交互式军事兵棋）**，彻底告别 CPU 渲染瓶颈，达到实时 60+ FPS。

## 2. 核心需求（Requirements）

### REQ-02.1 3D 渲染器集合
1. **高清无缝体素渲染器（`VoxelRenderPass`）**：
   - 输入：`HDVoxelGrid` 或 v6.3 `.npz` 表面体素数据（`xyz`, `rgb`, `ao`）。
   - 优化：支持 **GPU Instanced Cubes（单 DrawCall 渲染 100,000+ 体素）** 以及可选 **Greedy Meshing（贪心面合并）**。
   - 视觉保真：保留 v6.2 三面受光质感（可与实时 PBR 光照平滑混合），支持 10 种 `voxel_*` 刚体动画与 6 种 3D 体素转场（`voxel_drop_stack` 等）的 Vertex Shader / Compute 级加速。
2. **羽化发光点云渲染器（`PointCloudRenderPass`）**：
   - 使用 GLSL Point Sprites / Instanced Quads 实现真正的径向羽化与 Additive Bloom，精确还原 v6.3 黄金基准参数 `pointSize=4.0, feather=2.0, glow=0.4`。
3. **标准 3D PBR 网格渲染器（`MeshRenderPass`）**：
   - 支持加载 `.obj` 与 `.gltf/.glb` 模型（含法线、UV、切线、骨骼/刚体层级动画），支持内置几何体生成器（Plane/Cube/Sphere/Cylinder/Terrain）。
4. **天空盒与深空背景（`SkyboxPass`）**：
   - 支持纯色/径向光晕（对齐 `StyleProfile.bg_rgb`）、程序化星空粒子、HDR Cubemap 天空盒。

### REQ-02.2 2D 统一渲染器集合
1. **2D 精灵与瓦片地图渲染器（`Sprite2DPass`）**：
   - 正交相机（Orthographic Camera），支持 Sprite Sheet 帧动画、9-Slice 缩放、Tilemap（JSON 瓦片层）、Z-Index 深度排序与 Alpha/Additive 混合。
2. **2D 矢量 MG 与军事兵棋桥接层（`VectorCanvasPass`）**：
   - 将现有 `scripts/mg_toolkit.py`（星盘环/矢量图元）与 `scripts/wargame/`（`topo_night` 军事地图、兵团军标、推进箭头）渲染至缓存纹理或实时 GPU 矢量图元，支持在游戏模式下作为可拖拽/缩放/点击的战术大地图或小地图运行。

### REQ-02.3 多相机与渲染分层（Render Layers）
- 支持主 3D 透视相机（Perspective）、2D 正交相机（Orthographic）、小地图/画中画副相机（Render-to-Texture `FBO`）以及最终 Screen-Space UI 合成层。
- 严格遵循渲染顺序：`Skybox → Opaque 3D (Mesh/Voxel) → Transparent 3D (PointCloud/Particles) → PostFX → 2D World/Wargame → UI/HUD`。

### REQ-02.4 双渲染后端抽象与云端沙盒自动回退（`IRenderBackend`）
- 定义统一抽象接口 `IRenderBackend`（`begin_frame`, `draw_voxels`, `draw_pointcloud`, `draw_mesh`, `draw_2d_layer`, `apply_postfx`, `end_frame_to_bgra`），提供两套实现：
  1. **`ModernGLBackend`（本地 GPU 默认）**：OpenGL 3.3+ 硬件加速，支持实时窗口、Instanced Voxels、真阴影、PBR 与全套 GLSL 后处理。
  2. **`PyCairoSoftwareBackend`（云端/无 GPU 自动回退）**：仅依赖 `numpy`、`scipy`、`pycairo`、`Pillow`（均为 Gemini 网页版等云端沙盒原生预装库），复现 v6.3 高清体素/点云/2D 兵棋渲染，并用 NumPy/Pillow 软实现点光源明暗衰减、基础泛光 Bloom、距离雾与 UI 合成，供 `OFFLINE_VIDEO` 模式直接出片。
- **自动检测与强制指定**：启动时按 `--backend auto|gpu|software` 选择；`auto` 模式下若检测到 `moderngl`/`glfw` 未安装或无 OpenGL 上下文，自动日志提示并无报错切换至 `PyCairoSoftwareBackend`。
- **绝对隔离导入（Lazy Import）**：`moderngl`、`glfw`、`PyGLM`、`pygame`、`pybullet` 严禁在 `engine/__init__.py` 顶层强制导入，必须在对应后端模块内按需延迟导入，防止在云端沙盒触发 `ImportError`。

## 3. 行为场景（Scenarios）

### Scenario: 高密度体素实时 60 FPS 渲染
- **GIVEN** 场景中同时存在 3 个高清体素建筑（总计 45,000 个表面体素）与 1 个点云光环（15,000 点）
- **WHEN** 在 `1280×720` 分辨率下以 `REALTIME_GAME` 模式自由旋转相机
- **THEN** 帧率稳定保持在 `>= 60 FPS`，无体素缝隙或 Z-Fighting 闪烁。

### Scenario: 2D 与 3D 同屏混合渲染
- **GIVEN** 底层为 3D 旋转圣火祭坛，前景叠加 2D 矢量星盘环与交互式 UI 按钮
- **WHEN** 渲染单帧输出
- **THEN** 3D 深度缓冲不影响 2D 前景透明度混合，文字与矢量线条保持锐利抗锯齿。

### Scenario: 在无 GPU 云端沙盒（如 Gemini 网页版）自动回退渲染视频
- **GIVEN** 运行环境未安装 `moderngl` / `glfw` 且无 `/dev/dri` GPU 设备，但存在 `numpy`、`pycairo`、`Pillow`、`ffmpeg`
- **WHEN** 执行 `python3 -m engine.cli render --timeline src/generated/timeline.json --backend auto --output out/cloud.mp4`
- **THEN** 引擎零报错自动切换为 `PyCairoSoftwareBackend` + `LitePhysicsBackend`，完整执行 ECS、物理模拟、体素/点云/兵棋渲染与 HUD 合成，成功输出标准 MP4 视频。

## 4. 验收标准
- 提供 `demos/demo_01_render_showcase.py`，同时展示 PBR 网格、HD 体素、发光点云、2D 精灵与 `wargame_map`，并在无头 pytest 中校验输出 PNG 非全黑且帧时间达标。
