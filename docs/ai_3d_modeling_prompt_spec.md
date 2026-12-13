# AI 分层 3D 建模提示词与资产复用规范（v6.2 软件工程版 · 含 Minecraft 级无缝高清体素标准）

> **目标受众**：人类导演 / 视频创作者 & AI 建模/代码助手
>
> **核心定位**：彻底终结「单场景整体建模、全画面一起乱晃」与「体素稀疏漏缝像点云」两大痛点，建立**原子化独立建模 + 持久化资产库复用 + 逐图层独立动效装配 + Minecraft/MagicaVoxel 级无缝高清体素**的标准软件工程工作流。

## 一、核心工程原则（反单体化设计）

1. **单一职责原则（SRP，严禁整体建模）**

   * 任何 3D 场景都**禁止**写成一个单一的整体点云/体素模型。

   * 每个场景必须被拆解为 **2~6 个独立语义元素（Atomic Elements）**，例如「圣火祭坛」必须拆为：

     * `stone_altar_base`（石质祭坛底座）→ `motion: "static"`（**完全静止**）

     * `bronze_fire_bowl`（青铜圣火盆）→ `motion: "static"`（**完全静止**）

     * `sacred_flame_core`（圣火核心火舌）→ `motion: "flame_rise"`（**火焰独立升腾摇曳**）

     * `floating_embers`（升腾火星微尘）→ `motion: "ascend_shimmer"`（**星火独立飘散**）

   * 这样镜头环绕或深空穿行时，石台和火盆纹丝不动、稳如磐石，只有火焰和火星自然跃动。

2. **先查库复用，缺啥再建啥（Reuse-First Workflow）**

   * 所有独立元素均持久化存储在 `assets/elements/` 中（`<element_id>.npz` + `<element_id>.meta.json` + 索引 `index.json`）。

   * AI 在建模前**必须**先执行：

     ```bash
     python3 scripts/scene_graph/cli.py list
     python3 scripts/scene_graph/cli.py search <关键词>
     ```

   * 已有元素直接通过 `element_id` + `transform` + `accent` 复用（例如同一根 `persepolis_column` 石柱可在神殿场景中摆放 4~8 个实例，或在不同视频中改色复用）。

3. **严守模型范式红线（点云与体素各司其职）**

   * 3D 元素的 `model_type` 仅允许 `"point_cloud"`（虚化发光星尘点云）或 `"voxel_3d"`（Minecraft/MagicaVoxel 级无缝实心高清体素），禁止输出实心多边形人物网格。
   * **点云与体素绝不可混用同一种采样逻辑**：点云追求星尘虚化与空气感；体素追求**严丝合缝、零空隙、高精细度实心方块体量**。

---

## 二、坐标系、原点与尺寸契约（确保拼装严丝合缝）

为避免不同元素拼装时「穿模、悬空、比例失调」，所有 AI 与人工建模必须严格遵守以下几何契约：

| 规范项 | 工程标准 | 说明 |
| ----- | ----- | ----- |
| **坐标系** | 右手坐标系 **Y-Up** | `+X` 向右，`+Y` 向上，`+Z` 朝向镜头 |
| **落地元素原点** | `pivot = "bottom_center"` | 底部紧贴 `y = 0.0`，水平居中于 `(x=0, z=0)`；适用于底座、建筑、石柱、火盆、火焰、人物、树木 |
| **悬浮元素原点** | `pivot = "center"` | 几何中心位于 `(0, 0, 0)`；适用于光环、羽翼、星盘、星云旋涡、漂浮符文 |
| **标准尺度** | 主体高度 / 直径约 `0.5 ~ 1.4` 单位 | 避免极端缩放，方便通过 `transform.scale` 微调 |
| **命名规范** | `snake_case` 正则 `^[a-z][a-z0-9_]{2,63}$` | 格式建议：`{材质/风格}_{主体}_{部件}`，如 `stone_altar_base`、`ctesiphon_arch_hd_voxel` |

---

## 三、Minecraft / MagicaVoxel 级高清无缝体素建模规范（v6.1 强制标准）

> **为什么需要独立体素规范？** 传统点云式散点采样直接拿来画方块，会在方块间留下大量黑色空隙，画面沦为「粗糙马赛克散点」。本引擎 v6.1 已将 `scripts/voxel/renderer.py` 升级为**真三维六面体无隙投影渲染器**，并内置 `scripts/voxel/hd_grid.py`（`HDVoxelGrid`），所有 `voxel_3d` 建模必须严格遵守以下五项铁律：

