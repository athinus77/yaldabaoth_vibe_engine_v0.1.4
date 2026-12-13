# Vibe Beat Sync Wargame Engine v2 — 基础使用说明与 AI 提示词全指南

本引擎基于 `vibe_beat_sync_starter` 全面升级，专为**历史战争科普 / 兵棋推演卡点视频**设计，支持 **100% 纯矢量地图生成**、**真实高程底图拆分锐化**、**战区大倍率自动放大**、**屏幕空间零重叠自动排版** 与 **多核并行高速渲染**。

---

## 一、v2 引擎新增核心能力与目录结构

```text
vibe_beat_sync_starter_v2/
├── data/
│   └── script.json                     # 主剧本与兵棋推演配置（支持 mapMode / geoBounds / autoZoom）
├── public/
│   ├── maps/                           # 锐化底图、战区切片与 tiles_manifest.json
│   └── music/bgm.mp3                   # 卡点背景音乐
├── scripts/
│   ├── build_beats.py                  # 生成精准节拍时间轴 src/generated/timeline.json
│   ├── render_video.py                 # 自动多核并行 PyCairo + FFmpeg 渲染器（--workers N）
│   └── wargame/
│       ├── map_tiles.py                # 【新增】底图超分锐化 + 日夜双主题 + 按战区经纬度自动切块
│       ├── vector_map.py               # 【新增】完全矢量化地图引擎（海洋/省界/山地等高线/双岸河流/城市，支持导出SVG/PNG）
│       ├── label_layout.py             # 【新增】屏幕空间防重叠排版（ScreenLabelPlacer）+ 军标斥力防堆叠 + 防黑边自动镜头
│       ├── renderer.py                 # 【升级】统一整合纯矢量/混合/栅格三模式与 1:1 锐利屏幕文字层
│       └── soviet_symbols.py           # 28 种全时代苏式军标符号库
└── ENGINE_GUIDE_V2.md                  # 本使用说明与提示词文档
```

### 四大核心升级亮点
1. **地图拆分锐化（`map_tiles.py`）**：将原始中/高清地形图自动超分至 `3200×1792` 并执行 UnsharpMask 锐化 + 日/夜战情室调色；同时按指定战区经纬度自动裁切并独立锐化为 `1920×1080` 局部战区切片，附带 `tiles_manifest.json` 精确经纬度边界。
2. **完全矢量化地图（`vector_map.py`）**：支持三种渲染模式（在 `wargame` 配置中设置 `mapMode`）：
   - `"vector"`：**100% 纯矢量模式**，无需外部图片，无限放大不糊，自带海岸线/海洋、省份多边形淡彩填充、省界虚线、省名水印、3 层等高线山地与双岸矢量河流；也可命令行一键导出独立 `.svg` / `.png`。
   - `"hybrid"`：**混合增强模式（默认）**，保留真实高程图质感，叠加无限锐利的矢量河流、历史省界与真实经纬度网格。
   - `"raster"`：仅使用外部底图。
3. **大倍率自动缩放与防黑边（`label_layout.py`）**：支持手动设置 `camera.zoomFrom / zoomTo`（最高 4.5×），或开启 `"autoZoom": true` 由引擎根据当前分镜所有参战单位与交火事件自动计算最佳聚焦中心与倍率，并强制锁死地图边缘杜绝黑边。
4. **屏幕空间自动防重叠（`ScreenLabelPlacer`）**：所有军标、城标和文字全部在 **1:1 屏幕像素空间**绘制（放大 4 倍字号也不膨胀）；先对过近的部队图标执行斥力分散，再按 `部队番号 → 交火标签 → 城市名 → 箭头标注` 优先级做 2D 包围盒碰撞检测（自动避开四角 HUD），冲突时自动寻找无遮挡空位并拉出战术细引线。

---

## 二、制作一条新视频前你需要准备的材料

| 素材类型 | 是否必需 | 说明与规格建议 |
| :--- | :--- | :--- |
| **1. 主题与历史事件线** | 必需 | 明确起止年份、3–6 个大幕、核心战役、参战方与关键地理节点（城镇/河流/港口）。 |
| **2. 背景音乐（`bgm.mp3`）** | 必需 | 推荐免版权/CC BY 史诗节奏曲目（如 Incompetech），确认曲目 **BPM**（太快可取半拍，如 155 BPM → 77.5 BPM），放入 `public/music/bgm.mp3`。 |
| **3. 真实高程底图（可选）** | 可选 | 若用 `hybrid` 模式，从 Wikimedia Commons 或 Natural Earth 下载无字高程图并记下四至经纬度（`latN, latS, lonW, lonE`）；若用 `vector` 纯矢量模式则**无需底图**。 |
| **4. 环境依赖** | 必需 | Python 3.9+（`pip install pycairo pillow numpy`）+ FFmpeg + 本机中文字体（在 `scripts/mg_toolkit.py` 第 15–17 行确认字体路径）。 |

---

## 三、标准工作流（4 步出片）

### 第 1 步：预处理地图（二选一）
- **方式 A：真实底图超分 + 战区拆分锐化**（生成全图日/夜底图 + 局部战区切片）：
  ```bash
  python3 scripts/wargame/map_tiles.py \
    --src raw_ukraine.jpg \
    --out-dir public/maps \
    --prefix ukraine \
    --latN 52.7 --latS 44.1 --lonW 21.5 --lonE 40.7
  ```
