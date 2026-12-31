# 在你的 Agent 里使用Skill RSI

[中文首页](../README.md) · [English](#english) · [下载 v1.7.0](https://github.com/mengmian404/skill-rsi/releases/tag/v1.7.0) · [实测范围](compatibility.md)

## 先选一种方式

- **两个独立入口**　新装时[下载指令包](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/Skill-RSI-1.7.0-Commands.zip)。把解压出的 `rsi-new/`、`rsi-upgrade/` 直接放入下表对应的技能目录。每份都有自己的 `SKILL.md`、`references/` 和 `scripts/`。可只安装需要的那个。已有旧版时用下方安装器迁移。
- **一个通用包**　在项目里运行 `npx skills add mengmian404/skill-rsi --skill skill-rsi`，或[下载通用包](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/skill-rsi-1.7.0.zip)，把整个 `skill-rsi/` 放入技能目录。用 [skills CLI](https://github.com/vercel-labs/skills) 管理的安装建议继续用它更新。
- **无需安装**　能读文件的 Agent 可以直接读取仓库里的 `skills/skill-rsi/SKILL.md` 及其相对路径引用。只有聊天框时用[粘贴版](portable.md)。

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

安装后重新加载技能或新开对话，按技能列表选择指令。独立入口可以写 `/rsi-new 科研绘图` 或 `$rsi-upgrade ./chart`，通用包可以写 `用 skill-rsi new 科研绘图` 或 `用 skill-rsi upgrade ./chart`。前缀取决于客户端。[更多例子](commands.md)

## 离线安装、升级和备份

从 Skill Fusion 迁移时，`sf-new` 改为 `rsi-new`，`sf-upgrade` 改为 `rsi-upgrade`。通用包由 `skill-fusion` 改为 `skill-rsi`。新项目保存在 `outputs/Skill-RSI/runs/`。续做时仍会查找 `outputs/Skill-Fusion/runs/` 下的旧项目，不需要移动它们。

用旧版安装器装的用户请使用下方安装器。若原来用 `npx` 管理，先确认安装来源是 `mengmian404/skill-fusion`，备份本地修改，在原范围移除旧条目，再用新仓库名安装。已有同名 `skill-rsi` 时请先核实来源，避免覆盖其他项目。

解压[完整安装包](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/Skill-RSI-1.7.0-Installer.zip)。Windows 双击 `Install-Windows.cmd`，默认安装两个独立入口。也可以在解压目录运行下面两行，第一行预览位置和冲突，第二行安装。需要 Python 3.10+，安装期间不联网。

~~~sh
python -I -B -S install.py --shortcuts --check
python -I -B -S install.py --shortcuts
~~~

默认在 `~/.agents/skills/` 和 `~/.codex/skills/` 中找已有安装。设置了 `CODEX_HOME` 时，用该目录下的 `skills/` 替代后者并优先使用。全新安装时省略 `--shortcuts` 可只装通用包。重复运行会识别已安装的两个入口，不会额外装第三个。

已有 v1.0.0、v1.1.0、v1.2.0、v1.3.0、v1.3.1、v1.4.0、v1.5.0 或 v1.6.0 原版时，安装器先比对文件，再将原版和识别出的旧快捷入口移至技能目录上一级的 `skill-rsi-backup-版本号-随机串/`。在输出的 `Backup` 行可以找到备份。遇到改过的同名目标会停止，其他自行修改过的旧入口会留在原处并提示检查。需要恢复时，先把新安装的文件夹移出技能目录，再把备份里的文件夹放回原目录。不要直接覆盖个人改动。

**指定位置**时，只检查指定目录。下面三行任选一行。

~~~sh
python -I -B -S install.py --shortcuts --agent claude-code
python -I -B -S install.py --shortcuts --agent shared
python -I -B -S install.py --shortcuts --skills-dir "/absolute/path/to/skills"
~~~

也可选 `cursor`、`gemini-cli`、`github-copilot`、`openclaw`、`opencode`。`--agent codex` 沿用自动模式。请避免在同一客户端能发现的多个位置重复安装。

从 v1.5.0 或 v1.6.0 更新时，两条指令的名称不变。安装器先核对每份技能的所有文件。若出现冲突，请保留自己的改动，另选目录查看新版本，再决定如何合并。

Windows 可以用下面的命令对照[校验文件](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/Skill-RSI-1.7.0-Installer.zip.sha256)。

~~~powershell
Get-FileHash .\Skill-RSI-1.7.0-Installer.zip -Algorithm SHA256
~~~

默认直接用当前 Agent。希望不同模型分别判分时，另看[多模型配置](iterations.md#配置模型)。模型文件、程序和服务配置均由用户保管，安装或迁移技能时不改动它们。

## English

Skill Fusion is now Skill RSI. The two commands changed from `sf-new` and `sf-upgrade` to `rsi-new` and `rsi-upgrade`. The portable skill is now `skill-rsi`. Old workspaces under `outputs/Skill-Fusion/runs/` remain discoverable. New projects use `outputs/Skill-RSI/runs/`. If you installed with `npx`, back up any edits, check the owner and remove the old entry at the original scope before adding the renamed one. Check for an unrelated skill of the same name first.

For a fresh install, copy `rsi-new/` and `rsi-upgrade/` from the [commands ZIP](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/Skill-RSI-1.7.0-Commands.zip) to a skills directory in the table. Both folders are self-contained. Reload the client. For the single [portable package](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/skill-rsi-1.7.0.zip), use `skill-rsi new` or `skill-rsi upgrade`.

To migrate, extract the [full installer](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/Skill-RSI-1.7.0-Installer.zip) and run `python -I -B -S install.py --shortcuts --check`, then remove `--check` to apply. On Windows, `Install-Windows.cmd` installs both entries by default. Auto mode checks the shared and desktop locations. A specific `--skills-dir` checks only that directory. The installer backs up stock copies and known legacy shortcuts outside skill discovery, preserves local edits and stops on a destination conflict. Keep the printed backup path. [Usage examples](commands.md#english)

The default loop uses your agent. [Optional model review](iterations.md#english) uses a separate local configuration that the installer leaves alone.
