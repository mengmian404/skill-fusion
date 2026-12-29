# 万技归一 · Skill Fusion

[English](README.en.md) · [试一道题](docs/try-it.md) · [快速上手](#快速上手) · [Windows 下载](https://github.com/mengmian404/skill-fusion/releases/download/v1.1.0/Skill-Fusion-1.1.0-Installer.zip) · [查看源码](skills/skill-fusion/SKILL.md)

![给 Codex 一个需求，做出一个新 Skill。比较同类技能、真实案例和失败教训，生成独立的 SKILL.md，再拿新题试一遍。](docs/fusion-cn.png)

**一个专门做新 Skill 的 Codex Skill。** 告诉它你反复要做的事，万技归一会查别人怎么做，挑出适合你的规则，写成独立的 `SKILL.md`。你还能看到每条规则取舍的理由，以及它在哪些题上试过。

## 换个对话，生成的技能还会做吗？

这次让它做了个**简报核稿员**。它参考了两个数据分析技能，以及国家统计局和 Eurostat 的统计资料。核稿时要检查分母和时间范围，但编辑只需要一句能直接替换的文案，所以它去掉了每次都要画图的要求。

接着开一个新对话，只给生成的文件和一道模拟题。原稿写着「总体通过率下降了 2.5 个百分点」。

| 两组覆盖全体，人员不重叠 | 上季度通过人数 | 本季度通过人数 |
| --- | ---: | ---: |
| A 组 | 9 / 10 | 8 / 10 |
| B 组 | 20 / 100 | 25 / 100 |
| **合计** | **29 / 110** | **33 / 110** |

直接平均两组的通过率，确实会从 55% 降到 52.5%。但 B 组的人数是 A 组的 10 倍。核稿技能把人数加起来重算，给出了这句修改意见。

> 本季度总体通过率为 30%，较上季度的 26.36% **上升约 3.64 个百分点**。

[查看生成的 SKILL.md，自己试一次](docs/try-it.md) · [查阅完整实测](docs/validation.md)

这次明确指定了技能，没给评分表。它在新对话里答对了这道题。换成同一个模型直接答是否也能做对、客户端会不会自动选中技能，这次都没测。

## 快速上手

需要自己的 Codex 环境。**下面三种安装方式任选一种。** 只想看成品，可以直接打开[核稿示例](docs/try-it.md)。

### 在当前项目安装

在项目目录运行下面的命令。[skills 命令行工具](https://github.com/vercel-labs/skills) 需要 Node.js 22.20+，默认从仓库主分支安装。

~~~sh
npx skills add mengmian404/skill-fusion --skill skill-fusion -a codex
~~~

### Windows 一键安装

[下载安装包](https://github.com/mengmian404/skill-fusion/releases/download/v1.1.0/Skill-Fusion-1.1.0-Installer.zip) · [v1.1.0 发布页和校验文件](https://github.com/mengmian404/skill-fusion/releases/tag/v1.1.0)

完整解压后双击 `Install-Windows.cmd`。看到 `READY` 就装好了。安装器只写入 7 个技能文件，无需管理员权限。它优先使用 Codex 附带的 Python，也能使用电脑上已有的 Python 3.10+。解压后可离线安装。

已有 v1.0.0 时，安装器会先备份未改动的原版，再升级。遇到自定义内容、缺文件或多份安装时会停下，保留现状。

### 让 Codex 全局安装

首次安装时，在可以联网的本地 Codex 对话里复制下面这句话。链接固定到 v1.1.0。

~~~text
请用 $skill-installer 安装 https://github.com/mengmian404/skill-fusion/tree/v1.1.0/skills/skill-fusion 到我的全局技能目录。保留已有的同名自定义版本。
~~~

## 做第一个技能

装好后，在项目里新开一个 Codex 对话。如果没看到技能，重启 Codex 后再试。可以先用这个请求，看看它会选哪些核稿规则。

~~~text
$skill-fusion 给中文编辑做一个核稿技能。检查简报里的比例变化和统计口径，给出能直接替换原句的写法。用虚构数据试一遍。
~~~

也可以只给一个领域，或者指定最容易出错的情形。下面两条任选一条，单独发给 Codex。

~~~text
$skill-fusion 科研论文绘图
~~~

~~~text
$skill-fusion 做一个写版本更新说明的技能。用模拟的提交记录试试，确保发版前撤回的功能不会写进更新说明。
~~~

想先看资料就加“只调研，暂不生成技能”。想升级旧技能就附上名称或路径，说明“保留原版做对照”。任务中断后，在原工作区说“用 $skill-fusion 继续上次项目”。

<details>
<summary>用 Windows 安装包里的离线页面生成指令</summary>

打开安装包里的 `Start.html`，选择任务，填入领域，复制指令，再粘贴到 Codex。页面只生成文字，不会把输入发送到外部。

![万技归一的本地指令生成页，左边选择任务，右边预览并复制](docs/start.png)

</details>

## 你会拿到哪些文件

默认在当前工作区的 `outputs/Skill-Fusion/runs/` 中交付，Codex 会给出具体路径。生成的子技能可以单独运行，默认不会写进你的全局目录。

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

v1.0.0 有一个能复现的误判。把同一份输出复制两次，分别标记为失败和通过，验收脚本就会记一次提升。v1.1.0 遇到这种冲突会要求复查。

[调研和取舍](docs/methods.md) · [两个版本的对照结果](docs/validation.md) · [复现脚本](tests/probe_versions.py)

- **合并重复材料。** 一次从多个公开仓库按路径抽取技能，保留固定版本和正文摘要。把同文副本放在一起复核，截断的正文不强行合并。检索草案只使用另提取的公开词。
- **先拿一道难题试做。** 原题和附件可以单独导出，和评分依据分开。没有同条件的独立结果就不统计提升。
- **分清执行和自动选择。** 明确点名能做，说明技能可以执行。客户端会不会主动选中，需要另看实际选择记录。

## 运行条件和常见问题

- 需要自己的 Codex 环境和可用模型。检索公开资料需要网络。安装包不附带账号、额度、平台权限或后台任务。关闭会话后不会自行运行。
- 配套脚本使用 Python 3.10+ 和标准库。没有 Python 时仍可通过 Codex 安装说明文件，自动校验、快照和打包功能需要可用的解释器。
- **macOS / Linux** 可让 Codex 全局安装，或在解压目录运行 `python3 -I -B -S install.py`。本版本的双击入口在 Windows x64 测试。其他系统未完成真机验收。
- 使用安装包时，默认安装位置为 Windows 的 `~/.codex/skills/skill-fusion` 或 macOS / Linux 的 `~/.agents/skills/skill-fusion`。已设置的绝对路径 `CODEX_HOME` 优先。不同 Codex 客户端的技能发现规则见 [Codex 官方技能指南](https://learn.chatgpt.com/docs/build-skills)。
- 安装器遇到同名同版会直接复用，遇到同名自定义版本会停止。可在解压目录运行 `python -I -B -S install.py --check` 只校验、不写入。若出现冲突，先比较并备份自己的版本。旧项目和实验记录留在原工作区。升级备份在 `skills` 的上一级目录，文件夹名以 `skill-fusion-backup-1.0.0-` 开头，具体路径见安装器的 `Backup` 行。
- 公开检索只使用适合公开的关键词。不要在查询里放账号、密钥或客户原始材料。运行第三方代码和对外分享前，请核对来源、权限和许可。
- [检查安装包的 SHA-256](https://github.com/mengmian404/skill-fusion/releases/download/v1.1.0/Skill-Fusion-1.1.0-Installer.zip.sha256) 时，在 PowerShell 运行 `Get-FileHash .\Skill-Fusion-1.1.0-Installer.zip -Algorithm SHA256`。GitHub 自动生成的源码归档使用不同的校验值。

## 查看实现与测试

[调研方法](skills/skill-fusion/references/search.md)　·　[如何融合与验证](skills/skill-fusion/references/fit.md)　·　[项目与试用记录](skills/skill-fusion/references/run.md)　·　[安装验收记录](https://github.com/mengmian404/skill-fusion/releases/download/v1.1.0/installation-checks.json)

在仓库根目录可分别运行以下命令。测试使用临时目录和合成材料，无需调用付费模型。

~~~text
python -I -B -S tests/test_fusion.py
python -I -B -S tests/test_install.py
~~~


## 有一道容易出错的题？

欢迎[提一个 Issue](https://github.com/mengmian404/skill-fusion/issues/new)，写下任务、一个最小的虚构输入，以及什么结果算失败。例如“已撤回的功能仍出现在更新说明里”。请删去客户资料、账号和密钥。
