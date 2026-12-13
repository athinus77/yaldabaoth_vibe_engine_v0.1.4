# Vibe Beat-Sync 引擎视觉风格指导手册（v6.3 · AI 复刻与多风格扩展标准）

> **文档定位**：本手册完整定义了当前旗舰视觉风格 **`epic_sacred_cosmos`（深空史诗圣火风）** 的每一项可量化参数、排版安全区、三模态建模与特效配方，以及 **`scripts/styles/` 可扩展风格插件接口（Style SDK）**。
> 无论是人类创作者，还是 **DeepSeek、Claude、GPT 等外部 AI**，只要阅读本手册并对照 `docs/style_reference/` 中的参考图片与建模视频，即可零偏差复刻完全一致的视觉质感，或在 20 行代码内无缝扩展全新风格。

---

## 一、视觉参考文件清单（`docs/style_reference/`）

引擎已内置 4 份实机渲染的视觉基准资产，供 AI（支持多模态视觉或对照参数）与开发者直接校准：

| 参考文件名 | 类型与规格 | 用途说明 |
| :--- | :--- | :--- |
| `docs/style_reference/ref_01_style_triad_overview.png` | `1280×880` PNG | **三模态与多风格总览图**：上排展示当前旗舰风 `point_cloud`、`voxel_3d`、`wargame_map` 同框对比；下排展示同一体素场景在 `cyber_neon` / `blueprint_cad` / `parchment_chronicle` 下的零代码一键换肤效果。 |
| `docs/style_reference/ref_02_voxel_fx_and_transitions.png` | `1280×1080` PNG | **HD 体素 6 大特效与 3D 转场基准图**：实机演示 `voxel_drop_stack`、`voxel_layer_print`、`voxel_explode_assemble`、`voxel_vortex_coalesce`、`voxel_flip_construct` 与 `flythrough + sunbeam_shafts`。 |
| `docs/style_reference/ref_03_hd_sacred_fire_benchmark.png` | `1280×720` PNG | **高清无缝体素单品标杆图**：圣火祭坛（`voxelSize=0.018`，43,305 实心体素 → 13,535 表面体素，0 孤立噪点），展示 Minecraft/MagicaVoxel 级紧贴实体质感与三面受光。 |
| `docs/style_reference/ref_04_style_modeling_demo.mp4` | `1280×720 @ 24fps` 8.0s MP4 | **动态建模与运镜参考视频**：包含 3.0s 高清体素堆叠入场＋丁达尔光柱＋火星动效、2.5s 羽化点云穿梭、2.5s 暗夜兵棋推演，用于校准真实运动节奏与帧率顺滑度。 |

---

## 二、当前旗舰风格契约：`epic_sacred_cosmos`

### 1. 基础画布与节奏规范
- **分辨率与帧率**：`1280 × 720`（16:9），固定 `24 fps`，导出编码 `libx264`（`yuv420p`, `crf=21~23`, `+faststart`），音频 `AAC 192k 立体声`。
- **节拍同步基准**：默认 `80 BPM`（1 拍 = `0.75s` = `18` 帧；4 拍 = `3.0s`；8 拍 = `6.0s`）。
- **节拍冲击衰减曲线**：每一拍的视觉脉冲 `impact` 严格遵循指数衰减：
  $$\text{impact} = e^{-0.28 \times \Delta\text{frames}}$$
  其中 $\Delta\text{frames}$ 为当前帧距离最近一拍的帧数。高潮重拍推动光晕呼吸、标题微缩放（`1.0 + impact * 0.022`）与右上节拍球搏动（`r = 7.0 * (1 + impact * 0.65)`）。

### 2. 深空基底与色彩心理学
- **画布底色**：深空玄蓝 `#090D16`（归一化 RGB `(0.035, 0.051, 0.086)`），禁止使用纯黑 `#000000` 或高饱和亮底。
- **中心径向光晕**：圆心 `(640, 331)`，半径 `665px`，中心颜色为当前场景 `accent`，透明度 `0.14 + impact * 0.18`，边缘平滑衰减至 `0.0`。
- **背景星尘**：`40` 颗缓慢漂浮微粒，避免喧宾夺主。
- **标准情绪色板（`accent` 十六进制）**：

