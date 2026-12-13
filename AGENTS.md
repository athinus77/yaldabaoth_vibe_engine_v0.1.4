# 亚达巴多-vibe引擎v0.1.3
> **全 AI 模型通用指令集（Universal AI Agent Specification）**
> 本文件遵循开放标准 `AGENTS.md`，同时适用于 **OpenCode、Antigravity、Cursor、Windsurf、Cline / Roo Code、Claude Code、Codex、Goose** 等任意 AI 软件，以及 **DeepSeek、通义千问 (Qwen)、Kimi、智谱 GLM、豆包、MiniMax、Claude、GPT、Gemini、本地 Ollama** 等任意大模型 API。

---

## 0. 开工第一步（所有 AI 必须执行）
在修改代码、编写剧本或渲染视频前，先在项目根目录运行环境自检（Windows PowerShell 请先设 `$env:PYTHONUTF8="1"`）：

```bash
python scripts/doctor.py --json
```
- 检查 `ready_for_video`、`ffmpeg`、`fonts.sans_bold` 及 3D/2D 资产数量。
- **禁止硬编码任何 Linux 或容器绝对路径**（如 `<容器绝对路径>`、`/usr/share/fonts/...`）；所有路径必须相对于引擎根目录，字体一律通过 `engine.fonts.resolve_cjk_font()` / `load_cjk_font()` 获取，所有文本文件读写必须显式传入 `encoding="utf-8"`。

---

## 1. 强制六阶段 AI 视频生产规范（详见 `docs/ai_video_production_workflow.md`）
凡涉及制作新视频，**无论使用哪家 AI 或哪款软件，都必须严格按顺序执行以下 6 个阶段，不得跳步**：

1. **阶段 1 · 主题收集与深度资料（7,000+ 中文字）**
   - 用户描述主题后，收集并整理 **7,000 字以上**的结构化背景资料（历史/文本/符号/视觉锚点/争议点）。
   - *工具适配*：若当前 AI 软件具备联网搜索或 MCP 检索工具则优先联网核验；若为纯离线/纯文本 API（如部分 OpenCode 配置），基于可靠知识撰写并明确标注待核验处，或请用户提供参考文档。
2. **阶段 2 · 制作规格确认（必经审批门）**
   - 在写剧本前，必须先向用户确认：
     - **节奏参数**：单个场景动画秒数、镜头运镜方式、文字/画面停留秒数；
     - **视觉风格**：3D 纯点云 / 体素 / 2D 像素 / 混合风；
     - **目标时长**与画幅比例（默认 16:9 `1280x720`）；
     - **法律规范与禁忌清单**：版权边界、合规要求、需绝对避免出现的物品/符号/画面。
3. **阶段 3 · 编写详细节拍剧本**
   - 仅在用户确认阶段 2 后，撰写完整分镜剧本（含场景编号、时间/拍数、旁白、3D/2D 元素、运镜、光照与情绪曲线）。
4. **阶段 4 · 渲染前交付包与用户审核门（渲染前必须暂停等待用户确认）**
   - 剧本完成后、**开始渲染视频之前**，必须一次性完成以下 4 项：
     1. **绘制视频封面（16:9）**：
        - 若当前 AI 软件具备生图工具，可调用生图工具生成；
        - 若为纯文本/代码 API（如 OpenCode + DeepSeek / Qwen / Kimi / GLM），**直接调用引擎内置零 API 封面生成器**：
          ```bash
          python scripts/generate_cover.py --title "视频主标题" --subtitle "副标题" --elements pleroma_monad_one,archon_yaldabaoth --palette sacred_gold --out out/cover.png
          ```
     2. **撰写视频简介**（标题方案、平台简介、标签与 CC-BY 音乐署名模板）。
     3. **推荐可直接使用的非 AI 无版权 BGM**（严禁使用 AI 生成音乐；严禁只丢网站首页；直接给出具体可下载曲名、作者、时长、BPM 与 CC0/CC-BY 协议；注意 FreePD 已关闭，禁止推荐）。
     4. **引擎素材审计与用户审核**：盘点本剧本中可沉淀进引擎的新元素，**先征得用户同意再决定是否新增**；同时请用户审核剧本，并上传选定的 BGM 与修改版剧本（若用户未上传新剧本，则默认沿用当前生成的剧本）。
