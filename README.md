# Skill RSI

[English](README.en.md) · [指令速查](#指令速查) · [快速上手](#快速上手) · [免安装指令](docs/portable.md) · [下载 v1.7.0](https://github.com/mengmian404/skill-rsi/releases/tag/v1.7.0)

![Skill RSI 能写技能，也能改进自己的验收方法。输出完全相同却评分相反时，新版会要求复查。](docs/rsi-cn.png)

**用两条指令新建或升级技能。** 给一个需求，或交给它一份做错过事的 `SKILL.md`。Agent 会试做，找出没通过的地方，改完再测。默认最多 3 轮，第一轮就做好也可以停。

RSI 指递归自我改进（Recursive Self-Improvement）。改进的对象也可以是 Skill RSI 自己。我们曾用它检查自己的评分规则，发现同一份输出只要打上相反的分数，就可能被算成一次进步。[看这道题怎么复现](#一次自测)

原项目 **Skill Fusion** 已更名。已装旧版的用户请看[迁移说明](docs/agents.md#离线安装升级和备份)。

## 指令速查

| 想做什么 | 发给 Agent 的例子 | 你会拿到什么 |
| --- | --- | --- |
| `rsi-new` 新建 | `用 rsi-new 做一个写更新说明的技能，别把撤回的功能写进去` | 独立的 `SKILL.md`、参考来源和试用结果 |
| `rsi-upgrade` 升级 | `用 rsi-upgrade 改进 ./release-notes，标明哪些用户能用新功能` | 原件、新版和一份说明是否值得换的对照报告 |

想让两个模型各看一遍，在原指令后加“**用本机双模型评审**”。默认只用当前 Agent。通用包约 61 KiB，不带权重或模型 SDK。额外评审需配置模型，意见不一致就停。

一次实测里，首稿把工单标签写成了 `R32`。第二轮改成 `TICKET-R32`，再换一个没用过的号码也通过了。另一次，两名评审对同一条发布说明有分歧，系统留下了两份意见。[看实测和配置](docs/iterations.md)

**新版全对，值得换吗？** 旧版也全对，就保留原版。只修好了原题，再换一份新材料试。旧题出了新错，先修复。[看两组同样多过 4 项检查、结论却不同的例子](docs/upgrade.md)

想把几个技能合成一个新的，也用 `rsi-new`，附上原件即可。中途停了，在原指令后说“接着上次做”。只想知道哪里有问题，就在 `rsi-upgrade` 后加“先检查，别改”。

[下载两个独立指令](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/Skill-RSI-1.7.0-Commands.zip) · [升级旧安装](docs/agents.md#离线安装升级和备份) · [看实测](docs/command-checks.md) · [只用聊天框](docs/portable.md)

通过 `npx` 安装的通用包，写成 `skill-rsi new` 和 `skill-rsi upgrade`。支持 [Agent Skills](https://agentskills.io/specification) 的客户端可以按自己的方式调用，详见[各客户端安装说明](docs/agents.md)。

## 换个对话，生成的技能还会做吗？

在 v1.1.0 的一次试用里，Skill RSI 做了个**简报核稿员**。它参考了两个数据分析技能，以及国家统计局和 Eurostat 的统计资料。核稿时要检查分母和时间范围，但编辑只需要一句能直接替换的文案，所以它去掉了每次都要画图的要求。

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

**希望在技能列表里看到两个指令**，选下面一种方式。

- 新安装可以[下载指令包](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/Skill-RSI-1.7.0-Commands.zip)，解压后把 `rsi-new/` 和 `rsi-upgrade/` 放进客户端读取的技能目录。两个文件夹彼此独立，也可以只放一个。
- 已有旧版，或想自动安装，可以[下载完整安装包](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/Skill-RSI-1.7.0-Installer.zip)。解压后 Windows 双击 `Install-Windows.cmd`，其他系统在解压目录运行 `python -I -B -S install.py --shortcuts`。需要 Python 3.10+。安装器会备份原版，遇到改过的同名技能会停下。[查看迁移说明](docs/agents.md#离线安装升级和备份)

**习惯用 npx**，在项目目录运行下面这条命令，按提示选客户端。也可以[下载同样的通用包](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/skill-rsi-1.7.0.zip)。同一环境选一种安装方式即可。

~~~sh
npx skills add mengmian404/skill-rsi --skill skill-rsi
~~~

安装后新开对话。通用包可以直接发这句话。

~~~text
用 skill-rsi new 做一个写版本更新说明的技能。用虚构的提交记录试一遍，确保发版前撤回的功能不会写进更新说明。
~~~

[两条指令的更多例子](docs/commands.md) · [各客户端的目录](docs/agents.md) · [验证记录](docs/compatibility.md) · [技能源码](skills/skill-rsi/SKILL.md)

<details>
<summary>用离线指令页生成一条能直接复制的指令</summary>

打开完整安装包中的 `Start.html`。选新建或升级，填写任务，再选客户端接受的写法。可以顺手设置轮数和评审方式。页面在本地生成文本，刷新后清空。

![离线指令页，可按客户端选择调用方式](docs/start.png)

</details>

检索公开资料需要网络。自动校验、保存进度和打包需要工作区读写权限、命令行和 Python 3.10+。只能聊天时，用[粘贴版](docs/portable.md)获取技能正文和试题。

## 你会拿到哪些文件

具备本地执行条件时，默认在当前工作区的 `outputs/Skill-RSI/runs/` 中交付，Agent 会给出具体路径。生成的子技能可以单独运行，默认不会写进你的全局目录。

| 文件 | 用途 |
| --- | --- |
| `candidate/技能名/SKILL.md` | 合成的技能入口，必要时附参考资料和脚本 |
| `evidence.json` | 查过的来源、采纳与舍弃的原因、未查到的证据 |
| `cases.json` | 常规任务、边界情形、相邻请求和验收条件 |
| `trials/轮次/packets/题号.zip` | 按需导出的原题和指定附件，只供本地试用，不含评分表和技能文件 |
| `trials/轮次/REPORT.md` | 哪些用例通过、哪里失败、对照怎样做 |
| `trials/轮次/panel.json` | 启用模型评审后保存的轮次、产物和逐项意见，仅留在本地记录中 |
| `trials/轮次/技能名.zip` | 只含技能的本地压缩包。证据或试用不足会标为草稿，存在明确失败项时先修复 |

例如，给开发者写更新说明时，只看提交标题会把发版前已撤回的功能写进去。只看两版代码的差异，又可能漏掉服务端试点。Skill RSI 会找出这类分歧，用能区分两种做法的任务试验，再决定保留哪些步骤。

本工具按当前模型和可用工具取舍。默认先查近 14 天的材料，再补查近 90 天的记录，最后追溯原始出处。实际覆盖受搜索权限、登录状态和数据可得性影响，会记录没查到的内容。能否改进要看具体任务的对照结果。静态检查或同会话试做无法证明它优于其他模型或所有同类技能。

## 一次自测

把同一份产物复制两次。一份标为“失败”，另一份标为“通过”。验收脚本会报告进步吗？

| 输入 | v1.0.0 | v1.1.0、v1.4.0 和本版 |
| --- | --- | --- |
| 两份产物内容相同，评分相反 | 误记为提升 1 项 | 不计提升，要求复查 |
| 两份产物不同，执行条件一致，确有一项从失败变成通过 | 计为提升 1 项 | 计为提升 1 项 |

在仓库根目录运行下面的命令。看 `copied` 和 `control` 两项。要做旧版对照，把最后一个参数换成解压后的 [v1.0.0](https://github.com/mengmian404/skill-rsi/releases/tag/v1.0.0) 技能目录。

~~~sh
python -I -B -S tests/probe_versions.py skills/skill-rsi
~~~

这次改进的是工具自己的验收规则。它能识别上述误判。能否让其他技能做得更好，仍要逐个任务验证。新版由 Agent 在用户发起的会话里生成，默认保留原件，不会自行替换或在后台持续运行。

v1.6.0 把“试用通过”和“建议换版”分开了。[复跑 7 组模拟对照](tests/probe_decisions.py)。沿用旧版材料重跑另外三个项目，交付包逐字节一致。[查看 17 道题的实测记录](docs/command-checks.md)

[调研和取舍](docs/methods.md) · [两个版本的对照结果](docs/validation.md) · [复现脚本](tests/probe_versions.py)

- **合并重复材料。** 一次从多个公开仓库按路径抽取技能，保留固定版本和正文摘要。把同文副本放在一起复核，截断的正文不强行合并。检索草案只使用另提取的公开词。
- **先拿一道难题试做。** 原题和附件可以单独导出，和评分依据分开。没有同条件的独立结果就不统计提升。
- **分清执行和自动选择。** 明确点名能做，说明技能可以执行。客户端会不会主动选中，需要另看实际选择记录。

## 查看实现与测试

[调研方法](skills/skill-rsi/references/search.md)　·　[如何融合与验证](skills/skill-rsi/references/fit.md)　·　[项目与试用记录](skills/skill-rsi/references/run.md)　·　[安装验收记录](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/installation-checks.json)

在仓库根目录可分别运行以下命令。测试使用临时目录和合成材料，无需调用付费模型。

~~~text
python -I -B -S tests/test_fusion.py
python -I -B -S tests/test_install.py
python -I -B -S tests/test_iterations.py
~~~

## 有一道容易出错的题？

欢迎[提一个 Issue](https://github.com/mengmian404/skill-rsi/issues/new)，写下任务、一个最小的虚构输入，以及什么结果算失败。例如“已撤回的功能仍出现在更新说明里”。请删去客户资料、账号和密钥。