1. **严禁散点采样，必须使用整数体素晶格（Integer Lattice `(ix, iy, iz) ∈ ℤ³`）**
   * 所有体素块必须通过 `HDVoxelGrid(voxel_size=0.02)` 在统一整数网格上逐格填充（`fill_box`、`fill_cylinder`、`fill_parabolic_arch`、`carve_box`、`set_voxel`）。
   * **禁止**使用随机数（`rng.uniform`）在空间中散撒体素点，确保任意两个相邻方块坐标差严格等于整数倍 `voxel_size`。

2. **紧贴零空隙（6-连通实心外壳，孤立散点率 ≤ 2%）**
   * 同一结构的相邻体素块必须**面与面紧密贴合**（`|Δix| + |Δiy| + |Δiz| == 1`），构成一个完整连续的实心整体（如《我的世界》/ MagicaVoxel 建筑），**绝不允许出现漏背景的空隙或悬浮碎渣**。
   * 导出时调用 `grid.extract_surface(pivot=...)` 自动执行**6 邻域内部剔除（Interior Culling）**：隐藏在实体内部、6 个面都被占满的体素自动剔除（提速 3~5 倍），外壳 100% 保持水密无缝；同时自动计算**邻域环境光遮蔽（AO）**，让凹槽、台阶、门洞内角呈现立体阴影。
   * 入库前**必须**通过 `grid.validate_watertight()` 校验（`isolated_voxels / total_filled <= 2%`）。

3. **高清精细度标准（HD Voxel Resolution）**
   * **单位体素尺寸**：`voxel_size` 必须 `≤ 0.025`（推荐 **`0.02`**，即 1.0 世界单位 = 50 格；超精细文物可用 `0.015`）。
   * **主角模型格数**：单个建筑、文物、载具或地标的最长轴分辨率必须达到 **48 ~ 96 格**（最低不低于 32 格），总实心填充体积通常在 `15,000 ~ 60,000` 格、表面可见体素 `4,000 ~ 14,000` 格。
   * **细节雕刻要求**：严禁只堆几个粗糙大长方体！必须使用 `carve_box` 雕刻拱券、盲拱壁龛、台阶、檐口线脚、器皿凹口、浮雕文字，并搭配 `jitter=0.03~0.04` 的微材质明暗纹理变化。

4. **真三维三面受光投影与实心不透明合成**
   * 引擎渲染器（`scripts/voxel/renderer.py`）会为每个可见体素按旋转矩阵 `R` 精确投影 3 个朝向相机的三维四边形面（带 `1.04×` 微重合彻底消除旋转时的亚像素黑缝），并施加 Minecraft / MagicaVoxel 风格方向光照：
     * 顶面（`+Y`）：`1.18×` 暖日光高光
     * 正面（`+Z`）：`0.98×` 主材质固有色
     * 侧面（`±X`）：`0.68×` 冷色背光阴影
   * 使用不透明合成（`OPERATOR_OVER`）替代半透明叠加，确保实心体素块完全遮挡背景、体量感扎实厚重。

5. **依然严格遵守 v6 分层动静分离**
   * 高清体素建筑、地形、器皿本身**仍是静态独立原子元素**（`motion: "static"`）；场景中的火焰、水流、羽翼、火星等动态元素作为独立图层叠加其上，绝不让整座高清体素建筑跟着一起晃动。

---


### 3.6 体素专属动效、特效与 3D 转场字典（`voxel_3d` 专用 · v6.2 新增）

为避免点云式柔波变形撕裂体素方块缝隙，所有 `voxel_3d` 场景推荐优先使用以下**体素专属刚性/阶梯动效、体素光影特效与体素高互动 3D 转场**：