| 情绪 / 叙事主题 | 推荐 Accent 色值 | 典型适用场景 |
| :--- | :--- | :--- |
| 圣火 / 帝国鼎盛 / 王权与经典 | `#F59E0B` / `#EAB308` | 祭坛、皇宫、王朝建立、核心教义 |
| 宇宙 / 哲学 / 神性思辨 | `#38BDF8` / `#60A5FA` | 宇宙模型、三神并立、星空与时间 |
| 战火 / 覆灭 / 宗教冲突 | `#DC2626` / `#EF4444` | 焚城、帝国崩塌、惨烈战役 |
| 神秘 / 交融 / 思想暗流 | `#818CF8` | 希腊化交融、异端思潮、典籍流传 |
| 农耕 / 迁徙 / 新生与存续 | `#10B981` | 绿洲、农耕圣火、海外族群扎根 |
| 史诗黄昏 / 沧桑过渡 | `#F97316` / `#D97706` | 帝国余晖、商路与铁腕改革 |

### 3. HUD 排版与安全区硬性契约
为了保证所有场景信息层级统一、永不遮挡 3D 主体或地图核心，必须严格遵守以下像素坐标：

- **顶部渐变遮罩（Top Scrim）**：`Y = [0, 145px]`，`#090D16` 透明度从 `0.88` 渐变至 `0.0`。
  - **幕次眉标（`act`）**：左对齐 `(56, 26)`，`15px` 无衬线常规体，使用场景 `accent` 色（alpha `215`）。
  - **主标题（`headline`）**：左对齐 `(56, 66)`，`40px` 衬线粗体（`FONT_SERIF_BOLD`），象牙白 `#F8FAFC`，带 `6px` 主题色微辉光，最大宽度 `940px`。
  - **副标题（`subline`）**：左对齐 `(56, 108)`，`21px` 无衬线常规体，冷灰 `#CBD5E1`（alpha `240`），最大宽度 `980px`。
  - **右上节拍球与场次计数**：节拍球中心 `(1128, 54)`；场次如 `23 / 89` 右对齐 `(1224, 54)`，`20px` 无衬线粗体，`#94A3B8`。
- **底部渐变遮罩（Bottom Scrim）**：`Y = [624, 720px]`（高度 `96px`），`#090D16` 透明度从 `0.0` 渐变至 `0.90`。
  - **左下节拍进度条**：起点 `X = 56, Y = 674`，当前拍宽度 `26px`、其余拍 `10px`，高 `7px`，间距 `7px`；已走过拍点用 `accent` 色，未走过用 `rgba(255,255,255,0.18)`。
  - **右下 `#重点词`**：右对齐 `(1224, 678)`，`22px` 无衬线粗体，`accent` 色，随重拍微缩放 `1.0 + impact * 0.03`。
- **主体视觉安全区**：**`Y = [145px, 624px]`**。所有 3D 体素、点云模型和兵棋地图核心视觉必须落在此垂直区间内。

---

## 三、三大视觉模态的精确复刻配方

在剧本与时间轴中，必须遵循 **“历史进程用兵棋、器物/地标/人物/时间节点用高清体素、抽象哲学/宇宙观用点云”** 的分工原则：

### 模态 1：`voxel_3d`（Minecraft / MagicaVoxel 级高清无缝体素）
- **核心建模规范（详见 `docs/ai_3d_modeling_prompt_spec.md`）**：
  1. 必须使用 `scripts/voxel/hd_grid.py` 的 `HDVoxelGrid` 整数晶格构建实体，严禁用随机浮点散点冒充体素。
  2. **零空隙（Watertight）**：每个体素块紧密贴合（6-连通），必须通过 `grid.validate_watertight()` 校验（孤立体素数 = `0`）。
  3. **内腔剔除与缝隙 AO**：导出前执行 6-邻域内部剔除，保留外壳表面并计算凹角环境光遮蔽（AO）。
- **核心渲染参数**：
  - `voxelSize`：常规场景 `0.025`，单品英雄特写 `0.018~0.022`。
  - `maxVoxels`：默认 `18000`（超限时必须使用 `np.linspace` 均匀采样，禁止截断尾部）。
  - **三面实体受光**：渲染器以 `1.04×` 微重叠绘制 3D 立方体可见三面，光照系数固定为 **顶面 `1.18×` / 左面 `0.98×` / 右面 `0.68×`**，不透明 `OPERATOR_OVER` 画家算法排序，彻底杜绝空洞感。
- **体素专属动效（10 种刚体动画）**：
  `voxel_flame_flicker`、`voxel_wing_articulate`、`voxel_turntable_gear`、`voxel_column_ripple`、`voxel_beat_extrude`、`voxel_block_levitate`、`voxel_ember_ascend`、`voxel_quake_shift`、`voxel_figure_march`、`voxel_piston_build`。
