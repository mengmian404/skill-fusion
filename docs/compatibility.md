# v1.2.0 跨客户端验证记录

[中文首页](../README.md) · [按客户端安装](agents.md) · [English](#english) · [v1.1.0 原始案例](validation.md)

2026 年 12 月 29 日，Windows x64。下面分别记录客户端发现、文件安装和脚本运行。

## 实际客户端

在临时用户目录放入完整的 `.agents/skills/skill-fusion/`，运行 **Gemini CLI 0.74.1** 的 `gemini skills list`。返回列表中有 `skill-fusion [Enabled]`，描述和安装位置正确。没有发送模型请求，也没有把发现技能计作自动选中或完成任务。

分别把同一份技能放在临时用户的 `~/.agents/skills/`、`~/.config/opencode/skills/` 和临时项目的 `.agents/skills/`，用 **OpenCode 2.7.0** 的本地服务查询 [`skill.list`](https://opencode.ai/docs/build/api)。三次冷启动的首次请求都返回空列表，在同一个服务进程里再次查询时，三次都列出了 `skill-fusion` 和正确的描述。若刚启动时列表为空，可等索引加载后再查一次。该检查没有运行模型。

## 安装工具

用 [skills CLI 1.13.1](https://github.com/vercel-labs/skills) 在隔离的临时工作区安装。关闭匿名上报，使用复制模式，不写入真实的用户技能目录。

- 选择 Claude Code、Codex、GitHub Copilot、Cursor、OpenCode、Gemini CLI、OpenClaw、Windsurf、Cline 和 Antigravity 十个目标，得到 `.claude/skills/` 与 `.agents/skills/` 两个项目目录。多个客户端会共用一个目录。
- 按该版本 CLI 的配置建立模拟项目布局，包括 AstrBot 的插件目录和 Eve 的项目声明，再执行 `-a '*' --copy -y`。CLI 的 **78 个目标对应 21 个不同目录**。空项目可能会跳过找不到对应项目特征的目标，不建议日常安装时全选。
- 在每个目录核对技能入口、引用资料和脚本。Eve 的安装过程会重新排版 YAML，核对了解析后的字段和正文。所有 21 个目录里的 `fusion.py` 均能显示版本、用 `start` 建项并用 `status` 读回同一份进度。

这些是安装工具的目标和路径检查。没有逐一启动 78 个客户端，也没有对各模型的输出质量做排名。

## 本地工作流

- Python 3.12 下通过 76 项工作流测试、30 项安装测试。覆盖自定义目录、显式客户端路径、重复安装、保护用户修改、备份和模拟激活失败后的恢复。
- 在临时用户目录解压安装包，验证 Windows 启动脚本、首次安装和重复安装。分别使用 v1.0.0、v1.1.0 的发布文件原地升级，逐份比对旧备份和新版的 7 个技能文件。
- 离线指令页用 Edge 在 1320、375 和 320 像素三种宽度测试。每种宽度核对 3 个任务模式 × 5 种调用方式、预览、复制失败回退和无网络请求。

[文件校验与测试范围](https://github.com/mengmian404/skill-fusion/releases/download/v1.2.0/installation-checks.json) · [技能源码](../skills/skill-fusion/SKILL.md)

## English

Gemini CLI 0.74.1 listed `skill-fusion` as enabled from an isolated home on Windows x64. OpenCode 2.7.0 listed the skill from both user paths and the shared project path on the second query to each local server. The initial cold-start queries returned empty lists. The skills CLI 1.13.1 installation test covered 78 configured targets sharing 21 paths in a synthetic project. We checked files and ran version, start and status commands from each path. The local suites covered 76 workflow and 30 installer tests. Upgrade checks used both previous releases. Native discovery, CLI file placement and workflow tests are separate checks. No claims are made about automatic selection, model performance or end-to-end execution across all clients. macOS and Linux were not tested on physical devices.