#### （1）10 种体素专属动效 ID（全部已注册至 `scripts/motion/motions.py`）
| 体素动效 ID | 对标点云动效 | 体素专属物理表现 | 推荐绑定元素 |
| :--- | :--- | :--- | :--- |
| `voxel_flame_flicker` | `flame_rise` | Minecraft 风格分层阶梯火舌热跃＋炽白亮度脉冲，零碎裂感 | 体素圣火、篝火、熔岩柱 |
| `voxel_wing_articulate` | `wing_flap` | 内翼/中翼/翼尖三段刚性折扇振翅，方块整齐咬合 | 体素羽翼、神鸟、守护灵翼 |
| `voxel_turntable_gear` | `solar_precession` | 刚性绕 Y 轴顺滑/节拍步进旋转＋微幅悬浮 | 体素星盘、王冠、萨保官印、圣徽 |
| `voxel_column_ripple` | `harmonic_wave` | 水平网格严丝合缝，仅沿 Y 轴按整格高度传播高低波 | 体素水面、河流、沙丘、圣乐声柱 |
| `voxel_beat_extrude` | `heartbeat_pulse` | 随 80 BPM 重拍整体刚性弹性微扩＋核光脉冲，绝不撕裂缝隙 | 能量核心、圣物碑、律动方尖碑 |
| `voxel_block_levitate` | `levitate_orbit` | 整体刚性轻盈上下悬浮＋极轻微双轴摇曳 | 浮空岛、悬浮圣殿、悬浮典籍 |
| `voxel_ember_ascend` | `ascend_shimmer` | 独立微型发光方块星火沿螺旋路径升腾循环 | 体素火星层、余烬、光尘方块 |
| `voxel_quake_shift` | `seismic_tremor` | 沿水平切片层做刚性错位微震＋暗红闪频 | 暗影裂隙、地震遗址、城堡受攻 |
| `voxel_figure_march` | `figure_walk_sway` | Minecraft 风格刚性分节动作（双臂/双腿/头部刚性摆动） | 体素人物、先知、祭司、武士 |
| `voxel_piston_build` | `magnetic_swirl` | 按棋盘格/同心环分组机械活塞式垂直律动 | 机关祭坛、能量矩阵、建筑律动底座 |

#### （2）6 种体素专属视觉特效（`visual_params.voxel.effects` 可多选叠加）
| 体素特效 ID | 视觉效果 | 适用场景 |
| :--- | :--- | :--- |
| `sunbeam_shafts` | Minecraft 光影 Shader 风格斜向丁达尔圣光柱 | 神殿、拱门、圣火祭坛、黎明时刻 |
| `block_edge_glow` | 高清体素外轮廓能量晶边描线（随重拍呼吸） | 铭文碑、官印、典籍、科技/神圣文物 |
| `ember_sparks` | 3D 悬浮升腾微型发光体素小方块星火 | 圣火、篝火、史诗转折、庆典 |
| `scanline_blueprint` | 自下而上扫过体素表面的蓝图激光高光扫描带 | 建筑结构解析、时间碑、考古文物 |
| `rim_firelight` | 底部与内侧暖金火光反射提亮（随重拍脉动） | 圣火殿、熔炉、夜晚古迹 |
| `ambient_mist` | 深空底层星尘薄雾纵深氛围 | 大型宏伟建筑、海船、山崖地标 |

#### （3）6 种体素专属高互动 3D 转场（`visual_params.voxel.transitionType`）
| 体素转场 ID | 对标点云转场 | 空间互动表现 |
| :--- | :--- | :--- |
| `flythrough` | `Deep-Space Fly-Through` | 深空镜头穿行：高速俯冲切入高清无缝体素建筑 |
| `voxel_drop_stack` | `cascade` | 体素天降筑城：按高度层由下至上如《我的世界》速建精准砸落拼合 |
| `voxel_layer_print` | `slice` | 3D 体素逐层打印：伴随发光青金激光扫描层从底到顶实体打印成型 |
| `voxel_explode_assemble` | `3D Explosion Burst` | 体素区块炸裂重组：按 3D 空间区块炸开后高速磁吸咬合归位 |
| `voxel_flip_construct` | `3D Dimension Flip` | 维度翻转筑形：整座体素舞台沿 3D 轴线 90° 空间翻转切入 |
| `voxel_vortex_coalesce` | `Gravitational Morph` | 引力旋涡凝块：体素块沿 3D 螺旋轨道收缩并精准锁定整数晶格 |

---

## 四、元素分类与独立动效绑定矩阵

AI 在为场景装配图层（`layers[]`）分配动效时，必须遵循下表，严禁将火焰/流体动效误绑到静态建筑上（引擎校验器 `cli.py validate` 会自动拦截此类错误）：

