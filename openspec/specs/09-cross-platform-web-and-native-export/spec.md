# Spec 09: 跨平台游戏导出与 Gemini 网页端制游闭环（HTML5 3D / Windows / Linux / Video）

## 1. 模块目标
让 **Vibe Engine v7.0** 成为真正意义上的“**一次设计，四端发布**”引擎——不仅能在本地 Windows/Linux 开发与游玩，更能**直接在 Gemini 网页端沙盒中完成 3D/2D 游戏设计、体素/关卡生成、物理通关验证，并直接导出可在浏览器/Canvas 实时试玩的 3D HTML5 游戏以及 Windows/Linux 跨平台发布包**。

## 2. 统一中间表示（Game IR: `.vscene.json` / `.vgame.json`）
- 所有游戏关卡、ECS 实体、85 个 3D 资产引用、光源、物理碰撞体、玩家控制器配置、UI 树（按钮/菜单/对话）、脚本状态机与节拍时间轴，必须序列化为平台无关的声明式 JSON（`.vgame.json`）。
- 同一份 `.vgame.json` 可被 4 种导出器消费，确保画面、物理与玩法逻辑跨端一致：
  1. `--target web` → 独立单文件 3D/2D HTML5 游戏（`.html`）
  2. `--target windows` → Windows 原生 `.exe`（或云端/本地一键构建包）
  3. `--target linux` → Linux `ELF x86_64` / `.AppImage` / 自启动包
  4. `--target video` → 确定性 MP4 节拍宣传片或长视频

## 3. 核心需求（Requirements）

### REQ-09.1 独立 3D/2D HTML5 单文件游戏导出器（`WebHTML5Exporter` · Gemini 网页端核心能力）
- **零服务器双击即玩**：将 `.vgame.json`、引用的 `.npz` 体素/点云数据（自动压缩为紧凑 Base64/Int16 网格缓冲，支持 Greedy Meshing 降面）、Style SDK 配色与 WebGL2 运行时打包为 **单个 `.html` 文件**。
- **双模式运行时（零外网兜底 + 高阶增强）**：
  - 默认采用**全内联零外网 WebGL2 运行时**（不依赖任何外部 CDN，确保在 Gemini Canvas、离线电脑、公司内网 100% 瞬间打开无白屏）；
  - 可选 `--web-runtime threejs` 模式（内联或引用精简版 Three.js 支持更复杂 PBR/glTF 扩展）。
- **Web 端完整能力对等**：
  - 3D 实例化高清无缝体素（三面受光 + 凹角 AO + 动态点光源/方向光 + 简易阴影/泛光）、羽化发光点云、2D 精灵与交互式 `wargame_map`；
  - 内置轻量化 JS 3D/2D 物理碰撞器（AABB/Sphere/Capsule + `VoxelChunkCollider` + Raycast 鼠标拾取）；
  - 完整 5 套玩家控制器（FPS PointerLock、TPS 弹簧臂、RTS 兵棋平移缩放、2D 平台、自由飞控 + 移动端虚拟摇杆自适应）；
  - 响应式 HTML/CSS 叠加 UI（按钮四态、悬停发光、滑动条、风格切换下拉框、剧情对话框、暂停菜单）与 Web Audio API 程序化音效/BGM；
  - 内置 `F12` 轻量调试面板与“截图/导出关卡 JSON”按钮。

### REQ-09.2 Windows 可执行程序导出器（`WindowsExporter`）
- **本地 Windows（Antigravity）直接编译双模式**：
  - **模式 A（推荐 · 轻量 WebView2 桌面壳，约 10 ~ 25 MB）**：使用 `pywebview` 或 Tauri 将 `WebHTML5Exporter` 生成的 3D HTML5 游戏封装为独立无边框 Windows `.exe`，调用系统内置 Edge WebView2 硬件加速 WebGL2，体积极小且无需捆绑重型科学计算库。
  - **模式 B（全原生 ModernGL 引擎，约 80 ~ 160 MB）**：调用 `PyInstaller` 打包 Python + ModernGL + GLFW + 选定资产为单文件/单目录 `.exe`。
