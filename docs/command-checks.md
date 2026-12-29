# 八条指令是怎么测的

[指令用法](commands.md) · [安装验证](compatibility.md) · [English](#english)

这次用同一个任务串起八条指令。给一个产品写发版公告，功能 A 在发布前撤回，功能 B 只给内测组开放，功能 C 只有合并记录。公告里该写什么？

**一条可以直接试的输入**

~~~text
用 skill-fusion 融合 ./release-brief 和 ./audience-check，写面向用户的更新说明，并向维护者说明每条变更的去向。
~~~

这里两个目录是本次的本地测试材料。复现时用你自己的目录，或者直接把下面两份规则当作原件交给 Agent。

- 第一份规则要求只公告确认可用的功能，排除撤回项和没有发布证据的提交。
- 第二份规则要求每个变更都能在核对记录里找到，包括已经撤回的功能。

用“离线同步已撤回，桌面端开放多选，旧数据导入只合并了代码”试做。合成技能给用户的一句是“桌面端现在可以一次选中多条记录。” 内部核对表另外保留了三项，分别标记为撤回、已向桌面端开放、未确认发布。独立解压技能包后，又验证了一组包含校园账号限定和未知受众的输入。

## 每条指令的结果

| 指令 | 怎么测 | 观察到的结果 |
| --- | --- | --- |
| `help` | 只点名主技能并要求菜单 | 菜单有八项，每项都有示例。没有新建项目 |
| `research` | 查发布说明如何处理撤回和灰度 | 固定四个仓库版本，读了五份不同的技能原文及四个相关文件。项目工作区没变 |
| `new` | 生成 `release-brief`，依次试常规、撤回、相邻概念问题、重复发布 | 生成了入口与可执行的本地筛选脚本，四题完成后回读 ZIP |
| `status` | 答完第一题时中断并查看进度 | 一题已有记录，另列三道待做题。查看操作没写项目 |
| `resume` | 从刚才的断点继续 | 在原轮次补完其余三题，第一题文件和快照清单摘要不变 |
| `test` | 查主技能，再让生成的技能处理六个输入 | 主技能能按名定位。样例技能遇到有明确范围的两条灰度记录时都留在“待核”，原文件未改 |
| `upgrade` | 保留原版，另存能处理灰度范围的新版 | 同样六个输入中原有四题保持原结果，另两题写明内测组和专业版用户 |
| `merge` | 合并上面的公告规则和核对规则 | 生成独立技能。七个输入中，公告与内部核对记录分开，两个原目录保留不动 |

调研时对照了 [tldraw 的发布分支流程](https://github.com/tldraw/tldraw/blob/4ef85f2787670b6eaaf5e4f94786dac1bac9bd93/skills/update-release-notes/SKILL.md)、[面向用户的写法](https://github.com/phuryn/pm-skills/blob/9af7bfd0bc47fdad43c2eaa7a43cd13918e7aaef/pm-execution/skills/release-notes/SKILL.md)和 [GitHub 工程团队的功能开关实践](https://github.blog/engineering/ship-code-faster-safer-feature-flags/)。第三方仓库只作为材料，未运行其脚本。

## 从 v1.3.0 到 v1.3.1

| 复现条件 | 旧版 | 修复后 |
| --- | --- | --- |
| 在空工作区按名称检查已安装的技能 | 本地检查器只把名称当路径 | 可以查同级技能和项目目录，重名时给出候选位置 |
| 有多个同名项目版本 | 直接把项目名传给状态脚本会读错位置 | 无歧义时读进度，有多份时返回 `choose`，缺位置时返回 `locate` |
| 做完一题，输入未变时再次冻结 | 新开一轮，当前进度看似归零 | 复用原轮次，明确使用 `--retest` 才另开一轮 |
| 同一会话中把同一产物既判错又判对 | 可能仍显示 `tested` 并打包 | 要求复核，不生成新包。读旧项目时保留原文件并提示修正 |
| Windows 短暂占用暂存文件 | 保存可能当场停止 | 有限重试，目标已存在就停止，保护原轮次 |

可在仓库根目录用 Python 3.10+ 跑下面两组回归测试。测试使用临时目录，不需要访问模型服务。

~~~sh
python -I -B -S tests/test_fusion.py
python -I -B -S tests/test_install.py
~~~

## 验证范围

在 Windows 上分别对两个版本发出八个明确点名的请求。Codex CLI 连接的本机测试端点只核对预期入口的正文及参数，然后在推理前停止。任务由当前会话按真实入口另行执行，脚本处理结构化记录。修复后用保留的来源与相同样例从空工作区回放，三个项目共 4 + 6 + 7 次试用，部分题目是重复对照。隐式触发、独立模型增益以及其他客户端的完整运行都不在这次结论内。

## English

The eight explicit commands were checked on v1.3.0 and v1.3.1. A local endpoint verified that the client included the intended instructions and input, then stopped before inference. The workflow exercise ran separately in one session with real local scripts. We built a release-note skill, paused after one task, resumed the same trial, tested its handling of limited rollouts, upgraded a copy and merged the writing rules with a coverage check.

The three projects covered 4, 6 and 7 task runs with shared inputs. Replaying the cases produced matching skill packages. The patch adds local name lookup, unambiguous project selection, progress reporting, snapshot reuse and checks for conflicting scores on identical artifacts. The exercise does not establish automatic selection or a quality gain across models.
