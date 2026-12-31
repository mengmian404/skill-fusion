# 两条指令

[返回首页](../README.md) · [安装与迁移](agents.md) · [实测记录](command-checks.md) · [English](#english)

看你最后想拿到什么。要从一个想法或几份参考做出新技能，用 `rsi-new`。要改好已有的某一份，用 `rsi-upgrade`。

## 新建技能

~~~text
用 rsi-new 做一个检查论文图表的技能。重点检查单位、样本量和误差线来源。
~~~

手头有几份值得参考的技能，直接附上文件或路径。

~~~text
用 rsi-new 参考 ./chart 和 ./stats，做一个能检查论文图表的新技能。两个来源意见不一致时，请给出取舍依据。
~~~

Agent 会比较原件，选择合适的做法，拿正常输入、容易出错的输入和相邻任务试一遍。新技能会单独保存。

## 升级技能

~~~text
用 rsi-upgrade 改进 ./chart。只有一次测量时，别自动画误差线。
~~~

给出技能名、路径或原件。没想好改哪里，可以只给原件。Agent 先找出旧版会做错的例子，保留旧版，再拿相同输入测试新版。报告会列出改善、持平、退步和未测项。比如新版不再给一次测量画误差线，下一步还要确认它能正确处理重复测量，再换一份图表试。看[什么时候值得换新版](upgrade.md)。

只想检查一下，就说“先只检查旧版，别改文件”。想接着上次做，就在原指令后说“接着做 chart-r2”。如果有多个同名项目，给出项目路径即可。

## 调整轮数和评审方式

默认由当前 Agent 自动试做，含初稿最多 3 轮。第一轮达标就停。输入“最多 1 轮”可只测首稿。两条指令都接受 1–5 轮。

~~~text
用 rsi-new 做一个工单分类技能，最多试做 2 轮。
用 rsi-upgrade 改进 ./release-notes，用本机双模型评审。
~~~

第二条需要[先准备两个模型](iterations.md)。需要脚本或工具的技能由 Agent 实做，再评已有文本。两名评审意见不一就停，不会自行改用别的服务。

## 在哪里输入

| 客户端接受的写法 | 新建 | 升级 |
| --- | --- | --- |
| 独立指令包，直接点名 | `用 rsi-new 做一个简报核稿技能` | `用 rsi-upgrade 改进 ./brief` |
| 支持斜杠调用 | `/rsi-new 简报核稿` | `/rsi-upgrade ./brief` |
| 支持美元符号点名 | `$rsi-new 简报核稿` | `$rsi-upgrade ./brief` |
| 通用包或 `npx` 安装 | `用 skill-rsi new 简报核稿` | `用 skill-rsi upgrade ./brief` |

以客户端实际显示的技能名和前缀为准。通用包也能写成 `/skill-rsi new` 或 `$skill-rsi upgrade`，前提是客户端支持该前缀。以上示例发给 Agent，终端只用来安装。

[下载独立指令包](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/Skill-RSI-1.7.0-Commands.zip) · [下载带离线指令页的安装包](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/Skill-RSI-1.7.0-Installer.zip) · [只能聊天时用这段提示](portable.md)

## English

Use `rsi-new` to turn a goal or several reference skills into one new skill. Use `rsi-upgrade` to improve one named original and test both versions with the same inputs. You can ask for “review only” or “continue the previous project” in the same request.

The default is up to three rounds. Add “at most two rounds” or “use two local reviewers” to the same prompt. [Set up optional model review](iterations.md#english).

Use your client’s skill picker or prefix. The standalone package exposes `rsi-new` and `rsi-upgrade`. The portable package takes `skill-rsi new` and `skill-rsi upgrade`. Send these prompts to your agent. [Installation guide](agents.md#english)