- **方式 B：导出 100% 纯矢量地图（SVG 或 PNG）**：
  ```bash
  python3 scripts/wargame/vector_map.py --out public/maps/ukraine_vector.svg --theme topo_day
  python3 scripts/wargame/vector_map.py --out public/maps/ukraine_vector_night.png --theme topo_night --width 2560 --height 1440
  ```
  *(也可直接在 `data/script.json` 的场景里写 `"mapMode": "vector"`，引擎渲染时直接实时生成纯矢量底图，无需预导出 PNG。)*

### 第 2 步：准备剧本与 `data/script.json`
使用下方第四节的提示词让 AI 生成分镜剧本与精确经纬度转换后的 `data/script.json`（替换项目里的 `data/script.json`）。

### 第 3 步：生成卡点时间轴
```bash
python3 scripts/build_beats.py
```
运行后会输出总拍数、总帧数与精确总时长，并写入 `src/generated/timeline.json`。

### 第 4 步：多核并行渲染 MP4 成片
```bash
# 先快速检查预览帧（可选）
python3 scripts/render_video.py --preview

# 正式多核并行渲染（自动调用本机核心，也可用 --workers 指定）
python3 scripts/render_video.py --workers 8 --output out/my_wargame_video.mp4
```

---

## 四、可直接复制使用的 AI 提示词模板

### 提示词 1：搜集历史战役与兵棋地理数据
> 请为我整理【填写历史事件，如：拿破仑远征俄国 / 解放战争三大战役 / 俄国内战马赫诺运动】的完整军事进程（起义/开战、关键战役、转折点、结局）。要求按时间线分 4–6 幕整理，每个阶段必须包含：精确日期、核心城镇与河流名称（附带真实 WGS84 经纬度）、参战双方兵力数字、主攻/迂回/合围/撤退方向，方便直接制作苏式兵棋推演视频。

### 提示词 2：生成卡点分镜剧本（`.txt`）
> 请根据以上史料，为 `vibe_beat_sync_starter_v2` 兵棋引擎编写一份卡点科普剧本。
> - 目标时长：【如 5 分钟 / 8 分钟】
> - 音乐 BPM：【如 114 BPM，或 155 BPM 取半拍 77.5 BPM】
> - 严格使用以下分镜格式：`[分镜N | X拍]`，包含 `大字文案`、`副文案`、`重点词`、`风格色`、`转场`、`画面要求`（标明使用 `topo_day` 或 `topo_night`、`vector` 或 `hybrid` 地图模式、苏式军标类型、渐宽箭头与交火特效）。

### 提示词 3：生成精准坐标的 `data/script.json`
> 请把这份剧本转化为 `vibe_beat_sync_starter_v2` 的 `data/script.json`。
> 1. 地图经纬度边界为：`latN=【52.7】, latS=【44.1】, lonW=【21.5】, lonE=【40.7】`，所有城镇、部队和箭头坐标必须通过公式 `x=(lon-lonW)/(lonE-lonW)*1000`, `y=(latN-lat)/(latN-latS)*560` 精确换算。
> 2. 地图模式设为 `"mapMode": "hybrid"`（或 `"vector"` 纯矢量模式）；局部战役开启 `"autoZoom": true` 或设置 `zoomFrom/zoomTo` 在 `2.5–3.8` 之间放大战场。
> 3. 每个分镜至少包含 2 个移动部队（带 `movePath`）、1–3 条苏式战术箭头与 1 个交火/占领/合围特效，不要留静态画面。

### 提示词 4：扩展其他国家/地区的纯矢量地图（自定义 `atlas.json`）
> 请按照 `scripts/wargame/vector_map.py` 中 `UKRAINE_VECTOR_ATLAS` 的 JSON 结构，生成一份【填写地区，如：中原战区 / 欧洲西线 / 巴尔干半岛】的纯矢量地理数据 `custom_atlas.json`，包含：精确 `bounds`（`latN/latS/lonW/lonE`）、海洋多边形 `seas`、主要山脉 `mountains`、主要省份/行政区多边形与标签坐标 `provinces`、主要河流 `rivers` 与核心城市 `cities`（全部使用真实 WGS84 经纬度）。

---

## 五、常用兵棋配置参数速查表

- **`mapMode`（地图模式）**：`"vector"`（100% 纯矢量）、`"hybrid"`（真实高程底图 + 矢量水系省界）、`"raster"`（纯外部底图）
- **`mapTheme`（主题配色）**：`"topo_day"`（军用纸质地形图）、`"topo_night"`（暗色夜间战情室）
- **`autoZoom`（自动放大）**：`true`（根据当前镜头单位自动缩放居中并锁边防黑边）
- **常用苏式军标（`branch`）**：`hq`（司令部燕尾旗）、`infantry`（步兵）、`cavalry`（骑兵）、`chariot`（塔昌卡/战车）、`armor`（坦克）、`artillery`（火炮）、`rocket_artillery`（火箭炮）、`engineer`（工兵渡河）、`fort`（筑垒要塞）、`navy`（舰队）、`air`（航空兵）、`supply_depot`（补给站）、`camp`（营寨）
- **战术箭头（`arrows[].kind`）**：`attack`（渐宽主突）、`flank`（钳形迂回）、`counterattack`（反突击）、`retreat`（虚线撤退）、`supply`（流动补给线）、`feint`（佯攻）、`defense`（阻击）
- **交火特效（`events[].kind`）**：`clash`（激战星爆）、`barrage`（炮火准备）、`encirclement`（动态合围圈）、`capture`（插旗占领）
- **阵营色（`faction`）**：`red`（红军 `#C81E1E`）、`blue`（白军/蓝方 `#1D4ED8`）、`neutral`（黑军：白天深黑/夜间亮琥珀金）、`gold`（同盟国 `#B45309`）、`green`（绿军/民族主义军 `#15803D`）
