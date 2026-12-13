# Spec 03: 光照系统、材质着色器与后处理管线

## 1. 模块目标
为引擎注入完整现代 3D 引擎的“光影灵魂”：多光源实时照明、实时阴影、PBR 物理材质、体素凹角 AO、体积光/泛光等电影级后处理，并与 v6.3 的 `Style SDK` 深度融合。

## 2. 核心需求（Requirements）

### REQ-03.1 光源组件体系（Lights）
- **方向光（`DirectionalLight`）**：太阳/月光平行照明，支持颜色、强度、方向与实时阴影投射。
- **点光源（`PointLight`）**：全向衰减光源（如火坛跳动火光、魔法晶石），支持 `radius`、二次衰减系数、以及可选的节拍/噪声闪烁器（`LightFlicker`，可绑定 `BeatClock`）。
- **聚光灯（`SpotLight`）**：手电筒/圣殿聚光柱，支持内外锥角（`inner_cone`, `outer_cone`）平滑过渡与阴影。
- **环境光与半球光（`HemisphereLight`）**：天空色 + 地面反射色双色调和，确保暗部不死黑、富有层次。
- 单场景支持至少 `1` 盏主方向光 + `16` 盏动态点光源/聚光灯（Uniform Buffer Object 批处理）。

### REQ-03.2 实时阴影与环境光遮蔽（Shadows & AO）
- **实时阴影贴图（Shadow Mapping）**：主方向光支持 `2048×2048` 深度阴影图 + `PCF 3×3` 软阴影滤波 + 法线偏移（Normal Bias）消除阴影粉刺（Shadow Acne）。
- **双层 AO**：体素资产自动继承 `HDVoxelGrid` 预计算的凹角 AO，并叠加屏幕空间 **SSAO（Screen-Space Ambient Occlusion）**（可配置开关与强度）。

### REQ-03.3 材质系统与 Style SDK v7 联动
- **标准 PBR 材质（`PBRMaterial`）**：支持 `albedo_color/map`、`metallic`、`roughness`、`emissive_color/intensity`、`normal_map`、`alpha_mode (OPAQUE/MASK/BLEND)`。
- **风格化着色器模式**：
  - `STYLE_PBR_SACRED`（默认史诗写实+圣火泛光）
  - `STYLE_TOON_CEL`（二次元/手绘三阶赛璐璐色阶 + 菲涅尔描边）
  - `STYLE_HOLOGRAM_NEON`（全息扫描线 + 边缘发光）
  - `STYLE_BLUEPRINT`（工程蓝图线框与网格）
- **Style SDK v7 升级**：现有 `scripts/styles/presets.py` 中的 5 套风格自动映射为 GPU 光照预设 + PostFX 管线配置，一键 `--style <id>` 实时生效。

### REQ-03.4 HDR 后处理管线（Post-Processing Stack）
支持可编排的开关式后处理链（Ping-Pong FBO）：
1. **HDR Bloom（辉光/泛光）**：提取亮度 `> threshold` 的自发光像素（如圣火核心、霓虹晶边），多级 Kawase/高斯模糊后叠加。
2. **Volumetric Sunbeams（GPU 丁达尔光柱）**：升级 v6.2 的 `sunbeam_shafts` 为真实屏幕空间径向体积光散射。
3. **ACES Filmic Tone Mapping + Gamma 校正**：防止高光过曝发白，保留电影级暗部细节。
4. **风格化滤镜**：Vignette（暗角）、CRT Scanlines（扫描线）、Blueprint Grid（工程网格）、Fog（距离雾 / 高度雾，替代 `ambient_mist`）。

## 3. 行为场景（Scenarios）

### Scenario: 圣火点光源动态照亮周围体素建筑
- **GIVEN** 一座 `hd_sacred_fire_altar_voxel` 顶部挂载 `PointLight(color=#FF9922, intensity=3.5, flicker=True)`，周围放置 4 根波斯石柱
- **WHEN** 游戏运行或节拍重拍触发
- **THEN** 石柱面向火坛的一侧实时被暖橙光照亮并向背面投射柔和动态阴影，火焰核心触发 HDR Bloom 光晕。

## 4. 验收标准
- 所有 4 类光源、PCF 软阴影、HDR Bloom 与 ACES 色调映射均可实时开关并动态调节参数，5 套 Style SDK 预设在实时窗口下按 `1~5` 数字键可 1 帧内无缝切换。
