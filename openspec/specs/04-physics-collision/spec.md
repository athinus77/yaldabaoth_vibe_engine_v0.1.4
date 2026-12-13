# Spec 04: 3D & 2D 物理模拟、碰撞检测与粒子物理

## 1. 模块目标
提供稳定、确定性的 **3D 与 2D 物理引擎层**，支持刚体动力学、角色运动学碰撞、体素地形自动碰撞体、触发器区域、射线拾取与受物理场驱动的粒子系统。

## 2. 核心需求（Requirements）

### REQ-04.1 物理世界与固定步长调度（`PhysicsWorld3D` / `PhysicsWorld2D`）
- 抽象统一物理接口 `IPhysicsBackend`，默认提供：
  - `PyBulletBackend`（完整 3D 刚体、约束、复杂凸包与高精度射线）；
  - `LitePhysicsBackend`（纯 Python/NumPy AABB/Sphere/Capsule/VoxelGrid 零外部编译依赖后端，保证任何 Windows 环境 100% 启动）。
- 物理步进严格绑定 `fixed_dt = 1/60s`，支持全局重力（默认 `(0, -9.81, 0)`，可随时修改如失重太空模式）与确定性随机种子（保证视频模式下每次录制物理结果完全一致）。

### REQ-04.2 碰撞体组件（Colliders）与刚体（Bodies）
- **3D 碰撞体**：`BoxCollider`、`SphereCollider`、`CapsuleCollider`（玩家角色首选）、`PlaneCollider`（地面）、**`VoxelChunkCollider`**（直接读取 `HDVoxelGrid` 整数晶格生成零误差体素方块碰撞！）。
- **2D 碰撞体**：`RectCollider2D`、`CircleCollider2D`、`PolygonCollider2D`（支持兵棋领土点击命中检测与 2D 平台地形）。
- **刚体类型**：
  - `STATIC`（静态地形/建筑，不受力、无限质量）
  - `DYNAMIC`（动态物理体：质量 `mass`、摩擦 `friction`、弹性 `restitution`、线性/角速度阻尼，支持 `apply_force()` / `apply_impulse()`）
  - `KINEMATIC`（代码驱动移动体：角色控制器、移动平台、推拉机关）
- **碰撞分层掩码（Collision Layers & Masks）**：32 位位掩码（如 `LAYER_TERRAIN`, `LAYER_PLAYER`, `LAYER_ENEMY`, `LAYER_PROJECTILE`, `LAYER_TRIGGER`）。

### REQ-04.3 触发器（Triggers）与空间查询（Queries）
- **触发器（`is_trigger=True`）**：不产生阻挡反弹，但向 `EventBus` 发送 `on_trigger_enter(self, other)`、`on_trigger_stay`、`on_trigger_exit` 事件（用于踩踏机关、拾取道具、进入剧情过场区）。
- **空间查询 API**：
  - `raycast(origin, direction, max_dist, layer_mask) -> RaycastHit | None`（3D 鼠标点选物体、射击判定、角色贴地检测）
  - `overlap_sphere(center, radius, layer_mask) -> list[EntityId]`（范围爆炸/光环伤害/交互范围检测）
  - `screen_point_to_ray(camera, mouse_x, mouse_y)`（将屏幕像素精确投射为 3D 世界射线）。

### REQ-04.4 物理驱动粒子系统（`ParticleEmitter`）
- 升级 v6.2 的 `ember_sparks` 为通用物理粒子发射器：支持发射形状（点/球/盒/锥）、初速度、重力、空气阻力、风场、地面反弹（可选）、生命周期颜色/尺寸渐变、以及 `beat_burst`（随节拍喷发）。

## 3. 行为场景（Scenarios）

### Scenario: 玩家与体素建筑碰撞及触发区交互
- **GIVEN** 地面存在 `PlaneCollider`，体素圣火祭坛挂载 `VoxelChunkCollider`，祭坛前放置 `BoxCollider(is_trigger=True, tag="altar_zone")`
- **WHEN** 玩家控制角色走入 `altar_zone` 并继续向前顶向祭坛基座
- **THEN** 角色平稳触发 `on_trigger_enter("altar_zone")`（弹出“按 E 点燃圣火”UI 提示），且被祭坛实体方块精确阻挡，不会穿模进入祭坛内部。

### Scenario: 3D 鼠标射线点选场景物体
- **GIVEN** 场景中分布 3 个带 `BoxCollider` 的体素文物
- **WHEN** 用户左键点击屏幕上的第 2 个文物
- **THEN** `screen_point_to_ray` + `raycast` 返回第 2 个文物的 `EntityId` 与精确命中点坐标，触发高亮描边与信息面板。

## 4. 验收标准
- `pytest tests/test_physics.py` 通过：自由落体球体在 `y=0` 地面反弹高度符合 `restitution` 公式；`VoxelChunkCollider` 阻挡测试无穿透；`raycast` 命中精度误差 `< 1e-4`。
