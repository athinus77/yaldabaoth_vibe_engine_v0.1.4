# 亚达巴多-vibe引擎v0.1.3（Antigravity 工作区规则）

本仓库为 **亚达巴多-vibe引擎v0.1.3**。
请严格遵循仓库根目录的 **`AGENTS.md`** 以及 **`docs/ai_video_production_workflow.md`** 中的全部规范：

1. **开工先自检**：运行 `python scripts/doctor.py --json` 确认 Python、依赖、ffmpeg、中文字体与资产库状态。
2. **强制六阶段视频流程**：
   - 阶段 1：收集 7,000+ 中文字深度资料；
   - 阶段 2：向用户确认节奏（动画秒数、运镜、停留秒数）、风格、时长、法律规范与禁忌物品；
   - 阶段 3：确认后再写详细节拍剧本；
   - 阶段 4：渲染前绘制 16:9 封面（支持外部生图或内置零 API `scripts/generate_cover.py`）、写简介、直接推荐可用非 AI 无版权 BGM（不给网站）、盘点候选新素材并征求用户同意、等待用户审核剧本并上传 BGM / 修改版剧本；
   - 阶段 5：用 `scripts/build_beats.py`（纯 NumPy+ffmpeg 自动测拍）与 `scripts/render_video.py` 渲染视频；
   - 阶段 6：返回纯净版引擎压缩包（汇报精确体积）、最终视频与修改记录。
3. **跨平台与编码**：所有脚本禁止硬编码 Linux 路径，字体一律调用 `engine.fonts`，文本文件读写一律显式 `encoding="utf-8"`。
4. **模型复用与体积控制**：换色/变体模型必须使用 `save_variant()` + `q16_u8` 压缩，纯净版禁止包含视频/音频/缓存/一次性剧本。

5. **v0.1.1 场景剧本三层建模规范**：每个场景必须先分离对象（`layers`）、明确主体并赋予显眼特征（`subject` + `subject_highlight`：更亮/更大/加光圈）、显式写出对象关系与交互（`interactions`：如 `太一 → 水面：凝视 [light_beam]`），并直接反馈到 3D 场景合成器。
