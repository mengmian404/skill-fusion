# 这次值得换新版吗？

[指令用法](commands.md) · [本地验证脚本](../tests/probe_decisions.py) · [English](#english)

比如写更新说明。旧技能把“仅受邀团队可用”写成了“所有人都能用”。改完以后，它能把这句话写对了。再给它一份新材料，这次功能只对按年付费的学校开放。如果它仍然漏掉范围，原题答对了也先别换。

把下面这句话发给 Agent 即可。

~~~text
用 rsi-upgrade 改进 ./release-notes。它经常把小范围试用写成全量发布。请保留原版，告诉我这次值不值得换。
~~~

## 读报告

先看候选本身是否达标，再看它相对原版有没有改善。两个版本可以同时通过。`tested` 只回答第一个问题。

| 报告建议 | 什么情况下会看到 | 下一步 |
| --- | --- | --- |
| 本轮建议采用候选 `prefer_candidate` | 原问题和另一个未重复的输入都显示改善，保留题齐全，没有已知退步，整组有同条件独立产物 | 查看样本和代价，决定是否替换 |
| 保留原版 `keep_baseline` | 全部持平，或旧版原本能做对的检查出现退步 | 全平就先停。有退步先重现失败 |
| 暂不能判断 `inconclusive` | 缺对照、条件不同、只修好原题、证据冲突等 | 按报告的提示补证据，保留原件 |

`revise` 表示候选还有失败项，不会导出这个版本。`draft` 表示当前试做或依据不足。`finish` 不会覆盖原版。没有独立执行条件时，仍能在当前会话里做一次实际检查，并按实际情况记录。

## 拿两份发布说明技能试一次

我们从[三组工作流记录](command-checks.md)取出一个真实生成过的发布说明技能和它的升级版。沿用六道题，再写一份校园系统的更新记录。输入里有一条明确发布给毕业生的功能、一条受众留空的门禁卡功能，还有已撤回和仅计划的条目。

- 旧技能写出了缴费单修复，把离校证明和门禁卡都留给维护者确认。
- 修订版写出“2027 届毕业生现在可以申领电子离校证明，缴费单重复显示的问题也已修复。”只有门禁卡留待确认。

两边在七题上分别通过 13/17 和 17/17 项检查。运行的是两份发布说明技能中的脚本，文本由同一会话整理和核对。因此报告给了 `tested` 和 `inconclusive`。这能展示一个具体行为的变化，不能据此断言哪个模型更好，也不能把这两个分数当成两个 Skill RSI 项目的分数。

## 同样多过四项，结论可以不同

下面七轮都用同一组十道题。前六道检查已有行为，另外两道针对本次改动，两道看换了材料还能不能做好。每题四个检查。脚本向工作流提供模拟结果，不调用模型。旧版已能拦住失败和漏测，v1.6.0 新增了最后一列。

| 情形 | 通过项净变化 | v1.5.0 和 v1.6.0 的验收状态 | v1.6.0 版本建议 |
| --- | ---: | --- | --- |
| `tie` 全部持平 | 0 | `tested` | 保留原版 |
| `fix` 原题、新题各多过两项 | +4 | `tested` | 本轮建议采用候选 |
| `focused` 只有原题多过四项 | +4 | `tested` | 暂不能判断 |
| `regression` 旧题丢两项，其他题多过八项 | +6 | `revise` | 保留原版 |
| `incomplete` 缺三题 | +8 | `draft` | 暂不能判断 |
| `split` 三题改善、五题退步、两题持平 | +4 | `revise` | 保留原版 |
| `fourthMissing` 只缺最后一题 | +6 | `draft` | 暂不能判断 |

净变化只计算已观测的题。任意一项必需检查从通过变成失败，都要单独处理。不要拿总分抵消。

在仓库根目录运行下面的命令。第二条里的路径换成在本地解压的 [v1.5.0](https://github.com/mengmian404/skill-rsi/releases/tag/v1.5.0) 技能目录。只运行信任的代码。

~~~sh
python -I -B -S tests/probe_decisions.py
python -I -B -S tests/probe_decisions.py /path/to/v1.5.0/skill-rsi
~~~

## 下一轮能沿用什么

- 本地升级时先检查旧技能，另存副本。把本次改动、想解决的题和要保留的检查记在工作区。需要填的字段见[操作说明](../skills/skill-rsi/references/run.md#升级项目)。
- 下一轮保留失败记录和原有检查。换题号、挪动同一份附件或改评分条件，不会把看过的输入变成新输入。程序会提示漏掉的保留题。跨轮不会拿旧分数代替本轮实做。
- 记录里写了独立执行，不代表程序能证明执行独立。内容摘要可以认出原文和相同附件，识别不了所有近义改写。输入是否真正没参与改稿，要由执行者核对。

## 设计参考

[Justin Wetch 的同名项目](https://github.com/justinwetch/Skill-RSI/blob/6c5c004becd31c98771275385fd56946d5506d47/docs/HOW_IT_WORKS.md) 把稳定题、探索题和实验历史放在一起。这里借鉴的是把原有行为和本轮目标分开验证、给下一轮保留失败线索的做法。旧版对照也参考了 [Agent Skills 的评测指南](https://agentskills.io/skill-creation/evaluating-skills)。本项目用 Python 标准库独立实现，按每项验收结果给出建议，不需要外部评审服务。

## English

A candidate can pass every check and still tie the original. `state` describes the candidate. `verdict.decision` tells you whether the recorded evidence supports switching.

- `prefer_candidate` requires a gain on the target and a different, previously unrecorded transfer input. All controls must be retained and every comparison must have matching conditions and separate independent artifacts. The packages must differ.
- `keep_baseline` covers ties across all comparable tasks and regressions on previously passing requirements.
- `inconclusive` covers incomplete evidence, unequal conditions, conflicting scores and improvements seen only on the original task.

Run `python -I -B -S tests/probe_decisions.py` from the repository root. The seven synthetic scenarios exercise the decision logic. They establish no model quality or automatic routing rate. No outcome installs the candidate.
