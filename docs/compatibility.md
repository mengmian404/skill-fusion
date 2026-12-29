# v1.3.0 跨客户端验证记录

[中文首页](../README.md) · [指令用法](commands.md) · [按客户端安装](agents.md) · [v1.2.0 记录](https://github.com/mengmian404/skill-fusion/blob/v1.2.0/docs/compatibility.md) · [English](#english) · [v1.1.0 原始案例](validation.md)

2026 年 12 月 29 日，Windows x64。下面分别记录客户端发现、文件安装和脚本运行。

## 实际客户端

在隔离目录运行 `install.py --shortcuts`，确认以下客户端能列出 `skill-fusion`、`sf-new`、`sf-research`、`sf-merge`、`sf-upgrade`、`sf-test` 和 `sf-resume`。主技能和六个短入口也通过了本地技能格式校验。

| 客户端 | 检查方式 | 结果 |
| --- | --- | --- |
| Gemini CLI 0.74.1 | 用户的 `.agents/skills/`，运行 `gemini skills list` | 七项都显示为 `Enabled` |
| OpenCode 2.7.0 | 分别查用户的 `.agents/skills/`、`.config/opencode/skills/` 和项目的 `.agents/skills/`，调用本地 [`skill.list`](https://opencode.ai/docs/build/api) | 三次冷启动的首次请求都返回空列表，在同一个服务进程里再次查询时均列出七项 |
| Codex CLI 0.180.0-alpha.5.1 | 临时用户技能目录，调用本地 `skills/list` 并要求重新加载 | 七项均为 `enabled`，没有加载错误 |

这里验证的是客户端发现。没有发送模型请求，没有评估自动选中、模型输出、按键菜单或所有客户端的执行效果。短入口还要求 Agent 能读取同级的主技能目录。

## 安装工具

用 [skills CLI 1.13.1](https://github.com/vercel-labs/skills) 在隔离的临时工作区安装。关闭匿名上报，使用复制模式，不写入真实的用户技能目录。

- 选择 Claude Code、Codex、GitHub Copilot、Cursor、OpenCode、Gemini CLI、OpenClaw、Windsurf、Cline 和 Antigravity 十个目标，得到 `.claude/skills/` 与 `.agents/skills/` 两个项目目录。多个客户端会共用一个目录。
- 按该版本 CLI 的配置建立模拟项目布局，包括 AstrBot 的插件目录和 Eve 的项目声明，再执行 `-a '*' --copy -y`。CLI 的 **78 个目标对应 21 个不同目录**。空项目可能会跳过找不到对应项目特征的目标，不建议日常安装时全选。
- 在每个目录核对技能入口、引用资料和脚本。Eve 的安装过程会重新排版 YAML，核对了解析后的字段和正文。所有 21 个目录里的 `fusion.py` 均能显示版本、用 `check` 检查自身文件、用 `start` 建项，再用 `projects` 查项目并用 `status` 读回同一份进度。

这些是安装工具的目标和路径检查。没有逐一启动 78 个客户端，也没有对各模型的输出质量做排名。

## 本地工作流

- Python 3.12 下通过 83 项工作流测试和 39 项安装测试。其中包括只读检查、损坏记录、多轮项目、重复安装、短入口重名和安装失败回滚。
- 用实际 ZIP 在临时用户目录验证 Windows 启动脚本、首次安装、重复安装、六个可选短入口，以及从 v1.0.0、v1.1.0、v1.2.0 原地升级。逐份比对旧备份和新版 7 个技能文件。
- 离线指令页在 Edge 下测试了 1320、790、375 和 320 像素四种宽度。每种宽度核对八个主指令的五种调用方式和六个短入口的三种调用方式，共 58 种组合。另查复制失败时的选中回退、切换指令保留输入、预览文本和无网络请求。

[文件校验与测试范围](https://github.com/mengmian404/skill-fusion/releases/download/v1.3.0/installation-checks.json) · [技能源码](../skills/skill-fusion/SKILL.md)

## English

Gemini CLI 0.74.1, OpenCode 2.7.0 and Codex CLI 0.180.0-alpha.5.1 listed the main skill and all six optional shortcuts. OpenCode returned an empty list on the first query, then listed the skills on the second request in each location. The skills CLI 1.13.1 installed the main skill across 78 configured targets sharing 21 paths in a synthetic project. We ran version, check, start, projects and status from each path.

The local suites passed 83 workflow and 39 installer tests. Windows archive checks included upgrades from v1.0.0, v1.1.0 and v1.2.0. We checked 58 prompt combinations at each of four viewport widths. These are discovery, file, workflow and interface checks. Model behavior, automatic invocation and client menus were not evaluated. All tests ran on Windows x64.