| 元素类别 (`category`) | 典型元素示例 | 推荐 `motion` | 严禁绑定 |
| ----- | ----- | ----- | ----- |
| `architecture` | 祭坛、石柱、拱门、神殿、高塔、桥梁 | **`static`**（完全静止） | `flame_rise`, `ribbon_flow`, `wing_flap` |
| `terrain` | 地面网格、山脉、河岸、荒漠、台阶 | **`static`**（完全静止） | `flame_rise`, `wing_flap`, `vortex_spin` |
| `prop` | 火盆、展台、石碑、宝座、静态器皿 | **`static`**（完全静止） | `flame_rise`, `ribbon_flow` |
| `fx_fire` | 圣火、篝火、火柱、熔岩核心 | `flame_rise` | `static` |
| `fx_particle` | 火星、余烬、光尘、星屑、花瓣雨 | `ascend_shimmer` / `levitate_orbit` | `static` |
| `fx_energy` | 太阳光轮、星环、旋涡、声波、雷电 | `solar_precession` / `vortex_spin` / `harmonic_wave` / `heartbeat_pulse` | `static` |
| `fx_fluid` | 河流、瀑布、丝带、烟雾、旗帜 | `ribbon_flow` / `harmonic_wave` | `static` |
| `character_part` | 羽翼、人物躯干、披风、手持光球 | 羽翼用 `wing_flap`；人物用 `figure_walk_sway`；披风用 `ribbon_flow` | 整体混动 |
| `symbol` | 法拉瓦哈核心环、天平、星盘指针 | `levitate_orbit` / `solar_precession` | — |

---

## 五、标准数据结构 Schema

### 1. 元素元数据（`assets/elements/<element_id>.meta.json`）

```json
{
  "element_id": "ctesiphon_arch_hd_voxel",
  "version": "1.0.0",
  "category": "architecture",
  "model_type": "voxel_3d",
  "voxel_size": 0.02,
  "grid_dims": [69, 51, 29],
  "default_motion": "static",
  "pivot": "bottom_center",
  "point_count": 11804,
  "bounds_min": [-0.68, 0.0, -0.28],
  "bounds_max": [0.68, 1.02, 0.28],
  "description": "萨珊泰西封单跨抛物线巨拱（Minecraft 级高清无缝体素建筑）",
  "tags": ["ctesiphon", "arch", "hd_voxel", "watertight", "static"]
}
```

### 2. 分层场景装配（`script.json` 中的 `visual_params`）

```json
{
  "visual_type": "voxel_3d",
  "visual_params": {
    "voxel": {
      "voxelSize": 0.02,
      "maxVoxels": 12000,
      "transitionType": "flythrough",
      "layers": [
        {
          "layer_id": "main_arch",
          "element_id": "ctesiphon_arch_hd_voxel",
          "motion": "static",
          "transform": { "pos": [0.0, -0.58, 0.0], "rot_deg": [0, 0, 0], "scale": 1.0 }
        },
        {
          "layer_id": "sacred_flame",
          "element_id": "sacred_flame_core",
          "motion": "flame_rise",
          "motionStrength": 1.1,
          "transform": { "pos": [0.0, -0.24, 0.0], "rot_deg": [0, 0, 0], "scale": 0.75 }
        }
      ]
    }
  }
}
```

> **拼装坐标计算技巧**：根据每个元素的 `bounds_max.y` 与放置位置 `pos.y` 相加即可求得精确顶面高度，确保上下叠放严丝合缝、无穿模或悬空。

---

## 六、可直接复制的 AI 建模系统提示词（System Prompts）

### Prompt A：场景拆解与装配规划（给 AI 看剧本拆图层）

```text
你是 Vibe Beat-Sync 3D 引擎的场景架构师。请严格遵守以下软件工程规范，将用户提供的分镜描述拆解为「分层可复用场景装配 JSON」：

1. 严禁整体建模：每个场景必须拆解为 2~6 个独立语义元素（静态基底层 + 主体动作层 + 环境光效/粒子层）。
2. 先查库再新建：优先复用现有资产库（assets/elements/index.json）中的 element_id；仅对库中不存在的新元素列出「待建新元素清单」。
3. 严格动静分离：
   - 祭坛、建筑、石柱、山体、地面、器皿等静态结构，motion 必须设为 "static"。
   - 仅对火焰、羽翼、水流、星环、人物、火星等动态主体分配对应的独立 motion（如 flame_rise / wing_flap / ascend_shimmer / solar_precession / figure_walk_sway / ribbon_flow）。
4. 精确拼装坐标：根据每个元素的 pivot（bottom_center 或 center）与 bounds_max.y 计算 transform.pos，确保上下叠放严丝合缝、无穿模或悬空。
5. 输出两部分内容：
   - (A) 复用元素与待建新元素对照表；
   - (B) 可直接通过 `python3 scripts/scene_graph/cli.py validate` 校验的完整 JSON。
```

