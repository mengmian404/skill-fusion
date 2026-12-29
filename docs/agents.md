# 在你的 Agent 里使用万技归一

[中文首页](../README.md) · [English](#english) · [下载 v1.3.1](https://github.com/mengmian404/skill-fusion/releases/tag/v1.3.1) · [实测范围](compatibility.md)

## 先选一种方式

1. **支持技能安装。** 在项目目录运行 `npx skills add mengmian404/skill-fusion --skill skill-fusion`，按提示选择目标。也可以按下表加 `-a` 指定客户端。用 [skills CLI](https://github.com/vercel-labs/skills) 管理的安装，后续也建议用同一工具更新。
2. **接受 ZIP 或技能文件夹。** [下载纯技能包](https://github.com/mengmian404/skill-fusion/releases/download/v1.3.1/skill-fusion-1.3.1.zip)。若客户端要求目录，请解压并保留整个 `skill-fusion/`。目标目录结构是 `<客户端技能目录>/skill-fusion/SKILL.md`，旁边还应有 `references/` 和 `scripts/`。`agents/openai.yaml` 仅供识别该文件的客户端展示信息。
3. **能读项目，不能安装。** 在本仓库开新会话，发送“请读取 skills/skill-fusion/SKILL.md，按需要读取相对路径的资料，帮我做一个简报核稿技能。” 这属于手动调用。
4. **只有对话框。** 使用[完整粘贴版](portable.md)。它可以给出独立技能正文、试题和检查思路，实际运行取决于当前工具。不要把令牌、内部原文或客户数据放入公开检索词。

## 常用目录和调用方法

下表里的路径是手动安装时可选的用户级目录。CLI 的项目级安装可使用共享目录，实际路径以安装输出为准。每个客户端选一个能识别的位置即可。工作区信任、客户端版本、组织设置和工具授权都会影响发现与执行。

| 客户端 / Client | skills CLI | 用户级目录 / User directory |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `-a claude-code` | `~/.claude/skills/` |
| [Cursor](https://cursor.com/docs/context/skills) | `-a cursor` | `~/.cursor/skills/` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `-a gemini-cli` | `~/.gemini/skills/` 或 `~/.agents/skills/` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) | `-a github-copilot` | `~/.copilot/skills/` 或 `~/.agents/skills/` |
| [OpenCode](https://opencode.ai/docs/skills/) | `-a opencode` | `~/.config/opencode/skills/` 或 `~/.agents/skills/` |
| [OpenClaw](https://docs.openclaw.ai/tools/skills) | `-a openclaw` | `~/.openclaw/skills/` |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `-a codex` | `~/.agents/skills/` |

安装后重新加载技能或新开会话。先发 `用 skill-fusion help` 看菜单。Claude Code 可以写 `/skill-fusion new 科研绘图`，Codex 可以写 `$skill-fusion new 科研绘图`。也可以直接用自然语言。客户端未发现它时，先检查目录和同名副本，再尝试显式读取文件。

主技能包含八个[指令](../README.md#指令速查)。需要独立的 `sf-new`、`sf-merge` 等入口时，见[短指令安装与用法](commands.md)。

## 离线安装、升级和备份

[完整安装包](https://github.com/mengmian404/skill-fusion/releases/download/v1.3.1/Skill-Fusion-1.3.1-Installer.zip) 包含 Python 安装器、Windows 启动脚本和离线指令页。解压后在包目录运行。Windows 可双击 `Install-Windows.cmd`，或用能执行 Python 3.10+ 的解释器运行下面的命令。macOS / Linux 可将 `python` 换成 `python3`。

~~~sh
python -I -B -S install.py --check
python -I -B -S install.py
~~~

默认新装到 `~/.agents/skills/`。若设置了绝对路径 `CODEX_HOME`，默认模式优先使用该目录下的 `skills/`。自动模式会检查共享目录和旧客户端目录，发现一份原版就原地升级，同时发现两份则停下。没有配置自定义目录时，旧目录为 `~/.codex/skills/`。

**只装到指定位置**时，以下命令任选一条。显式指定 `--agent shared` 会直接选择共享目录。`--skills-dir` 接受绝对路径，安装器会在该路径下创建 `skill-fusion`。指定位置时只检查目标目录，请避免在同一个客户端能读取的位置重复安装。

~~~sh
python -I -B -S install.py --agent claude-code
python -I -B -S install.py --agent shared
python -I -B -S install.py --skills-dir "/absolute/path/to/skills"
~~~

还可用 `--agent cursor`、`gemini-cli`、`github-copilot`、`openclaw`、`opencode` 和 `codex`。用 `--check` 先看目标且不写文件。`--agent codex` 保留自动模式的旧安装识别。

安装器逐文件检查 v1.0.0、v1.1.0、v1.2.0、v1.3.0 和当前版。升级原版前会在技能目录的上一级保留 `skill-fusion-backup-版本号-随机串/skill-fusion`，具体位置见 `Backup`。自定义、损坏或不完整的副本会保留原状。请不要直接覆盖自己的改动。Windows 可以用下面的命令对照[校验文件](https://github.com/mengmian404/skill-fusion/releases/download/v1.3.1/Skill-Fusion-1.3.1-Installer.zip.sha256)。

~~~powershell
Get-FileHash .\Skill-Fusion-1.3.1-Installer.zip -Algorithm SHA256
~~~

## English

Use the client table above for the CLI identifier and the native user directory. Add `-a claude-code`, for example, to select one client. The project installer may choose a shared directory. For a manual install, place the complete `skill-fusion/` folder under a skills directory your client reads. Reload skills before testing. Avoid duplicate copies in overlapping search paths.

In the extracted installer folder, run `python -I -B -S install.py --check` to preview the default location. Remove `--check` to install. New installs use `~/.agents/skills/` unless `CODEX_HOME` is set. Auto mode upgrades a single stock legacy installation in place and keeps a backup. To target one path, pass `--agent claude-code`, `--agent shared` or `--skills-dir "/absolute/path/to/skills"`. Explicit targets check that location only. Customized files are never replaced by the bundled installer.

Ask your agent to “Use skill-fusion help” for the menu. [Six optional shortcuts](commands.md#english) are available with the full installer. Claude Code also accepts `/skill-fusion` and Codex accepts `$skill-fusion`. Without native discovery, point the agent at the repository's `skills/skill-fusion/SKILL.md` and its relative references, or use the [chat-only prompt](portable.md#english). Only claim tools, sources and tests actually available in the session.
