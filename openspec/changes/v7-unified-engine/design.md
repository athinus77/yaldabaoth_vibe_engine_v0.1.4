# Architecture Design: Vibe Engine v7.0 双模核心设计

## 1. 系统总架构图（Mermaid）

```mermaid
flowchart TB
    subgraph Entry["统一入口 engine/cli.py"]
        M1["REALTIME_GAME (GLFW Window 60fps+)"]
        M2["OFFLINE_VIDEO (Headless FBO 24/60fps)"]
    end

    subgraph Core["核心底座 engine/core/"]
        Clock["FixedTimestep Clock + BeatClock"]
        World["ECS World + Transform3D/2D Scene Graph"]
        Bus["EventBus + Behavior Scripting + FSM"]
        Compat["v6.3 Adapter (85 Elements + timeline.json + Style SDK)"]
    end

    subgraph Subsystems["核心子系统"]
        Input["InputManager + 5 Player Controllers (FPS/TPS/RTS/2D/FreeCam)"]
        Phys["Physics3D/2D (PyBullet / LiteBackend + VoxelChunkCollider + Raycast)"]
        Audio["3D Spatial Audio + BGM/SFX Mixer"]
        UI["Retained UI Tree (Button/Menu/Dialog) + Dual-Mode HUD"]
    end

    subgraph Render["双后端统一渲染管线 engine/render/ (IRenderBackend: ModernGL GPU / PyCairo CPU Fallback)"]
        R3D["3D Pass: Skybox + Instanced HD Voxel + PBR Mesh + PointCloud + Particles"]
        Light["Lighting & Shadows: Dir/Point/Spot/Hemi + 2048 ShadowMap + SSAO"]
        Post["PostFX Stack: HDR Bloom + Volumetric Sunbeams + ACES + Style SDK FX"]
        R2D["2D Pass: Sprites/Tilemap + Vector MG + Interactive Wargame Map"]
    end

    Entry --> Clock --> World
    Compat --> World
    Input --> World
    World <--> Phys
    World --> Audio
    World --> Bus --> UI
    World --> R3D --> Light --> Post --> R2D --> UI
    UI -->|REALTIME_GAME| Screen["GLFW SwapChain"]
    UI -->|OFFLINE_VIDEO| FFmpeg["GPU/CPU FBO -> FFmpeg MP4"]
    World -->|EXPORTER| WebHTML["Single-File 3D HTML5 Game (.html, Gemini Canvas Ready)"]
    WebHTML -->|Native Shell / CI| WinLinux["Windows .exe & Linux ELF/AppImage"]
```

## 2. 关键技术决策（ADRs）

### ADR-01: 选用 `ModernGL + GLFW` 而非纯 Pygame 或直接重写 C++
- **理由**：Python + ModernGL 直接调用 OpenGL 3.3+ GPU 管线，单次 Instanced DrawCall 即可 60+ FPS 渲染 100,000+ 高清体素，同时 100% 复用现有 NumPy / `HDVoxelGrid` / `scripts/wargame/` / `scripts/styles/` 代码，零迁移成本，且极其适合 Antigravity 本地快速迭代。

### ADR-02: 双物理后端策略（`PyBulletBackend` + `LitePhysicsBackend`）
- **理由**：Windows 环境下部分用户安装 `pybullet` 可能缺少 MSVC 构建工具。因此物理接口必须抽象为 `IPhysicsBackend`，优先自动检测 `pybullet`，若未安装则无缝降级为纯 NumPy 实现的 `LitePhysicsBackend`（完整支持 AABB/Sphere/Capsule/VoxelGrid 碰撞与 Raycast），确保“零编译报错、开箱即跑”。

### ADR-03: 中文高清 UI 渲染策略（PyCairo Glyph/Widget Cache → GPU Texture）
- **理由**：OpenGL 原生渲染复杂中文字体（宋体/黑体 + 描边 + 发光）极其繁琐；而引擎已内置完美的 `PyCairo` 排版能力。将 `Label` 与 `wargame_map` 按脏标记离屏绘制到内存 RGBA 缓冲区并缓存为 ModernGL 纹理，既保证了 100% 电影级中文排版美观度，又避免每帧重绘的 CPU 开销。

### ADR-04: 性能预算目标（`1280×720` 中端独显/核显）
- 50,000 表面体素 + 20,000 发光点云 + 4 盏动态光源 + 阴影 + Bloom：`>= 60 FPS`（帧耗时 `< 16.6ms`）。
- 离线视频录制模式（`24fps`）：10 分钟（14,400 帧）渲染目标 `< 120 秒`（较 v6.3 CPU 渲染大幅提速）。
### ADR-05: 两栖双渲染后端（本地 GPU 与 Gemini 网页版云端沙盒无缝互通）
- **背景**：云端 AI 沙盒（如 Gemini 网页版）无硬件 GPU 且未预装 `moderngl`/`glfw`/`pybullet`，但原生预装 `numpy`/`scipy`/`pycairo`/`Pillow`/`ffmpeg`。
- **决策**：将 `engine/render/` 抽象为 `IRenderBackend`，所有 GPU/窗口/音频第三方库采用延迟导入（Lazy Import）；云端离线出片自动回退至 `PyCairoSoftwareBackend` + `LitePhysicsBackend`，从而实现“**本地 Antigravity 玩游戏/高速 GPU 渲染，打包上传至 Gemini 网页版同样能直接跑剧本与物理并生成视频**”。
### ADR-06: Gemini 网页端制游与 Windows/Linux 跨平台打包策略
- **问题**：用户希望在 Gemini 网页端（无 GPU Linux 容器）也能直接制作 3D 游戏并发布到 Web、Windows 和 Linux。
- **决策**：
  1. **Web 端（网页端 100% 直出）**：`WebHTML5Exporter` 将体素/点云/光照/物理/5 套控制器/UI 打包为**零外网依赖的单文件 WebGL2 `.html`**，可在 Gemini Canvas 中边改边玩。
  2. **Windows & Linux 可执行程序**：支持双轨打包——轻量轨道采用 WebView2/WebKitGTK 原生壳包裹 3D HTML5 内核（体积极小仅 10~25 MB）；原生轨道采用 PyInstaller 打包 ModernGL 桌面引擎；在 Gemini 网页端生成开箱即用的本地构建脚本（`build_windows.ps1` / `build_linux.sh`）＋ **GitHub Actions 双平台自动云编译工作流**，彻底解决 Linux 容器无法直接交叉编译 Windows `.exe` 的物理限制。