- **体素专属特效（6 种，每场推荐组合 2~3 种）**：
  `sunbeam_shafts`（丁达尔斜射光柱）、`ember_sparks`（上升火星）、`rim_firelight`（底部暖火反光）、`block_edge_glow`（方块晶边发光）、`scanline_blueprint`（激光扫描带）、`ambient_mist`（低空薄雾）。
- **体素 3D 转场（6 种）**：
  `voxel_drop_stack`（从天而降堆叠）、`voxel_layer_print`（逐层 3D 打印）、`voxel_explode_assemble`（爆炸碎片聚合）、`voxel_vortex_coalesce`（螺旋漩涡聚拢）、`voxel_flip_construct`（翻转拼装）、`flythrough`（镜头穿越）。

### 模态 2：`point_cloud`（羽化发光全息点云）
- **核心渲染参数**：`pointSize = 4.0`，`feather = 2.0`，`glow = 0.4`。
- **材质特征**：采用柔和羽化圆点与加法光晕（Additive Glow），呈现星云与全息投影质感。
- **适用边界**：仅用于宏观宇宙、哲学概念、抽象神性或能量流，不用于需要清晰实体结构的建筑/器物（后者一律用 `voxel_3d`）。

### 模态 3：`wargame_map`（2D 暗夜矢量军事兵棋）
- **核心主题**：`mapTheme = "topo_night"`（深海蓝暗底 + 细等高线 + 高亮发光国界/行军箭头）。
- **叙事特征**：通过平滑推拉摇移（Pan & Zoom）、分拍激活的虚实箭头与地标脉冲点，直观交代跨世纪的帝国扩张、迁徙路线与战役推进。

---

## 四、给 DeepSeek / 外部 AI 的“零偏差复刻”Prompt 模板

当你希望 **DeepSeek** 或其他 AI 按照本引擎的风格编写新剧本、或生成新的高清体素建模代码时，可将以下提示词直接作为 System Prompt（并附上 `docs/style_reference/ref_01_style_triad_overview.png` 等参考图）：

```markdown
你现在是 Vibe Beat-Sync 引擎（v6.3）的视觉导演与 3D 体素建模工程师。
请严格遵循以下视觉风格规范（风格 ID：`epic_sacred_cosmos`），不得偏离参数：

1. 画布与节奏：1280×720 @ 24fps，80 BPM（4拍=3s，8拍=6s）；深空玄蓝底色 #090D16；主体必须留在安全区 Y=[145, 624]，顶部 145px 与底部 96px 留给 HUD。
2. 三模态分工：
   - 历史迁徙/战争/疆域变化 → `wargame_map`（`mapTheme="topo_night"`）
   - 具体建筑/器物/人物/铭文/时间地标 → `voxel_3d`（Minecraft/MagicaVoxel 级高清无缝体素）
   - 抽象哲学/宇宙观/神性意象 → `point_cloud`（`pointSize=4.0, feather=2.0, glow=0.4`）
3. 高清体素硬性标准：
   - 使用 `scripts/voxel/hd_grid.py` 中的 `HDVoxelGrid` 整数网格建模，严禁随机散点；
   - 所有体素必须 6-连通零空隙（`validate_watertight()` 孤立体素 = 0）；
   - `voxelSize=0.025`（特写 `0.018`），`maxVoxels=18000`；
   - 必须从 10 种体素刚体动效（如 `voxel_flame_flicker` / `voxel_piston_build` / `voxel_turntable_gear`）、6 种特效（推荐 `["sunbeam_shafts", "ember_sparks"]`）和 6 种 3D 转场（如 `voxel_drop_stack` / `voxel_layer_print`）中合理搭配。
4. 色彩：根据叙事氛围从标准色板选取 `accent`（圣火/王权 `#F59E0B`、哲学 `#38BDF8`、战火 `#DC2626`、交融 `#818CF8`、新生 `#10B981`）。
```

### AI 产出自动化自检清单（8 项）
1. [ ] 场景 `accent` 是否符合情绪色板，无刺眼荧光纯白底？
2. [ ] 所有体素资产是否使用 `HDVoxelGrid` 且通过 `validate_watertight()`（0 孤立体素）？
3. [ ] 点云场景是否保持 `pointSize=4.0, feather=2.0, glow=0.4`？
4. [ ] 体素场景是否配置了 `voxelTransition` 与 2~3 个 `effects`？
5. [ ] 每个场景节拍数是否为 4 的倍数（常规 4 拍或 8 拍）？
6. [ ] 标题长度是否控制在 22 个汉字以内、副标题 36 字以内（不触发裁切）？
7. [ ] 3D 相机 `zoom` 是否控制在 `0.95 ~ 1.35`，确保模型完整落在 `Y=[145, 624]` 安全区内？
8. [ ] 是否已通过 `python3 scripts/render_video.py --preview` 抽帧肉眼核验？

---

## 五、可扩展视觉风格插件接口（Style SDK · `scripts/styles/`）

为方便日后一键切换或扩展全新视觉风格（如赛博霓虹、东方水墨、工程蓝图、粘土/像素风等），引擎 v6.3 已将视觉风格从 `render_video.py` 完全解耦为插件系统。

### 1. 内置 5 套开箱即用风格预设

查看所有已注册风格：
```bash
python3 scripts/render_video.py --list-styles
```

| `style_id` | 中文名称 | 底色 / 默认主色 | 体素默认特效 | 屏幕后处理 `post_fx` |
| :--- | :--- | :--- | :--- | :--- |
| `epic_sacred_cosmos` | **深空史诗圣火风（默认）** | `#090D16` / `#F59E0B` | `sunbeam_shafts`, `ember_sparks` | 无（纯净深空） |
| `cyber_neon` | **赛博霓虹全息风** | `#060714` / `#00F0FF` | `block_edge_glow`, `scanline_blueprint` | `scanlines`, `vignette` |
| `ink_wash` | **东方水墨玄雅风** | `#11151C` / `#DC2626` | `ambient_mist`, `sunbeam_shafts` | `vignette` |
| `parchment_chronicle` | **古典史书羊皮卷风** | `#17120C` / `#EAB308` | `rim_firelight`, `sunbeam_shafts`, `ambient_mist` | `vignette` |
| `blueprint_cad` | **工业工程蓝图风** | `#081A33` / `#38BDF8` | `scanline_blueprint`, `block_edge_glow` | `blueprint_grid` |