- **Gemini 网页端（Linux 容器）透明跨平台方案**：
  - 由于 Linux 容器无法直接原生运行 Windows PyInstaller，网页端执行 `--target windows` 时必须自动产出**开箱即用的跨平台发布包（`.zip`）**，内含：
    1. 已编译好的完整 3D HTML5 游戏内核（用户下载后无需编译即可先双击 `.html` 试玩）；
    2. 一键本地构建脚本 `build_windows.ps1` + `game.spec`（Windows 上右键运行即可在 1~2 分钟内产出 `.exe`）；
    3. **GitHub Actions 自动云编译工作流 `.github/workflows/build_release.yml`**（配置 `windows-latest` 与 `ubuntu-latest` 双 Runner，推代码或点一下 Run Workflow 即可自动产出 Windows `.exe` 与 Linux 可执行程序 Release 压缩包！）。

### REQ-09.3 Linux 可执行程序导出器（`LinuxExporter`）
- **本地 Linux / WSL**：支持一键 `PyInstaller` 打包原生 `ELF x86_64` 可执行文件（ModernGL 或 WebKitGTK 轻量壳）以及 `.AppImage` 目录结构。
- **Gemini 网页端（Linux 容器）**：自动生成完整 Linux 发行包（`.tar.gz`，含 `run_linux.sh`、内置 WebView/浏览器启动器、`build_linux.sh` 与 GitHub Actions 配置）；若环境存在 `gcc`，支持生成轻量原生 Linux 启动二进制。

### REQ-09.4 Gemini 网页端“制游工作台”闭环约束
- 整个 `engine/exporter/` 模块必须**零 GPU 依赖、零 GLFW/ModernGL 顶层导入**，仅依赖 `numpy`、`Pillow`、`pycairo`、`json`、`zlib`、`base64`、`zipfile`。
- 在 Gemini 网页端中，AI 可以直接执行：
  1. 用 `HDVoxelGrid` 生成新游戏关卡/角色/道具；
  2. 用 `LitePhysicsBackend` 跑无头物理测试验证关卡无穿模、可通关；
  3. 用 `PyCairoSoftwareBackend` 渲染实机预览图与宣传片 MP4；
  4. 用 `WebHTML5Exporter` 直接导出单文件 `.html` 在 Canvas 中给用户**实时试玩与迭代**；
  5. 一键打包跨平台发布工程（含 Windows `.ps1` / Linux `.sh` / GitHub Actions 双端 `.exe`+`ELF` 构建脚本）。

## 4. 行为场景（Scenarios）

### Scenario: 在 Gemini 网页端一键导出可实时试玩的 3D HTML5 体素游戏
- **GIVEN** 运行在无 GPU、无 `moderngl` 的 Gemini 网页版 Linux 沙盒，存在 `demos/sacred_temple.vgame.json` 与 85 个体素资产
- **WHEN** 执行 `python3 -m engine.cli export --game demos/sacred_temple.vgame.json --target web --output out/sacred_temple_3d.html`
- **THEN** 3 秒内生成单个自包含 `.html` 文件（体积 `< 3 MB`），无任何外部 CDN 依赖；在 Gemini Canvas 或任意浏览器打开后，以 60 FPS 渲染 3D 高清体素神殿、圣火动态光照、FPS/TPS 玩家移动碰撞与可点击 UI 按钮。

### Scenario: 一键导出全平台发布包（Web + Windows + Linux）
- **GIVEN** 完成调优的 `.vgame.json` 游戏工程
- **WHEN** 执行 `python3 -m engine.cli export --game demos/sacred_temple.vgame.json --target all --output out/release_bundle/`
- **THEN** 输出目录同时包含：可直接试玩的 `sacred_temple_3d.html`、Windows 构建脚本 `build_windows.ps1`、Linux 启动与构建脚本 `build_linux.sh`、以及 `.github/workflows/build_release.yml`（本地 Windows/Linux 若检测到 `pyinstaller` 则直接产出原生二进制）。

## 5. 验收标准
- `pytest tests/test_exporter.py` 全部通过：校验导出的 `.html` 语法合法（可通过 `node --check` 校验内联 JS 无语法错误）、零外部 CDN 链接、完整包含体素数据与物理/UI 运行时；校验 `--target all` 生成的 `build_windows.ps1`、`build_linux.sh` 与 GitHub Actions YAML 结构合法。
