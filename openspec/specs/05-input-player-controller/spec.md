# Spec 05: 输入管理系统与玩家控制器（3D + 2D 全模式）

## 1. 模块目标
提供跨设备、可重绑定的统一输入层（键盘、鼠标、手柄）以及 5 套开箱即用的玩家/相机控制器，使引擎可直接开发第一人称探索、第三人称动作、俯视角策略兵棋、2D 平台/RPG 以及影视导演自由漫游。

## 2. 核心需求（Requirements）

### REQ-05.1 动作映射型输入管理器（`InputManager`）
- **输入抽象**：业务与控制器代码禁止硬编码键位，必须通过语义化 `Action` 与 `Axis` 查询：
  - `is_action_pressed(action)`（持续按住）
  - `is_action_just_pressed(action)`（本帧刚按下，严格在固定步长内不漏帧）
  - `is_action_just_released(action)`
  - `get_axis(negative_action, positive_action) -> float`（`-1.0 ~ 1.0`）
  - `get_vector2(left, right, down, up) -> vec2`（自动归一化防斜向超速）
  - `mouse_delta`, `mouse_pos`, `scroll_delta`
- **默认动作映射配置文件（`config/input_map.json`）**：支持玩家在游戏内“设置菜单”实时改键并保存，支持 GLFW 手柄（Xbox/DualSense 摇杆死区 `deadzone=0.15`）。
- **输入拦截优先级**：当 UI 模态窗口打开或 `TextInput` 获得焦点时，`UI` 层优先消费鼠标/键盘事件，阻止穿透触发玩家移动或开火。
- **光标模式管理**：支持 `CURSOR_NORMAL`（UI/兵棋模式）、`CURSOR_LOCKED`（FPS 鼠标锁定视角，按 `ESC` 释放）。

### REQ-05.2 五套内置玩家与相机控制器
1. **第一人称控制器（`FPSPlayerController`）**：
   - `WASD` 平面移动 + `Shift` 冲刺 + `Space` 跳跃（带贴地射线检测与土狼时间 `coyote_time=0.12s`）+ 鼠标 Pitch/Yaw 视角（Pitch 限制 `[-85°, +85°]`）+ `E` 准星射线交互。
2. **第三人称角色控制器（`TPSPlayerController`）**：
   - 挂载 `CapsuleCollider` + 弹簧臂防穿墙追踪相机（`SpringArmCamera`，遇到墙体自动拉近镜头）+ 角色朝向平滑插值（`slerp`）+ 鼠标右键/移动环绕视角 + 滚轮缩放臂长。
3. **俯视角策略 / 兵棋控制器（`RTSWargameController`）**：
   - 无缝兼容 3D 沙盘与 2D `wargame_map`：`WASD`/鼠标中键拖拽平移、滚轮向光标中心缩放、`Q/E` 旋转视角、左键点击/框选单位、右键下达移动/进攻指令（生成脉冲路径指示）。
4. **2D 平台 / 俯视角 2D 控制器（`Player2DController`）**：
   - 支持两种预设：`PLATFORMER`（重力、跳跃缓冲 `jump_buffer=0.1s`、可变跳高、墙面/地面碰撞）与 `TOPDOWN_8DIR`（8 方向丝滑移动 + 碰撞滑动）。
5. **导演自由飞控相机（`DirectorFreeCamController`）**：
   - 专为 Vibe 视频模式与关卡调试设计：自由 6DoF 飞行、`Shift` 加速、`K` 键记录当前相机关键帧至 `timeline.json`、`F5` 一键在“玩家控制”与“时间轴自动运镜”间无缝切换。

## 3. 行为场景（Scenarios）

### Scenario: FPS 探索圣火神殿并按 E 交互
- **GIVEN** 玩家在 3D 体素神殿场景启用 `FPSPlayerController`
- **WHEN** 玩家移动至火坛 3 米内，准星对准火坛并按下 `E` 键
- **THEN** 控制器发射准星射线命中火坛实体，触发 `EventBus.emit("player_interact", target=altar_id)`，点燃圣火并播放音效。

### Scenario: 打开暂停菜单拦截游戏输入
- **GIVEN** 玩家正在 `FPSPlayerController` 模式下移动
- **WHEN** 玩家按下 `ESC` 打开暂停菜单
- **THEN** 光标切换为 `CURSOR_NORMAL`，`WASD` 与鼠标移动不再旋转 3D 相机，菜单按钮正常响应悬停与点击。

## 4. 验收标准
- 提供 `demos/demo_02_player_controllers.py`，支持按 `F1/F2/F3/F4` 实时切换 FPS / TPS / RTS 兵棋 / FreeCam 四种控制器，所有输入动作与碰撞阻挡均通过自动化测试。