### 2. 三种切换方式（优先级：单场景 > 命令行 > 时间轴全局 > 默认）
1. **命令行整片一键换肤**（无需修改任何剧本或代码）：
   ```bash
   python3 scripts/render_video.py --style blueprint_cad --output out/demo_blueprint.mp4
   ```
2. **时间轴全局声明**：在 `src/generated/timeline.json` 的 `meta` 中添加 `"style": "ink_wash"`。
3. **单场景混搭风格**：在任意单个 `scene` 字典中添加 `"style": "cyber_neon"`，即可实现“回忆用羊皮卷、现代拆解用蓝图风”的跨风格剪辑。

### 3. 如何开发并注册你自己的新风格插件（无需改动 `render_video.py`）

在 `scripts/styles/` 下新建文件（或在 `presets.py` 末尾追加），继承 `BaseStylePlugin` 并注册即可：

```python
from styles.base import StyleProfile, BaseStylePlugin
from styles.presets import register_style

class RetroArcadeStyle(BaseStylePlugin):
    """自定义新风格示例：复古街机 CRT 风格"""
    def apply_post_overlay(self, ctx, width, height, accent_rgb, impact, t_sec):
        # 1. 复用内置 scanlines / vignette / blueprint_grid
        super().apply_post_overlay(ctx, width, height, accent_rgb, impact, t_sec)
        # 2. 追加自定义屏幕特效（例如四角荧光瞄准框）
        ctx.save()
        ctx.set_source_rgba(accent_rgb[0], accent_rgb[1], accent_rgb[2], 0.35 + impact * 0.25)
        ctx.set_line_width(2.0)
        ctx.rectangle(24, 24, width - 48, height - 48)
        ctx.stroke()
        ctx.restore()

register_style(RetroArcadeStyle(StyleProfile(
    style_id="retro_arcade",
    display_name="复古街机像素风",
    description="紫黑街机底色＋高对比荧光边框＋扫描线",
    bg_rgb=(0.04, 0.02, 0.08),
    default_accent="#A855F7",
    scrim_rgb=(0.04, 0.02, 0.08),
    star_count=60,
    point_cloud_defaults={"pointSize": 4.5, "feather": 1.2, "glow": 0.5},
    voxel_defaults={"voxelSize": 0.028, "maxVoxels": 16000, "effects": ["block_edge_glow"]},
    wargame_defaults={"mapTheme": "topo_night"},
    post_fx=["scanlines", "vignette"],
)))
```

只要在 `scripts/styles/__init__.py` 中导入你的插件模块，即可立即通过 `--style retro_arcade` 全局启用！
