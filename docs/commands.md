# 用一句指令调用 Skill Fusion

[中文首页](../README.md) · [English](#english) · [客户端目录](agents.md) · [实测范围](compatibility.md)

装好主技能后，就能在 **Agent 对话框** 里使用 [八个指令](../README.md#指令速查)。保留原先的自然语言用法。下面的对话示例每次选一行，路径换成自己的。只有安装命令需要在终端运行。

## 先试已有技能

~~~text
用 skill-fusion 测试 skill-fusion
~~~

最后一个 `skill-fusion` 是被检查的技能名。使用本地脚本时，会在当前目录、工作区的 `.agents/skills/` 和主技能旁边查找。多份同名技能会列出位置，这时用 `./skill-fusion` 指当前目录下的那一份。也可以直接给包含 `SKILL.md` 的具体文件夹。融合时同一份原件不能算两个来源。

## 从调研到升级

~~~text
用 skill-fusion 调研 写更新说明时，怎样识别发布前已撤回的功能？
用 skill-fusion 新建 根据 Git 记录写更新说明，排除已撤回的功能
用 skill-fusion 测试 ./release-notes，试试先撤回又重新上线的情况
用 skill-fusion 升级 ./release-notes，补上重新上线的情况
~~~

`调研` 只给证据和建议。`测试` 可单独检查已有技能，静态检查通过和答对新题会分开报告。`升级` 保留原版并另存候选，安装或替换需要另说。

已经有两份技能时，可以直接融合，提供文件夹、可访问的链接或附上原文。

~~~text
用 skill-fusion 融合 ./commit-review 和 ./release-notes，先核对变更，再写给用户看
~~~

知道项目目录时，直接给路径。只看进度就用 `status`，继续执行才用 `resume`。没有本地项目时可以提供上次的记录。

~~~text
用 skill-fusion status outputs/Skill-Fusion/runs/release-notes
用 skill-fusion resume outputs/Skill-Fusion/runs/release-notes
用 skill-fusion help merge
~~~

如果只完成了第一题，`进度` 会列出还没做完的题号。`继续` 沿用原轮次的记录。多个版本都叫 `release-notes` 时，写 `release-notes-r2` 或给完整项目路径。已封存的结果保留不动。[看一次从第 2 题继续的实测](command-checks.md)。

## 六个短指令

如果经常只用其中一两个功能，可以让安装器一并创建六个独立入口。安装一次以后，选客户端支持的写法。

| 功能 | 通用写法 | [Claude Code](https://code.claude.com/docs/en/skills) | [Codex](https://learn.chatgpt.com/docs/build-skills) |
| --- | --- | --- | --- |
| 新建 | `用 sf-new 简报核稿` | `/sf-new 简报核稿` | `$sf-new 简报核稿` |
| 调研 | `用 sf-research 论文配图` | `/sf-research 论文配图` | `$sf-research 论文配图` |
| 融合 | `用 sf-merge ./a 和 ./b` | `/sf-merge ./a 和 ./b` | `$sf-merge ./a 和 ./b` |
| 升级 | `用 sf-upgrade ./chart` | `/sf-upgrade ./chart` | `$sf-upgrade ./chart` |
| 测试 | `用 sf-test ./chart` | `/sf-test ./chart` | `$sf-test ./chart` |
| 继续 | `用 sf-resume chart` | `/sf-resume chart` | `$sf-resume chart` |

帮助和进度从主入口调用，例如 `/skill-fusion help` 或 `$skill-fusion status chart`。斜杠、美元符号和菜单由各客户端提供。只装了主技能时，写 `/skill-fusion merge ./a 和 ./b` 或 `$skill-fusion merge ./a 和 ./b` 也能表达同一个请求。

### 安装短指令

[下载完整安装包](https://github.com/mengmian404/skill-fusion/releases/download/v1.3.1/Skill-Fusion-1.3.1-Installer.zip)，解压后进入包含 `install.py` 的目录。Windows 可运行 `Install-Windows.cmd --shortcuts`。使用 Python 3.10+ 时，下面第一行只检查，第二行才安装。

~~~sh
python -I -B -S install.py --shortcuts --check
python -I -B -S install.py --shortcuts
~~~

选择特定客户端时，两行都追加相同的参数，如 `--agent claude-code`。更多目录见[安装说明](agents.md)。安装完成后重新加载技能或新开会话。

- 六个 `sf-*` 文件夹和 `skill-fusion` 必须放在同一层。短入口读取旁边的主技能，共用它的脚本和规则。不能读取相邻文件夹时，请直接用主入口。
- 纯技能 ZIP、常规安装和 `npx skills add` 仅提供主技能。已用其他工具管理技能、使用符号链接或有自定义文件时，建议沿用主入口。安装器遇到同名改动会停止。
- 想收起短入口时，把上表六个对应的 `sf-*` 文件夹移到技能搜索目录之外，保留 `skill-fusion`。其他技能不用动。
- 不想记格式时，打开解压目录的 `Start.html`，选功能、填入任务、复制。普通聊天选“直接粘贴”。没有项目访问权限时，需提供原件或上次的记录。

## English

Type the [eight built-in commands](../README.en.md#commands) in your agent's chat. Try `/skill-fusion research error bars` in Claude Code, `$skill-fusion test ./chart` in Codex, or `Use skill-fusion merge ./a and ./b for chart review` in plain language. The exact invocation syntax depends on the client. `help merge` explains a single command. `status` reads a saved project. `resume` continues it.

A local skill name works when it resolves to a single copy. Use a path to distinguish multiple copies. A repeated freeze reuses a matching trial. For a deliberate new test of identical inputs the local helper accepts `freeze --project PATH --retest`. [See the test run](command-checks.md#english).

For optional shortcuts, extract the [full installer](https://github.com/mengmian404/skill-fusion/releases/download/v1.3.1/Skill-Fusion-1.3.1-Installer.zip). In a terminal in that folder, run `python -I -B -S install.py --shortcuts --check` and then remove `--check` to install. Add the same [target option](agents.md#english) to both commands if needed. Windows also supports `Install-Windows.cmd --shortcuts`. Reload your agent's skills. Try `/sf-test ./chart` or `$sf-upgrade ./chart`.

The six optional folders are `sf-new`, `sf-research`, `sf-merge`, `sf-upgrade`, `sf-test` and `sf-resume`. They need access to the adjacent `skill-fusion/` folder. The skill-only ZIP and the skills CLI install just the main skill. Keep using the main commands if your client isolates each skill or your package manager uses symlinks. To disable the shortcuts, move just those six folders out of the search path. Natural-language requests still work.
