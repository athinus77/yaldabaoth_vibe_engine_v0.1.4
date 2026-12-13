# 亚达巴多-vibe引擎v0.1.3

本文件为通用规则入口适配器，权威规范位于仓库根目录 **`AGENTS.md`** 与 **`docs/ai_video_production_workflow.md`**。

## 强制执行清单（所有 AI 与软件通用）
1. **开工先自检**：运行 `python scripts/doctor.py --json` 检查环境、依赖、ffmpeg、中文字体与资产库。
2. **严格执行六阶段 AI 视频生产规范**：
   - 阶段 1：收集 7,000+ 中文字深度背景资料；
   - 阶段 2：向用户确认节奏（动画/运镜/停留秒数）、风格、时长、法律规范与禁忌物品；
   - 阶段 3：用户确认后再写详细节拍剧本；
   - 阶段 4：渲染前绘制 16:9 封面（纯文本 API 直接运行 `python scripts/generate_cover.py`）、写简介、直接推荐可用非 AI 无版权 BGM（不给网站）、审计并确认是否新增引擎素材、请用户审核剧本并上传 BGM / 修改版剧本；
   - 阶段 5：用 `scripts/build_beats.py`（内置零依赖纯 NumPy+ffmpeg 测拍）与 `scripts/render_video.py` 渲染视频；
   - 阶段 6：返回纯净版引擎压缩包（汇报精确体积）、最终视频与修改记录。
3. **跨平台与编码铁律**：禁止硬编码 `<容器绝对路径>` 或 Linux 字体路径；字体调用 `engine.fonts`；文件读写显式 `encoding="utf-8"`。
4. **资产复用与体积红线**：变体模型必须使用 `save_variant()` + `q16_u8` 压缩，纯净版禁止包含视频/音频/缓存/一次性剧本。

5. **v0.1.1 场景剧本三层建模规范**：每个场景必须先分离对象（`layers`）、明确主体并赋予显眼特征（`subject` + `subject_highlight`：更亮/更大/加光圈）、显式写出对象关系与交互（`interactions`：如 `太一 → 水面：凝视 [light_beam]`），并直接反馈到 3D 场景合成器。