5. **阶段 5 · 按 BGM 节拍渲染 Vibe 视频**
   - 将用户上传的 BGM 放入 `public/music/`，运行 `python scripts/build_beats.py`（内置零依赖纯 NumPy + `ffmpeg` 声学 BPM 与相位检测，无需 `librosa`），再运行 `python scripts/render_video.py --output out/<name>.mp4`（或 Windows 执行 `./build.ps1`、Linux/macOS 执行 `./build.sh`）。
6. **阶段 6 · 最终交付包**
   - 向用户返回：**① 更新后的纯净版引擎压缩包（汇报精确 MB 体积）+ ② 最终渲染视频 + ③ 修改记录（Changelog）**。

---

## 2. 引擎资产复用、压缩与纯净版铁律
- **先复用再新建**：所有换色/变体 3D 模型必须使用 `ElementAssetStore.save_variant()`（`variant_of` + `palette_remap` + 轻量 `addons`，约 0.6 KB/个），禁止复制重复 `.npz` 文件；新几何体一律以 `compact=True`（`q16_u8` 量化）保存。
- **严格体积控制**：纯净版 `.zip` 始终远低于网页 AI 上传上限与远端沙盒配额，每次打包必须排除 `out/`、`public/`、`__pycache__/`、`data/script.json`、`src/generated/timeline.json`、一次性项目脚本及所有 `.mp4/.mp3/.wav/.pyc` 文件，并汇报精确体积。
- **游戏与视频双模共用**：本引擎同时服务于 2D/3D 实时游戏与节拍同步视频；每次完成视频或游戏项目后，都应做一次可复用素材审计并询问用户是否纳入引擎。

---

## 剧本与视频场景生成规范（v0.1.1 强制三层结构）
凡编写剧本与规划场景，**必须先做对象拆解、主体高亮与交互建模，再进入 3D 场景合成**，每个场景在剧本与 `data/script.json` 中均须包含以下三层：

1. **① 对象分离（Objects / `layers`）**：
   - 先分离出该场景中出现的所有独立对象（例如：`太一`、`水面`；或 `犹大`、`耶稣`），分别指定 `layer_id`、`element_id`、`role`（`subject` / `secondary` / `environment` / `prop`）与空间坐标 `transform.pos`。
2. **② 主体标注与显眼视觉特征（`subject` + `subject_highlight`）**：
   - 明确指定本场视觉主体（例如“犹大与耶稣交谈”→ 主体为 `犹大`），并为主体赋予可被引擎直接执行的显眼特征：
     - `scale_boost`（更大，默认 `1.25`）
     - `brightness_boost`（更亮，默认 `1.40`）
     - `size_boost`（粒子更饱满，默认 `1.15`）
     - `halo_ring`（加 3D 点云光圈：`crown` 头顶光环 / `ground_ring` 脚下聚光环 / `double_orbit` 双环光圈，可指定 `halo_color`）
     - `dim_others`（轻微压暗非主体配角，默认 `0.78`，突出视觉主次）
3. **③ 对象关系与交互建模（`interactions`）**：
   - 显式写出对象之间的交互关系及具象 3D 视觉形态，由 `scripts/scene_graph/interaction_builder.py` 直接合成为 3D 点云几何叠加进场景：
     - `light_beam`：凝视光柱/神圣光束（例：`太一 → 水面：凝视（一道光柱）`）
     - `energy_arc`：交谈/神启能量弧线（例：`耶稣 → 犹大：隐秘启示交谈`）
     - `ripple_ring`：水面涟漪/圣言波纹
     - `chain_bind`：执政官束缚锁链
     - `orbit_stream`：环绕星流轨道

### 标准场景剧本示例（JSON 映射，可直接喂给点云/体素渲染器）
```json
{
  "subject": "太一",
  "subject_highlight": {
    "scale_boost": 1.28,
    "brightness_boost": 1.45,
    "halo_ring": true,
    "halo_style": "double_orbit",
    "halo_color": "#FFE28A",
    "dim_others": 0.76
  },
  "layers": [
    {"layer_id": "太一", "element_id": "pleroma_monad_one", "role": "subject", "transform": {"pos": [0, 1.3, 0]}},
    {"layer_id": "水面", "element_id": "water_cascade_stream", "role": "environment", "transform": {"pos": [0, -0.7, 0]}}
  ],
  "interactions": [
    {"from": "太一", "to": "水面", "relation": "凝视", "visual_type": "light_beam", "color": "#FFF0B8"},
    {"from": "太一", "to": "水面", "relation": "倒影涟漪", "visual_type": "ripple_ring", "color": "#9FE8FF"}
  ]
}
```
