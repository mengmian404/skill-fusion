# 万技归一 · Skill Fusion

[English](README.en.md) · [指令速查](#指令速查) · [快速上手](#快速上手) · [免安装指令](docs/portable.md) · [下载 v1.4.0](https://github.com/mengmian404/skill-fusion/releases/tag/v1.4.0)

![说一件常做的事，做出一个新 Skill。比较同类技能、真实案例和失败教训，生成独立的 SKILL.md，再拿新题试一遍。](docs/fusion-cn.png)

**把常做的事写成一个新 Skill，或用旧 Skill 做错的例子来改进它。** 万技归一会查资料、比较做法，再用具体任务试一遍。生成的技能可以单独使用。

## 指令速查

| 想做什么 | 发给 Agent 的例子 | 你会拿到什么 |
| --- | --- | --- |
| `sf-new` 新建 | `用 sf-new 做一个写更新说明的技能，别把撤回的功能写进去` | 独立的 `SKILL.md`、参考来源和试用结果 |
| `sf-upgrade` 升级 | `用 sf-upgrade 改进 ./release-notes，标明哪些用户能用新功能` | 保留原件，另存新版，列出同一组题的新旧结果 |

想把几个技能合成一个新的，也用 `sf-new`，附上原件即可。中途停了，在原指令后说“接着上次做”。只想知道哪里有问题，就在 `sf-upgrade` 后加“先检查，别改”。

[下载两个独立指令](https://github.com/mengmian404/skill-fusion/releases/download/v1.4.0/Skill-Fusion-1.4.0-Commands.zip) · [升级旧安装](docs/agents.md#离线安装升级和备份) · [看实测](docs/command-checks.md) · [只用聊天框](docs/portable.md)

通过 `npx` 安装的通用包，写成 `skill-fusion new` 和 `skill-fusion upgrade`。支持 [Agent Skills](https://agentskills.io/specification) 的客户端可以按自己的方式调用，详见[各客户端安装说明](docs/agents.md)。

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

**希望在技能列表里看到两个指令**，选下面一种方式。

- 新安装可以[下载指令包](https://github.com/mengmian404/skill-fusion/releases/download/v1.4.0/Skill-Fusion-1.4.0-Commands.zip)，解压后把 `sf-new/` 和 `sf-upgrade/` 放进客户端读取的技能目录。两个文件夹彼此独立，也可以只放一个。
- 已有旧版，或想自动安装，可以[下载完整安装包](https://github.com/mengmian404/skill-fusion/releases/download/v1.4.0/Skill-Fusion-1.4.0-Installer.zip)。解压后 Windows 双击 `Install-Windows.cmd`，其他系统在解压目录运行 `python -I -B -S install.py --shortcuts`。需要 Python 3.10+。安装器会备份原版，遇到改过的同名技能会停下。[查看迁移说明](docs/agents.md#离线安装升级和备份)

**习惯用 npx**，在项目目录运行下面这条命令，按提示选客户端。也可以[下载同样的通用包](https://github.com/mengmian404/skill-fusion/releases/download/v1.4.0/skill-fusion-1.4.0.zip)。同一环境选一种安装方式即可。

~~~sh
npx skills add mengmian404/skill-fusion --skill skill-fusion
~~~

安装后新开对话。通用包可以直接发这句话。

~~~text
用 skill-fusion new 做一个写版本更新说明的技能。用虚构的提交记录试一遍，确保发版前撤回的功能不会写进更新说明。
~~~

[两条指令的更多例子](docs/commands.md) · [各客户端的目录](docs/agents.md) · [验证记录](docs/compatibility.md) · [技能源码](skills/skill-fusion/SKILL.md)

<details>
<summary>用离线指令页生成一条能直接复制的指令</summary>

打开完整安装包中的 `Start.html`。选新建或升级，填写任务，再选客户端接受的写法。页面在本地生成文本，刷新后清空。

![离线指令页，可按客户端选择调用方式](docs/start.png)

</details>

检索公开资料需要网络。自动校验、保存进度和打包需要工作区读写权限、命令行和 Python 3.10+。只能聊天时，用[粘贴版](docs/portable.md)获取技能正文和试题。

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

v1.4.0 把入口合并成新建和升级。用同样的材料重跑了写更新说明、改进灰度范围判断、融合两份技能这三个项目。三个交付包都和合并前逐字节一致。[查看 17 道题的实测记录](docs/command-checks.md)

v1.3.1 修复了三类实际使用中遇到的问题。只给技能名称时可以定位已安装的原件。中途停下再继续，已经做过的题会保留。同一份产物得到相反判分时，验收会停下来要求复核。

v1.0.0 有一个能复现的误判。把同一份输出复制两次，分别标记为失败和通过，验收脚本就会记一次提升。v1.1.0 遇到这种冲突会要求复查。

[调研和取舍](docs/methods.md) · [两个版本的对照结果](docs/validation.md) · [复现脚本](tests/probe_versions.py)

- **合并重复材料。** 一次从多个公开仓库按路径抽取技能，保留固定版本和正文摘要。把同文副本放在一起复核，截断的正文不强行合并。检索草案只使用另提取的公开词。
- **先拿一道难题试做。** 原题和附件可以单独导出，和评分依据分开。没有同条件的独立结果就不统计提升。
- **分清执行和自动选择。** 明确点名能做，说明技能可以执行。客户端会不会主动选中，需要另看实际选择记录。

## 查看实现与测试

[调研方法](skills/skill-fusion/references/search.md)　·　[如何融合与验证](skills/skill-fusion/references/fit.md)　·　[项目与试用记录](skills/skill-fusion/references/run.md)　·　[安装验收记录](https://github.com/mengmian404/skill-fusion/releases/download/v1.4.0/installation-checks.json)

在仓库根目录可分别运行以下命令。测试使用临时目录和合成材料，无需调用付费模型。

~~~text
python -I -B -S tests/test_fusion.py
python -I -B -S tests/test_install.py
~~~

## 有一道容易出错的题？

欢迎[提一个 Issue](https://github.com/mengmian404/skill-fusion/issues/new)，写下任务、一个最小的虚构输入，以及什么结果算失败。例如“已撤回的功能仍出现在更新说明里”。请删去客户资料、账号和密钥。
