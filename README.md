# 万技归一 · Skill Fusion

[English](README.en.md) · [指令速查](#指令速查) · [快速上手](#快速上手) · [免安装指令](docs/portable.md) · [下载 v1.3.1](https://github.com/mengmian404/skill-fusion/releases/tag/v1.3.1)

![说一件常做的事，做出一个新 Skill。比较同类技能、真实案例和失败教训，生成独立的 SKILL.md，再拿新题试一遍。](docs/fusion-cn.png)

**一个会造 Skill 的 Skill。** 告诉它你经常要做的事，它会调研已有技能和实际案例，解释哪些规则值得保留，再做成一份能单独使用的 `SKILL.md`，附上来源、测试题和试用记录。

支持 [Agent Skills](https://agentskills.io/specification) 格式的客户端可以直接加载。用 Claude Code、Cursor、Gemini CLI、GitHub Copilot、OpenCode、OpenClaw 或 Codex，可以按[客户端说明](docs/agents.md)选安装方式。**只有聊天框？** [复制这段指令](docs/portable.md)，换掉最后一行就能试。

## 指令速查

把示例发给装有主技能的 Agent 就能用。指令可以写中文，也可以用英文，比如 `用 skill-fusion research 科研绘图`。

| 指令 | 发给 Agent 的示例 | 结果 |
| --- | --- | --- |
| `new` 新建 | `用 skill-fusion 新建 论文配图` | 做出独立技能，拿新题试用 |
| `research` 调研 | `用 skill-fusion 调研 误差线怎么画` | 只列来源、分歧和建议 |
| `merge` 融合 | `用 skill-fusion 融合 ./chart 和 ./stats，做图表核稿` | 合成一个新技能，保留两份原件 |
| `upgrade` 升级 | `用 skill-fusion 升级 ./chart，补上误差线检查` | 另存新版，比较同题表现 |
| `test` 测试 | `用 skill-fusion 测试 ./chart` | 只查问题，保留原文件 |
| `resume` 继续 | `用 skill-fusion 继续 chart` | 接着完成上次的项目 |
| `status` 进度 | `用 skill-fusion 进度 chart` | 查看断点和下一步 |
| `help` 帮助 | `用 skill-fusion help` | 查看菜单和例子 |

测试、升级或融合时可以给具体路径，也可以给当前环境能唯一定位的技能名。`进度` 和 `继续` 接受项目名或项目路径。多个项目都符合时，Agent 会先列出来让你选。

[安装主技能](#快速上手) · [启用 `sf-merge` 等六个短指令](docs/commands.md) · [看八条指令的实测](docs/command-checks.md) · [试一道题](docs/try-it.md)

## 换个对话，生成的技能还会做吗？

在 v1.1.0 的一次试用里，万技归一做了个**简报核稿员**。它参考了两个数据分析技能，以及国家统计局和 Eurostat 的统计资料。核稿时要检查分母和时间范围，但编辑只需要一句能直接替换的文案，所以它去掉了每次都要画图的要求。

接着开一个新对话，只给生成的文件和一道模拟题。原稿写着「总体通过率下降了 2.5 个百分点」。

| 分组（不重叠） | 上季度通过人数 | 本季度通过人数 |
| --- | ---: | ---: |
| A 组 | 9 / 10 | 8 / 10 |
| B 组 | 20 / 100 | 25 / 100 |
| **合计** | **29 / 110** | **33 / 110** |

直接平均两组的通过率，确实会从 55% 降到 52.5%。但 B 组的人数是 A 组的 10 倍。核稿技能把人数加起来重算，给出了这句修改意见。

> 本季度总体通过率为 30%，较上季度的 26.36% **上升约 3.64 个百分点**。

[查看生成的 SKILL.md，自己试一次](docs/try-it.md) · [查阅完整实测](docs/validation.md)

这次明确指定了技能，没给评分表。它在新对话里答对了这道题。换成同一个模型直接答是否也能做对、客户端会不会自动选中技能，这次都没测。

## 快速上手

**按你的使用环境选一种。**

| 使用环境 | 从哪里开始 |
| --- | --- |
| 客户端支持 Agent Skills | 运行下方命令，按提示选客户端和安装范围 |
| 可以导入技能包或复制文件夹 | [下载纯技能 ZIP](https://github.com/mengmian404/skill-fusion/releases/download/v1.3.1/skill-fusion-1.3.1.zip)，里面只有 `skill-fusion/` 目录 |
| 本地使用，想要离线安装和指令页 | [下载完整安装包](https://github.com/mengmian404/skill-fusion/releases/download/v1.3.1/Skill-Fusion-1.3.1-Installer.zip)，解压后打开 `Start.html` |
| 无法安装或只能聊天 | [复制免安装指令](docs/portable.md)，直接拿到技能正文和试题 |

### 用命令安装

在项目目录运行。需要 Node.js 22.20+。安装前可查看[技能源码](skills/skill-fusion/SKILL.md)和 [skills 命令行工具](https://github.com/vercel-labs/skills)的说明。

~~~sh
npx skills add mengmian404/skill-fusion --skill skill-fusion
~~~

### 做第一个技能

打开新对话，试试这句话。

~~~text
用 skill-fusion 做一个写版本更新说明的技能。用虚构的提交记录试一遍，确保发版前撤回的功能不会写进更新说明。
~~~

也可以直接说自然语言，或用上面的[指令](#指令速查)指定要做哪一步。支持文件访问时，也能直接让 Agent 阅读仓库中的 [SKILL.md](skills/skill-fusion/SKILL.md) 和它引用的文件。

**不同环境能做的事有区别。** 检索公开资料需要网络，自动校验、保存进度和打包需要读写工作区、执行命令和 Python 3.10+。纯对话版只提供方法、技能文本和可做的人工检查，不能替你安装或运行脚本。

[各客户端的目录和调用示例](docs/agents.md) · [跨客户端验证记录](docs/compatibility.md) · [安装包与校验文件](https://github.com/mengmian404/skill-fusion/releases/tag/v1.3.1)

<details>
<summary>用离线指令页选择任务和调用方式</summary>

打开完整安装包中的 `Start.html`，点一下指令就能看到对应示例。右侧可选通用指令、斜杠命令、美元符号命令、指定文件或直接粘贴。页面只在本地生成文字。

![离线指令页，可按客户端选择调用方式](docs/start.png)

</details>

## 你会拿到哪些文件

具备本地执行条件时，默认在当前工作区的 `outputs/Skill-Fusion/runs/` 中交付，Agent 会给出具体路径。生成的子技能可以单独运行，默认不会写进你的全局目录。

| 文件 | 用途 |
| --- | --- |
| `candidate/技能名/SKILL.md` | 合成的技能入口，必要时附参考资料和脚本 |
| `evidence.json` | 查过的来源、采纳与舍弃的原因、未查到的证据 |
| `cases.json` | 常规任务、边界情形、相邻请求和验收条件 |
| `trials/轮次/packets/题号.zip` | 按需导出的原题和指定附件，只供本地试用，不含评分表和技能文件 |
| `trials/轮次/REPORT.md` | 哪些用例通过、哪里失败、对照怎样做 |
| `trials/轮次/技能名.zip` | 只含技能的本地压缩包。证据或试用不足会标为草稿，存在明确失败项时先修复 |

例如，给开发者写更新说明时，只看提交标题会把发版前已撤回的功能写进去。只看两版代码的差异，又可能漏掉服务端试点。万技归一会找出这类分歧，用能区分两种做法的任务试验，再决定保留哪些步骤。

本工具按当前模型和可用工具取舍。默认先查近 14 天的材料，再补查近 90 天的记录，最后追溯原始出处。实际覆盖受搜索权限、登录状态和数据可得性影响，会记录没查到的内容。能否改进要看具体任务的对照结果。静态检查或同会话试做无法证明它优于其他模型或所有同类技能。

## 万技归一如何改进自己

v1.3.1 修复了三类实际使用中遇到的问题。只给技能名称时可以定位已安装的原件。中途停下再继续，已经做过的题会保留。同一份产物得到相反判分时，验收会停下来要求复核。

v1.0.0 有一个能复现的误判。把同一份输出复制两次，分别标记为失败和通过，验收脚本就会记一次提升。v1.1.0 遇到这种冲突会要求复查。

[调研和取舍](docs/methods.md) · [两个版本的对照结果](docs/validation.md) · [复现脚本](tests/probe_versions.py)

- **合并重复材料。** 一次从多个公开仓库按路径抽取技能，保留固定版本和正文摘要。把同文副本放在一起复核，截断的正文不强行合并。检索草案只使用另提取的公开词。
- **先拿一道难题试做。** 原题和附件可以单独导出，和评分依据分开。没有同条件的独立结果就不统计提升。
- **分清执行和自动选择。** 明确点名能做，说明技能可以执行。客户端会不会主动选中，需要另看实际选择记录。

## 查看实现与测试

[调研方法](skills/skill-fusion/references/search.md)　·　[如何融合与验证](skills/skill-fusion/references/fit.md)　·　[项目与试用记录](skills/skill-fusion/references/run.md)　·　[安装验收记录](https://github.com/mengmian404/skill-fusion/releases/download/v1.3.1/installation-checks.json)

在仓库根目录可分别运行以下命令。测试使用临时目录和合成材料，无需调用付费模型。

~~~text
python -I -B -S tests/test_fusion.py
python -I -B -S tests/test_install.py
~~~

## 有一道容易出错的题？

欢迎[提一个 Issue](https://github.com/mengmian404/skill-fusion/issues/new)，写下任务、一个最小的虚构输入，以及什么结果算失败。例如“已撤回的功能仍出现在更新说明里”。请删去客户资料、账号和密钥。
