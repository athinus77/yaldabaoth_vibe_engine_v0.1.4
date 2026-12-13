# 亚达巴多-vibe引擎 (Yaldabaoth Vibe Engine) v0.1.4

<p>
  <img src="https://img.shields.io/badge/Code%20License-Apache--2.0-blue" alt="Code License" />
  <img src="https://img.shields.io/badge/Assets%20License-CC%20BY%204.0-orange" alt="Assets License" />
  <img src="https://img.shields.io/badge/Development-AI--Assisted-8A2BE2" alt="AI-Assisted" />
</p>

一款面向 **任意 AI 模型与编程软件**（OpenCode、Antigravity、Cursor、Claude Code、Gemini 等）的开源 **3D 点云 / 体素节拍同步视频生成引擎**。只需输入主题与背景音乐，即可按标准化工作流自动完成剧本编排、资产复用、节拍对齐与高清视频渲染。

目前主要是Vibe code视频。

当前版本专注于 **叙事类 / 科普类 / 神话与历史题材 3D 视觉视频制作**。
后继会逐渐完成游戏相关的引擎制作

## 核心特性
- **全 AI 与多客户端兼容**：内置 `AGENTS.md`、`opencode.json`、`.agent/rules/`、`CLAUDE.md`、`GEMINI.md`、`.cursorrules` 等规则文件，开箱即用，不绑定特定大模型或商业 API。
- **内置轻量资产库**：包含 **170 个 3D 模型**（高压缩点云/体素）与 **134 个 2D 像素精灵**，全部采用通用原型命名，便于跨题材复用与扩展；整包仅约 **5.24 MB**。
- **三层结构化场景建模**：剧本层自动拆解「场景对象 → 主体高亮（放大/提亮/光环） → 对象间 3D 交互（光柱、能量弧、涟漪等）」。
- **精准节奏与自动取景**：
  - 纯 NumPy / FFmpeg 本地节拍检测（无重型音频依赖）。
  - 支持 `buildSec` / `camEndSec` 按秒精确控制模型构建与运镜时长（如“6 秒构建运镜 + 2 秒静止停留”）。
  - 全局 3D 自动取景（`autoFrame`），防止大型模型越界裁切。
- **6 阶段视频制作 SOP**：覆盖选题资料收集、节奏确认、剧本撰写、封面生成、资产审校与成片渲染。

## 快速开始
1. 发给任意ai（网页版使用压缩包，opencode等本地工具需要解压）
2. 描述视频主题
3. 按照对话完成

## 开发方式声明 (AI-Assisted Development)

本项目采用 **AI 辅助开发（AI-Assisted / Vibe Coding）** 模式构建：

- **人类主导**：项目构想、核心架构方向、6 阶段视频制作规范、视觉节奏标准、功能验收与开源发布均由项目作者主导设计与把控。
- **AI 协作**：源码实现、点云/体素建模脚本、工具链封装与部分文档由大语言模型辅助生成与迭代，并经过实际视频渲染验证。
- **使用提示**：尽管已包含自动化自检脚本（`scripts/doctor.py`）并经过多轮实测，仍建议开发者在生产环境使用或二次开发前审阅相关代码。欢迎任何人类开发者或 AI Agent 提交 Issue 与 PR 共同完善。
