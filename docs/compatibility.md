# v1.3.1 跨客户端验证记录

[中文首页](../README.md) · [指令用法](commands.md) · [按客户端安装](agents.md) · [v1.3.0 记录](https://github.com/mengmian404/skill-fusion/blob/v1.3.0/docs/compatibility.md) · [English](#english) · [v1.1.0 原始案例](validation.md)

2026 年 12 月 30 日，Windows x64，本地时间。另见[八条指令与断点恢复实测](command-checks.md)。

## 实际客户端

用 Codex CLI 0.180.0-alpha.5.1 在隔离目录里重新加载安装好的七个入口。`skills/list` 列出了主技能和六个短入口，全部为 `enabled`。逐一发出八个点名请求，本机测试端点只核对本次公开的技能正文和输入，随后停止。八次都加载了目标入口。实际任务由当前会话另行执行，见[指令实测](command-checks.md)。

Gemini CLI 和 OpenCode 的发现检查见 [v1.3.0 记录](https://github.com/mengmian404/skill-fusion/blob/v1.3.0/docs/compatibility.md)。本次没有重测它们的模型行为或交互菜单。

## 安装工具

用 [skills CLI 1.13.1](https://github.com/vercel-labs/skills) 在隔离的临时工作区安装。关闭匿名上报，使用复制模式，不写入真实的用户技能目录。

- 选择 Claude Code、Codex、GitHub Copilot、Cursor、OpenCode、Gemini CLI、OpenClaw、Windsurf、Cline 和 Antigravity 十个目标，得到 `.claude/skills/` 与 `.agents/skills/` 两个项目目录。多个客户端会共用一个目录。
- 按该版本 CLI 的配置建立模拟项目布局，包括 AstrBot 的插件目录和 Eve 的项目声明，再执行 `-a '*' --copy -y`。CLI 的 **78 个目标对应 21 个不同目录**。空项目可能会跳过找不到对应项目特征的目标，不建议日常安装时全选。
- 在每个目录核对技能入口、引用资料和脚本。Eve 的安装过程会重新排版 YAML，核对了解析后的字段和正文。所有 21 个目录里的 `fusion.py` 均能显示版本、用 `check` 检查自身文件、用 `start` 建项，再用 `projects` 查项目并用 `status` 读回同一份进度。

这些是安装工具的目标和路径检查。没有逐一启动 78 个客户端，也没有对各模型的输出质量做排名。

## 本地工作流

- Python 3.12 下通过 99 项工作流测试和 40 项安装测试。其中包括只读检查、损坏记录、多轮项目、重复安装、短入口重名和安装失败回滚。
- 用实际 ZIP 在临时用户目录验证 Windows 启动脚本、首次安装、重复安装、六个可选短入口，以及从 v1.0.0、v1.1.0、v1.2.0、v1.3.0 原地升级。逐份比对旧备份和新版 7 个技能文件。
- 离线指令页在 Edge 下测试了 1320、790、375 和 320 像素四种宽度。每种宽度核对八个主指令的五种调用方式和六个短入口的三种调用方式，共 58 种组合。另查复制失败时的选中回退、切换指令保留输入、预览文本和无网络请求。

[文件校验与测试范围](https://github.com/mengmian404/skill-fusion/releases/download/v1.3.1/installation-checks.json) · [技能源码](../skills/skill-fusion/SKILL.md)

## English

On Windows x64, Codex CLI 0.180.0-alpha.5.1 listed the seven entries. Eight explicit invocations loaded the expected instructions in a local request capture test. The endpoint stopped before inference. The [separate workflow exercise](command-checks.md#english) used one session and local scripts. The skills CLI 1.13.1 installation check covered 78 targets sharing 21 paths in a synthetic project. Earlier Gemini CLI and OpenCode discovery results belong to v1.3.0.

The local suites passed 99 workflow and 40 installer tests. Archive checks included upgrades from v1.0.0, v1.1.0, v1.2.0 and v1.3.0. We verified 58 prompt combinations at each of four viewport widths. We have no cross-model quality or automatic routing results.
