# v1.7.0 跨客户端验证记录

[中文首页](../README.md) · [指令用法](commands.md) · [按客户端安装](agents.md) · [English](#english)

2026 年 12 月 31 日，Windows x64，本地时间。另见[两条指令的实测记录](command-checks.md)。

## 实际客户端

在隔离目录里安装，再用本机安装的副本复查。Codex CLI 0.180.0-alpha.5.1 的 `skills/list` 每次只列出两个 Skill RSI 入口，`rsi-new` 和 `rsi-upgrade` 均为启用状态。六次点名请求各自只展开了正确的技能。测试端点在模型推理前停止。

Gemini CLI 和 OpenCode 的历史发现检查见 [v1.3.0 记录](https://github.com/mengmian404/skill-rsi/blob/v1.3.0/docs/compatibility.md)。本次没有重测它们的交互菜单或模型行为。

## 安装工具

用 [skills CLI 1.13.1](https://github.com/vercel-labs/skills) 在隔离的临时工作区安装。关闭匿名上报，使用复制模式，不写入真实的用户技能目录。

- 选择 Claude Code、Codex、GitHub Copilot、Cursor、OpenCode、Gemini CLI、OpenClaw、Windsurf、Cline 和 Antigravity 十个目标，得到 `.claude/skills/` 与 `.agents/skills/` 两个项目目录。多个客户端会共用一个目录。
- 按该版本 CLI 的配置建立模拟项目布局，包括 AstrBot 的插件目录和 Eve 的项目声明，再执行 `-a '*' --copy -y`。CLI 的 **78 个目标对应 21 个不同目录**。空项目可能会跳过找不到对应项目特征的目标，不建议日常安装时全选。
- 在每个目录核对技能入口、引用资料和脚本。Eve 的安装过程会重新排版 YAML，核对了解析后的字段和正文。所有 21 个目录里的 `fusion.py` 均能显示版本、用 `check` 检查自身文件、用 `start` 建项，再用 `projects` 查项目并用 `status` 读回同一份进度。

另将独立指令包装入相同的 21 个目录，逐一检查 42 份技能及脚本。这些是安装工具的目标和路径检查。没有逐一启动 78 个客户端，也没有对各模型的输出质量做排名。

## 本地工作流

- Python 3.12 下通过 132 项工作流测试、59 项迭代与评审测试和 61 项安装测试。覆盖两份技能分别独立运行、重复安装、旧入口迁移、同名冲突、保留用户改动和第二份安装失败时恢复旧版。
- 用实际 ZIP 在 Windows 上测试了两种安装方式。通用包和双指令包分别完成首次安装、重复安装和从 v1.0.0、v1.1.0、v1.2.0、v1.3.0、v1.3.1、v1.4.0、v1.5.0、v1.6.0 迁移。旧版双指令迁移覆盖 v1.3 系列的六个快捷入口以及 v1.4.0、v1.5.0、v1.6.0 的两个独立入口，逐文件核对备份和新版内容。
- 用 Edge 离线测试 `Start.html`。1320、790、375、320 像素四种宽度各核对 48 种组合，包括轮数与评审选项。两条指令分别覆盖独立包和通用包的三种写法、读取仓库、直接粘贴。还检查了复制、剪贴板不可用时选中文本、切换时保留各自输入、无横向溢出及无外部请求。

另用本机两个模型实测纯文本改稿、同题对照、只评产物和意见分歧。见[实测与限制](iterations.md#本地实测)。未实测远程收费模型。

[安装包摘要及验证范围](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/installation-checks.json) · [技能源码](../skills/skill-rsi/SKILL.md)

## English

On Windows x64, Codex CLI listed exactly two Skill RSI entries. Six explicit loading checks stopped before inference. The [workflow replay](command-checks.md#english) ran separately. The skills CLI 1.13.1 installation matrix covered 78 targets sharing 21 paths in a synthetic project. It measures installation paths and local scripts. Individual client behavior, automatic selection and model quality require separate tests.

The local suites passed 132 workflow, 59 iteration and 61 installer tests. Archive checks covered fresh installs, repeat installs and migration from eight releases through v1.6.0. The offline page passed 48 combinations at each of four widths.
