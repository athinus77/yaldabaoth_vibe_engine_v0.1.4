# 亚达巴多-vibe引擎v0.1 全 AI / 全软件审计报告

## 1. 审计目标
验证引擎能否在**任意 AI 模型**（包括 DeepSeek、通义千问 Qwen、Kimi、智谱 GLM、豆包、MiniMax、Claude、GPT、Gemini、本地 Ollama）及**任意 AI 软件**（包括 **OpenCode** 等纯 API CLI/IDE 工具、**Antigravity**、Cursor、Windsurf、Cline/Roo Code、Claude Code、Goose）下，于 Windows / macOS / Linux 全平台稳定运行并严格遵守六阶段视频生产规范。

## 2. 审计发现的问题与已落实修复

| 审计维度 | 发现的隐患 | v0.1 修复方案 | 状态 |
| :--- | :--- | :--- | :--- |
| **AI 软件指令覆盖** | 仅有 `GEMINI.md` 与 `.goosehints`，OpenCode、Antigravity、Cursor、Cline、Claude Code 无法自动读取规则 | 建立开放标准 `AGENTS.md` 作为唯一真源，并新增 `opencode.json`、`.agent/rules/yaldabaoth.md`、`CLAUDE.md`、`.cursorrules`、`.windsurfrules`、`.clinerules`，同步更新 `GEMINI.md` 与 `.goosehints` | 已修复 |
| **纯文本/国产 API 能力适配** | 阶段 4 要求“绘制视频封面”，但 OpenCode + DeepSeek/Qwen/Kimi/GLM 等纯文本 API 通常无内置生图工具 | 新增零外部 API 本地 16:9 3D 点云封面生成器 `scripts/generate_cover.py`，纯文本模型直接调用命令即可出图；并清除工作流文档中绑定单一厂商的工具名 | 已修复 |
| **跨平台中文字体崩溃** | `scripts/mg_toolkit.py` 与 `render_character_sheets.py` 硬编码 Linux 路径 `/usr/share/fonts/opentype/noto/...`，在 Windows/macOS 下直接报 `OSError` | 新增统一跨平台字体模块 `engine/fonts.py`（自动探测 Windows 微软雅黑/黑体/宋体、macOS 苹方/黑体、Linux Noto/文泉驿，支持 `YALDABAOTH_FONT_PATH` 覆盖与安全回退），全库接入 | 已修复 |
| **硬编码沙盒容器路径** | `render_character_sheets.py`、`render_gnostic_sheets.py`、`demo_hd_sacred_fire.py` 及 5 个历史单项目脚本中残留 `<容器绝对路径>` 路径 | 通用脚本全部改为相对 `PROJ_ROOT / "out"` 与 CLI 参数；纯净版打包彻底剔除历史一次性项目脚本，零 `<容器绝对路径>` 残留 | 已修复 |
| **遗留 Remotion 构建脚本** | `build.ps1` 与 `build.sh` 仍调用已废弃的 `npx remotion render`，在无 Node.js 环境下必败 | 重写为纯 Python 渲染管线，自动注入 `PYTHONUTF8=1` 与前置 `scripts/doctor.py` 环境自检 | 已修复 |
| **Windows UTF-8 编码陷阱** | 部分脚本文本 `open()` 未指定 `encoding="utf-8"`，在中文 Windows (`cp936`) 下易触发乱码/异常；且 `render_character_sheets.py` 存在 1 处字符损坏 | 补齐 `encoding="utf-8"`、修复 `希伯来风格` 字符并在构建脚本强制 `PYTHONUTF8=1` | 已修复 |
| **AI 确定性环境探针** | 缺少统一的环境自检命令，不同模型需要多轮试错才能摸清依赖与资产状态 | 新增 `scripts/doctor.py`（支持 `--json`），1 条命令返回 Python/依赖/ffmpeg/字体/3D与2D资产数/规则文件完整状态 | 已修复 |
| **国内网络依赖安装** | `requirements.txt` 缺少国内镜像源说明与核心/可选分层 | 精简最小依赖并标注清华 PyPI 镜像加速命令，保留零依赖纯 NumPy+ffmpeg 节拍检测 | 已修复 |

## 3. 纯净版打包审计标准
- **禁止包含**：`out/`、`public/`、`__pycache__/`、`data/script.json`、`src/generated/timeline.json`、一次性历史项目脚本、任何 `.mp4/.mp3/.wav/.pyc` 文件。
- **体积基准**：约 **5.0 MB**，远低于所有主流网页 AI 上传限制与远端沙盒配额。

## 4. 隐私与密钥安全审计结果（355 个文本文件全量扫描）
- **API 密钥 / Token / 密码配置**：`0` 处（`opencode.json` 仅含 `$schema` 与 `instructions`，未内置任何 API Key、Base URL 或账号凭据）。
- **个人隐私（邮箱、手机号、真实姓名、局域网 IP）**：`0` 处。
- **本地用户目录与会话 ID 残留**（Windows/macOS/Linux 本地用户目录、会话 ID、`.env`）：`0` 处。
- **结论**：本纯净版压缩包不包含任何私人配置或隐私信息，可安全分发或开源。
