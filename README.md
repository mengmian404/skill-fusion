# 万技归一 · Skill Fusion

给 Codex 一个领域。它会找现成的技能、高手做过的项目和失败案例，比较各自的做法，再把有用的部分合成一个可以单独使用的技能。

**[下载 Windows 一键安装包](https://github.com/mengmian404/skill-fusion/releases/download/v1.1.0/Skill-Fusion-1.1.0-Installer.zip)**　·　[版本和校验文件](https://github.com/mengmian404/skill-fusion/releases/tag/v1.1.0)　·　[技能源码](skills/skill-fusion/SKILL.md)

**已有 v1.0.0**　Windows 用户下载新版安装包，解压后双击 `Install-Windows.cmd`。安装器会备份未改动的原版再升级。遇到自定义内容、缺文件或多份安装时会停下，保留现状。新装可直接把下面一句发给 Codex。

[查看这次借鉴了哪些作者](docs/methods.md)　·　[查看新旧版实测对照](docs/validation.md)

## 安装，任选一种

**首次安装可直接发给 Codex。** 在有网络访问权限的本地 Codex 对话里复制下方整句。链接固定到 v1.1.0。

~~~text
请用 $skill-installer 安装 https://github.com/mengmian404/skill-fusion/tree/v1.1.0/skills/skill-fusion 到我的全局技能目录。保留已有的同名自定义版本。
~~~

**Windows 双击安装。** 下载上方 ZIP，完整解压，确认文件来源后双击 `Install-Windows.cmd`。看到 `READY` 就装好了。安装内容为本地的 7 个技能文件，无需管理员权限。安装器优先查找 Codex 附带的 Python，或使用电脑上已有的 Python 3.10 及以上版本。取到完整包后，双击安装过程无需联网。

## 第一次使用

装好后新开一个本地 Codex 对话，输入下面这一行。如果没看到技能，重启 Codex 后再试。

~~~text
$skill-fusion 科研论文绘图
~~~

也可以写具体目标。

~~~text
$skill-fusion 调研一线产品研究员如何从访谈提炼洞察。帮我做一个能回查原话、识别反例的技能。用模拟数据试一遍。
~~~

想先看资料就加“只调研，暂不生成技能”。想更新旧技能就附上名称或路径，说明“保留原版做对照”。任务中断后，在原工作区说“用 $skill-fusion 继续上次项目”。

安装包里的 `Start.html` 可以在本地浏览器打开。选择任务、填入领域、复制指令，再粘贴到 Codex。页面只生成文字，不会把输入发送到外部。

![万技归一的本地指令生成页，左边选择任务，右边预览并复制](docs/start.png)

## 这次更新了什么

- **合并重复材料。** 一次从多个公开仓库按路径抽取技能，保留固定版本和正文摘要。把同文副本放在一起复核，截断的正文不强行合并。检索草案只使用另提取的公开词。
- **先拿一道难题试做。** 原题和附件可以单独导出，和评分依据分开。两份相同内容被判出相反分数会要求复查。没有同条件的独立结果就不统计提升。
- **分清执行和自动选择。** 明确点名能做，说明技能可以执行。客户端会不会主动选中，需要另看实际选择记录。

## 最后能拿到什么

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

本工具按当前模型和可用工具取舍。默认单查近 14 天、补查 90 天并追溯原始材料。实际覆盖受搜索权限、登录状态和数据可得性影响，会记录没查到的内容。能否改进要看具体任务的对照结果。静态检查或同会话试做无法证明它优于其他模型或所有同类技能。

## 运行条件和常见问题

- 需要自己的 Codex 环境和可用模型。检索公开资料需要网络。安装包不附带账号、额度、平台权限或后台任务。关闭会话后不会自行运行。
- 配套脚本使用 Python 3.10+ 和标准库。没有 Python 时仍可通过 Codex 安装说明文件，自动校验、快照和打包功能需要可用的解释器。
- **macOS / Linux** 可用第一种方式，或在解压目录运行 `python3 -I -B -S install.py`。本版本的双击入口在 Windows x64 测试。其他系统未完成真机验收。
- 默认安装位置为 Windows 的 `~/.codex/skills/skill-fusion` 或 macOS / Linux 的 `~/.agents/skills/skill-fusion`。使用安装包时，已设置的绝对路径 `CODEX_HOME` 优先。不同 Codex 客户端的技能发现规则见 [Codex 官方技能指南](https://learn.chatgpt.com/docs/build-skills)。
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
