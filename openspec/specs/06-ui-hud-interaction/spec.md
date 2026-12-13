# Spec 06: 响应式 UI 控件系统、按钮交互与双模 HUD

## 1. 模块目标
构建完整、美观、支持高清中文排版的保留模式（Retained-Mode）UI 引擎，支持游戏所需的按钮、菜单、血条、背包、对话框，同时 100% 兼容 v6.3 节拍视频的顶部/底部电影 HUD。

## 2. 核心需求（Requirements）

### REQ-06.1 锚点式响应式布局引擎（`UICanvas` & `UINode`）
- 每个 `UINode` 支持：
  - `anchor`（9 宫格锚点：`TOP_LEFT`, `TOP_CENTER`, `CENTER`, `BOTTOM_RIGHT`, `STRETCH` 等）
  - `offset` / `size`（像素或百分比）
  - `padding` / `margin` / `z_index` / `visible` / `opacity`
- 内置自动布局容器：`Panel`（圆角矩形 + 边框 + 背景毛玻璃/暗底）、`VBoxLayout`、`HBoxLayout`、`GridLayout`、`ScrollView`。
- 窗口从 `1280×720` 缩放至 `1920×1080` 或 `2560×1440` 时，所有 UI 控件按锚点与参考分辨率等比自适应，绝不溢出或错位。

### REQ-06.2 核心交互控件清单（Widgets）
1. **`Button`（按钮）**：
   - 四态视觉切换：`NORMAL`、`HOVER`（主题色高亮发光 + 轻微放大 `1.03×`）、`PRESSED`（按压下沉 `0.97×`）、`DISABLED`（灰阶不可点击）。
   - 支持图标 + 中文文本、点击回调 `on_click`、悬停/点击音效钩子、以及键盘方向键/手柄焦点导航。
2. **`Toggle` / `Checkbox`（开关与复选框）**：用于开启/关闭阴影、Bloom、扫描线、全屏等选项。
3. **`Slider`（滑动条）**：拖拽调节音量、相机灵敏度、时间轴进度、光源强度。
4. **`ProgressBar`（进度条/血条/节拍条）**：平滑缓动填充动画，支持横向/圆形。
5. **`Label`（高清中文文本）**：通过 `PyCairo` 渲染带描边/发光阴影的高 DPI 字体纹理并缓存（LRU Cache），完整复刻 v6.3 的 `FONT_SERIF_BOLD` / `FONT_SANS_BOLD` / `FONT_SANS_REG` 质感。
6. **`TextInput`（文本输入框）**：支持光标闪烁、退格与提交回调（用于存档命名、输入指令）。
7. **`Dropdown`（下拉选择器）**：如实时切换 `Style SDK` 5 套风格预设。
8. **`ModalDialog` & `DialogueBox`（弹窗与剧情对话框）**：支持打字机逐字显示、选项按钮分支（可直接对接文字冒险/RPG 对话！）。
9. **`Tooltip`（悬浮提示框）**：鼠标悬停物品槽或兵棋军标时自动跟随防出屏弹出。

### REQ-06.3 双模 HUD 桥接（`HUDManager`）
- **视频模式 HUD（`VideoBeatHUD`）**：100% 像素级复刻 v6.3 规范——顶部 `145px` 渐变遮罩、左对齐主标 `40px` + 副标 `21px`、右上节拍球与场次计数、底部 `96px` 渐变遮罩、左下节拍点进度条与右下 `#重点词`。
- **游戏模式 HUD（`GameHUD`）**：可自由拼装血量/能量条、小地图、技能/道具快捷栏、右上角交互按钮（如“切换视角”、“切换风格”、“开始录制视频”）、ESC 暂停菜单与主菜单。
- **双模叠加**：允许游戏模式下开启“电影节拍模式”，在游玩时同步叠加节拍视觉 HUD。

## 3. 行为场景（Scenarios）

### Scenario: 主菜单按钮交互与设置面板联动
- **GIVEN** 游戏启动进入主菜单，包含 `Button("开始游戏")`、`Button("播放节拍影片")`、`Button("画面风格")`、`Button("退出")`
- **WHEN** 鼠标悬停在 `Button("开始游戏")` 上并点击
- **THEN** 悬停时按钮边框泛起 `#F59E0B` 辉光并播放轻响，点击后触发 `on_click` 切换至 3D 游戏关卡场景并隐藏主菜单。

### Scenario: 游戏内实时下拉切换 Style SDK 风格
- **GIVEN** 游戏 HUD 右上角挂载 `Dropdown(options=["epic_sacred_cosmos", "cyber_neon", "blueprint_cad", "ink_wash", "parchment_chronicle"])`
- **WHEN** 玩家选择 `"blueprint_cad"`
- **THEN** 画面在下一帧立即切换为普鲁士深蓝底色、工程方格网与激光扫描体素风格，UI 主题色同步更新为 `#38BDF8`。

## 4. 验收标准
- 提供 `demos/demo_03_ui_and_hud.py`，完整测试全部 9 类控件的鼠标点击、拖拽、键盘导航与窗口缩放响应，`pytest tests/test_ui_layout.py` 命中测试 100% 通过。