### Prompt B：编写单个「虚化点云」独立可复用元素（`point_cloud`）

```text
你是 Vibe Beat-Sync 3D 引擎的程序化点云资产工程师。请为元素 `<element_id>` 编写独立的 Python 点云生成脚本，并将其持久化保存到资产库：

硬性工程约束：
1. 只建这一个独立元素，绝对不要把底座、背景火焰、其他无关物体混在一起！
2. 遵守 Y-Up 右手坐标系：落地物体使用 pivot="bottom_center"（min_y == 0.0），悬浮物体使用 pivot="center"。
3. 采用连续平滑表面采样，输出 `xyz: (N, 3) float32` 与 `rgb: (N, 3) float32`（取值 0~1），点数建议 1200~3500 点，严禁输出实心多边形网格。
4. 通过 `ElementAssetStore().save_element(..., model_type="point_cloud")` 保存到 `assets/elements/`，并填写规范的 `category`、`default_motion`、`description` 与 `tags`。
5. 生成后运行 `python3 scripts/scene_graph/cli.py inspect <element_id>` 确认包围盒与原点合规。
```

### Prompt C：编写单个「Minecraft 级高清无缝体素」独立可复用元素（`voxel_3d` · v6.1 新增）

```text
你是 Vibe Beat-Sync 3D 引擎的高清体素建模师（Minecraft / MagicaVoxel 标准）。请为元素 `<element_id>` 编写基于 `HDVoxelGrid` 的独立体素建模脚本并持久化存入资产库：

硬性工程约束（违背任一条均不合格）：
1. 必须使用 `from voxel.hd_grid import HDVoxelGrid`，严禁使用随机数散撒点云坐标充当体素！
2. 紧贴零空隙（6-连通实心体）：所有结构必须通过 `fill_box` / `fill_cylinder` / `fill_parabolic_arch` / `carve_box` / `set_voxel` 在整数晶格上无缝拼接成完整实心整体，不允许出现漏背景的孔洞或悬浮散渣。
3. 高清精度标准：`voxel_size` 必须 `<= 0.025`（默认 `0.02`），模型最长轴分辨率达到 48~96 格，必须雕琢台阶、檐口、壁龛、浮雕、装饰线脚等高清细节，并启用 `jitter=0.03~0.04` 模拟自然材质颗粒。
4. 单一职责与动静分离：只建这一个独立原子元素（如建筑本体、器皿本体），绝对不要把动态火焰/火星混进静态体素块中；静态建筑/地形/器皿 `default_motion` 必须为 `"static"`。
5. 入库前必须执行：
   - `val = grid.validate_watertight(min_longest_axis=32)` 且确认 `val["ok"] == True`（孤立散点率 <= 2%）；
   - `surf = grid.extract_surface(pivot="bottom_center")`（自动内部剔除 + 环境光遮蔽 AO）；
   - 通过 `ElementAssetStore().save_element(..., model_type="voxel_3d")` 永久存入 `assets/elements/`。
```

---

## 七、人机协同标准工作流（CLI 速查）

1. **查看已有可复用元素库**
   ```bash
   python3 scripts/scene_graph/cli.py list
   python3 scripts/scene_graph/cli.py search altar
   ```
2. **查看元素包围盒以计算拼装高度**
   ```bash
   python3 scripts/scene_graph/cli.py inspect stone_altar_base
   ```
3. **自动校验场景装配 JSON（拦截单体化错误与静态物体乱动）**
   ```bash
   python3 scripts/scene_graph/cli.py validate data/scene_assembly_demo.json
   ```
4. **渲染视频**
   * 在 `data/script.json` 的分镜中写入 `layers[]` 即可；`voxel_3d` 分镜请配置 `"voxelSize": 0.02, "maxVoxels": 12000`，`scripts/render_video.py` 会自动调用真三维无缝体素投影渲染器。