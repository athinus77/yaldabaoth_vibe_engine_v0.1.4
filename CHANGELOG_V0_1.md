# 亚达巴多-vibe引擎v0.1 修改记录

## 版本定位
- **正式命名**：亚达巴多-vibe引擎v0.1 Engine — **v0.1**
- **定位**：在 v7.4 基础上完成全 AI 模型（含中国产大模型 API）与全 Agent 软件（OpenCode、Antigravity、Cursor、Windsurf、Cline/Roo Code、Claude Code、Goose 等）兼容性审计与跨平台重构。

## 核心变更
1. **全 AI / 全软件自动发现指令体系**
   - 新增开放标准 `AGENTS.md`（OpenCode / Antigravity / Codex / Goose / Roo Code 通用真源）。
   - 新增 `opencode.json`、`.agent/rules/yaldabaoth.md`、`CLAUDE.md`、`.cursorrules`、`.windsurfrules`、`.clinerules`，同步更新 `GEMINI.md` 与 `.goosehints`。
   - 移除工作流中绑定单一厂商的工具名，改为“能力自适应 + 本地回退”机制。
2. **纯文本/国产大模型 API 零外部生图封面生成器**
   - 新增 `scripts/generate_cover.py`，支持 DeepSeek / Qwen / Kimi / GLM 等纯文本 API 在本地直接渲染 16:9 高清 3D 点云 + 中文字体视频封面（无需调用外部生图接口）。
3. **跨平台环境自检工具**
   - 新增 `scripts/doctor.py`（支持 `--json`），一键输出 OS、Python、核心依赖、ffmpeg、中文字体、3D/2D 资产数量与 AI 规则文件完整性。
4. **Windows / macOS / Linux 跨平台兼容性修复**
   - 新增统一中文字体解析模块 `engine/fonts.py`，修复 `scripts/mg_toolkit.py`、`render_character_sheets.py` 等在 Windows/macOS 下因硬编码 Linux 字体路径报错的问题。
   - 彻底清除 `render_character_sheets.py`、`render_gnostic_sheets.py`、`demo_hd_sacred_fire.py` 中的硬编码容器路径 `<容器绝对路径>`，纯净版打包剔除历史一次性项目脚本。
   - 重写 `build.ps1` 与 `build.sh` 为纯 Python 管线并强制 `PYTHONUTF8=1`，移除过时的 Remotion 依赖。
   - 补齐 `encoding="utf-8"` 文本读写，修复 `render_character_sheets.py` 中 1 处字符损坏。
   - 更新 `requirements.txt` 与 `README.md`，补充国内清华 PyPI 镜像安装指引。
5. **审计文档**
   - 新增 `AUDIT_REPORT_V0_1.md`，完整记录审计项与验证结论。
