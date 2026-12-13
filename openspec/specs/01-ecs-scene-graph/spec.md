# Spec 01: ECS 架构、层级场景图与 v6.3 兼容层

## 1. 模块目标
建立引擎的数据骨架：轻量高性能的 **ECS（Entity-Component-System）** 与 **层级场景图（Parent-Child Scene Graph）**，同时支持 3D 空间与 2D 平面实体，并无缝导入 v6.3 的 `assets/elements/` 与 `timeline.json`。

## 2. 核心需求（Requirements）

### REQ-01.1 Entity 与 Component 注册管理
- `World` 必须支持创建、销毁、按标签/组件组合高速查询实体（`world.query(Transform3D, VoxelMesh)`）。
- 实体生命周期必须支持 `enabled`（显隐/暂停）与 `destroyed`（帧末延迟安全回收，防止遍历中修改集合崩溃）。
- 内置核心基础组件：
  - `MetaComponent(name, tag, layer, persistent)`
  - `Transform3D(position: vec3, rotation: quat, scale: vec3, parent: EntityId | None)`，提供缓存的 `world_matrix` 与脏标记（dirty flag）传播。
  - `Transform2D(position: vec2, rotation: float, scale: vec2, z_index: int, parent: EntityId | None)`。

### REQ-01.2 Prefab 预制体与场景序列化（`.vscene.json`）
- 场景必须可完整序列化为人类与 AI 可读的 `.vscene.json`（包含环境光、风格 ID、实体树、组件参数、UI 树、相机配置），并支持热重载。
- 支持从 `Prefab` 模板实例化实体（如一键生成“圣火祭坛带点光源+火星粒子+碰撞箱”预制体）。

### REQ-01.3 双模运行时主循环（`EngineApp`）
- `EngineApp` 必须支持两种启动模式：
  - `RuntimeMode.REALTIME_GAME`：创建 GLFW 窗口，按显示器帧率渲染，物理与逻辑按 `fixed_dt = 1/60s` 累加器步进（含最大 `max_substeps=5` 防螺旋死锁）。
  - `RuntimeMode.OFFLINE_VIDEO`：创建无头 Offscreen Context，忽略墙钟时间，按 `fixed_dt = 1/fps` 精确驱动每一帧并输出至 `VideoCapturePipeline`。

### REQ-01.4 v6.3 资产与时间轴零损耗兼容桥（`engine/compat/v6_adapter.py`）
- 必须能直接将 v6.3 的 `assets/elements/<id>.npz` + `.json` 加载为 `VoxelMeshComponent` 或 `PointCloudComponent`。
- 必须能将 v6.3 的 `src/generated/timeline.json` 自动转换为一系列可播放/可交互的 `Scene`，并支持在任意时刻按 `F5` 从“视频播放模式”切换为“自由漫游游戏模式”。

## 3. 行为场景（Scenarios）

### Scenario: 父子层级变换传播
- **GIVEN** 实体 `Altar` 位于 `(0, 0, 0)`，子实体 `Flame` 相对位置 `(0, 1.5, 0)`
- **WHEN** `Altar` 沿 Y 轴旋转 `90°` 并平移至 `(5, 0, 0)`
- **THEN** `Flame.world_matrix` 的世界坐标必须精确等于 `(5, 1.5, 0)`，且旋转继承父节点。

### Scenario: 导入 v6.3 圣火体素资产
- **GIVEN** 现有资产 `assets/elements/hd_sacred_fire_altar_voxel.npz`
- **WHEN** 调用 `V6AssetAdapter.spawn_element(world, "hd_sacred_fire_altar_voxel")`
- **THEN** World 中生成一个包含 `Transform3D`、`VoxelMeshComponent`（自动构建紧贴体素表面网格）和可选 `VoxelChunkCollider` 的完整实体，且孤立体素数为 0。

## 4. 验收标准
- `pytest tests/test_ecs.py` 全部通过：创建/查询 10,000 个实体耗时 `< 5ms`；场景保存再加载后组件字段 100% 一致；v6.3 85 个资产均可无报错加载。
