# Spec 07: 3D 空间音频、节拍时钟与确定性视频录制管线

## 1. 模块目标
打通“游戏交互”与“Vibe 节拍视频”之间的核心动脉：构建支持 3D 空间定位的实时音频系统、全局 `BeatClock` 节拍同步器，以及基于 GPU FBO 的确定性视频离线渲染/实时录制管线。

## 2. 核心需求（Requirements）

### REQ-07.1 多总线音频引擎与 3D 空间音效（`AudioEngine`）
- **4 条独立混音总线**：`Master`、`BGM`（流式音乐循环/淡入淡出）、`SFX`（并发音效池，支持 Pitch 微随机防听觉疲劳）、`Voice/UI`（按钮点击/旁白）。
- **3D 空间音频（`AudioSource3D` + `AudioListener`）**：
  - 根据声源实体与相机/玩家监听器的距离计算反比衰减（`min_dist`, `max_dist`, `rolloff`）。
  - 根据声源相对监听器的左右夹角实时计算立体声声像（Stereo Panning）。
  - 典型应用：靠近圣火祭坛时火焰噼啪声逐渐变大，转身时声音从左耳平滑移至右耳。

### REQ-07.2 全局节拍时钟（`BeatClock`）与时间轴编排器（`TimelineSequencer`）
- 支持读取 `build_beats.py` 生成的节拍数组或直接配置 BPM（如 `80 BPM`），每帧输出精确的 `beat_idx`, `beat_f`, `impact = exp(-0.28 * delta_frames)`。
- **双模通用**：
  - 在 **游戏模式** 下：`EventBus` 每拍广播 `on_beat(beat_idx)`，驱动环境火光闪烁、节拍机关律动、BGM 同步粒子喷发。
  - 在 **视频模式** 下：`TimelineSequencer` 完整驱动 v6.3 的 `timeline.json`（场景切换、23 种 `motion` 动画、6 种 `voxelTransition`、相机关键帧插值与转场遮罩）。

### REQ-07.3 确定性 GPU 视频录制与导出管线（`VideoCapturePipeline`）
- **模式 A：离线确定性渲染（`--mode video`）**：
  - 替代旧版 CPU `render_video.py`，以固定 `dt = 1/24s`（或 `1/60s`）步进全部系统（含物理、粒子、光照与时间轴），每帧从 GPU 主 FBO 异步/PBO 读回 BGRA 像素流，直接管道推给 `FFmpeg` 封装 `H.264 + AAC 192k` MP4。
  - 相比 v6.3 CPU 渲染提速 **5× ~ 15×**，同时画质跃升为实时阴影 + PBR + HDR Bloom！
- **模式 B：游戏内实时录屏（`F9` 快捷键或 UI 录制按钮）**：
  - 玩家在玩游戏或自由漫游时，按 `F9` 即可直接将当前视角（可选是否隐藏调试 UI）无损录制成 MP4 短片。

## 3. 行为场景（Scenarios）

### Scenario: v6.3 剧本通过 v7.0 GPU 管线离线出片
- **GIVEN** 现有的 `src/generated/timeline.json` 与 `public/music/bgm.mp3`
- **WHEN** 执行 `python3 -m engine.cli render --timeline src/generated/timeline.json --style epic_sacred_cosmos --output out/v7_demo.mp4`
- **THEN** 引擎以无头 GPU 模式确定性渲染全部场景并混流 BGM，输出 `1280×720 @ 24fps` 音画完全同步的 MP4，包含真实阴影与 Bloom 光效。

### Scenario: 游戏内实时录制玩家操作
- **GIVEN** 玩家正在 `REALTIME_GAME` 模式下探索 3D 体素神殿
- **WHEN** 玩家点击 HUD 上的 `Button("录制视频")`（或按 `F9`），漫游 5 秒后再次点击停止
- **THEN** 在 `out/recordings/` 下生成一段完整的 5 秒 MP4 视频，且录制期间游戏帧率无明显卡顿。

## 4. 验收标准
- `pytest tests/test_audio_video.py` 通过：离线渲染 48 帧（2.0s @ 24fps）MP4 通过 `ffprobe` 校验分辨率、帧率与时长误差 `< 0.05s`；3D 空间声源左右平移 panning 数值符合余弦投影。
