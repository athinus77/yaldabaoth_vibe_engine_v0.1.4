# Spec 08: 事件总线、游戏脚本系统、调试检视器与打包发布

## 1. 模块目标
提供游戏开发必备的逻辑编排基础设施（事件解耦、行为脚本、有限状态机、存档系统）、内置可视化调试检视器（Dev Inspector），以及一键打包独立游戏（`.exe`）与视频（`.mp4`）的发布流水线。

## 2. 核心需求（Requirements）

### REQ-08.1 全局事件总线（`EventBus`）与行为脚本（`Behavior`）
- `EventBus` 支持强类型/字符串主题发布订阅（`subscribe`, `unsubscribe`, `emit`, `emit_deferred`），彻底解耦物理触发器、UI 按钮、音频与剧情逻辑。
- `Behavior` 基类提供类似 Unity `MonoBehaviour` / Godot `Node` 的标准生命周期钩子：
  - `on_start(world, entity)`
  - `on_update(dt)`（每渲染帧）
  - `on_fixed_update(fixed_dt)`（每物理帧）
  - `on_beat(beat_idx, impact)`（每音乐节拍——Vibe 引擎特色！）
  - `on_destroy()`
- 内置通用 `StateMachine`（有限状态机，用于 NPC AI、Boss 阶段、游戏主流程 `MENU → PLAYING → PAUSED → CUTSCENE → GAME_OVER`）。

### REQ-08.2 存档与配置持久化（`SaveManager`）
- 支持将玩家位置、物品栏、任务标记、剧情进度与用户设置（音量、键位、画面风格）序列化为带版本号与校验和的 JSON 存档文件（`saves/slot_1.json`），支持快速存档/读档（`F5/F9` 或菜单按钮）。

### REQ-08.3 内置开发者调试检视器（`DevInspector` · 按 `F12` 开关）
- 实时悬浮面板（基于引擎自身 UI 系统或 `imgui`），提供：
  - **场景层级树**：查看/显隐/选中任意实体；
  - **属性实时编辑**：拖动修改 `Transform3D`、光源颜色/强度、`Style SDK` 预设、Bloom 阈值；
  - **性能监控器**：实时 FPS、帧耗时（CPU/GPU）、DrawCall 次数、活跃体素数/点数/刚体数；
  - **调试线框开关**：一键显示碰撞体绿框（Colliders）、光源图标与物理射线；
  - **双模快速切换**：一键在 `Game Play` / `Director FreeCam` / `Video Preview` 间切换。

### REQ-08.4 统一 CLI 与打包发布（`engine/cli.py`）
提供统一命令行入口：
- `python3 -m engine.cli play <scene.vscene.json>` — 启动实时游戏窗口
- `python3 -m engine.cli render --timeline <timeline.json> --style <id> --output <out.mp4>` — 启动确定性 GPU 视频渲染
- `python3 -m engine.cli import-v6 <timeline.json> --out <scene.vscene.json>` — 将 v6.3 视频剧本一键转为可交互 3D 场景
- `python3 -m engine.cli build-exe <entry_scene> --out dist/` — 调用 PyInstaller 打包 Windows 独立可执行游戏（自动携带 Shader、字体、选中资产与默认配置）。

## 3. 验收标准
- `pytest tests/test_scripting_save.py` 全部通过；`F12` 可在所有 Demo 中正常唤出并实时修改光源与体素位置；`build-exe` 脚本可正确生成打包配置文件。
