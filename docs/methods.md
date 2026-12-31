# Skill RSI 如何改进自己

2026 年 12 月 29 日，先用 v1.0.0 建项、保留原版和选题，写好检查项后再动代码。把查到的经验放到三个问题上。哪些作者真的做过，哪一步容易误判，换一批材料后还能否用？[实测记录](validation.md)列出旧版、新版和持平的结果。

本轮登记 25 条材料，含 1 条本地观察和 1 条社区线索。其余 23 条按作者团队或同一实践归为 15 组。这里记录决定实现的取舍。检索以公开可查证的中英文材料为主，没有覆盖所有社区。

## 同题都通过，还要不要换版

以写更新说明为例，原版和新版都没有把撤回的功能写进公告，说明两版都能应付这份材料。要判断修改是否有用，还得找到它修好的错误，并用另一份材料再试。v1.6.0 增加了[单独的版本建议和七组复现样例](upgrade.md)。

这次参考了 Justin Wetch 的 [Skill RSI 评测设计](https://github.com/justinwetch/Skill-RSI/blob/6c5c004becd31c98771275385fd56946d5506d47/docs/HOW_IT_WORKS.md)。我们沿用了分开测试原有行为和本轮目标、保留失败线索的思路，具体判断按本项目的逐项检查独立实现。默认由当前 Agent 试做。v1.7.0 加入了可选的[多轮自动试做和多模型评审](iterations.md)。参考 [Justin Wetch 的迭代流程](https://github.com/justinwetch/Skill-RSI/blob/6c5c004becd31c98771275385fd56946d5506d47/src/lib/run-loop.js)设计停止条件，沿用本项目原有的失败检查、只读旧版和分开验收。程序用 Python 标准库实现，没有引入对方的运行环境。

让两个评审按不同顺序看产物，是为了减少把位置偏好当成质量差异的机会。[位置偏差研究](https://arxiv.org/abs/2406.07791)提供了背景。换序仍可能有偏差，尤其当一个模型也参与起草时。固定题目、保存结果并单独核对未见材料，也可对照 [Agent Skills 的评估指南](https://agentskills.io/skill-creation/evaluating-skills)。

## 怎样找到值得借鉴的做法

- [GBSOSS 的 skill-from-masters](https://github.com/GBSOSS/skill-from-masters/blob/dd4d1cd393652d8299ee8c641c254951a2e51561/skill-from-masters/SKILL.md) 从实践者和反例出发。[Vercel Labs 的 find-skills](https://github.com/vercel-labs/skills/blob/69d73634c66af94d1a381dac31bc01a2908834da/skills/find-skills/SKILL.md) 把问题拆成领域、动作和候选来源。Skill RSI 也先查有实际交付物的作者。榜单和转发可以发现人选，采用前要打开原文、样例或执行记录。
- [Fahd Seddik 的 Skill Constellations 预印本](https://arxiv.org/abs/2610.11169) 追踪了技能在仓库间的复制。由此给工具增加两层检查。先按固定链接去重，再对完整正文归组。作者归属、翻译关系、实际使用者和配套脚本仍要单独查，不能从哈希推断。这里只比较公开文本。
- [Matt Pocock 的 writing-for-agents](https://github.com/mattpocock/skills/blob/321658273cb1d20b76026717d027d505790106d4/skills/productivity/writing-for-agents/SKILL.md) 讨论步骤和参考资料该分别放在哪里。[SGLang 在 12 月 26 日合并的改动](https://github.com/sgl-project/sglang/pull/61722) 同时精简入口、合并重叠内容、拆出参考文件。[固定版本示例](https://github.com/sgl-project/sglang/blob/36884cc0771b664215456af3f134fa96563f078e/.agents/skills/llm-torch-profiler-analysis/SKILL.md) 展示了怎样按条件转去查资料。Skill RSI 把常用动作放在入口，把命令、表格和分歧处理分别放在三个参考页。

## 什么值得写进技能

[Jesse Vincent 的 writing-skills](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/writing-skills/SKILL.md) 用压力场景找出旧行为。[Thariq 在 X 的 Claude Code 实践](https://x.com/trq212/status/2033949937936085378) 解释了为什么应该积累反复踩过的坑。[Uber 团队](https://www.uber.com/us/en/blog/optimizing-ubers-agent-skills/) 会在隔离环境里重放原题、去掉某个步骤或整个技能。新版先保存旧版的错误，再挑出可能阻止这个错误的最小规则。如果旧版已经答对，优先检查能不能删掉重复内容。

例如，汇总几条群消息时，“以最后一条为准”和“按有效签发与撤销关系重建当前状态”在正常输入上可能没有区别。只需增加一条过期消息的最新转发，就能看出哪条规则可靠。不需要在入口反复提醒模型“认真阅读”。

[OpenAI 的 skill-creator](https://github.com/openai/skills/blob/4ab6e0fd99c6667163bc34173e3ed3a3fed75ebc/skills/.system/skill-creator/SKILL.md)、[Anthropic 的 skill-creator](https://github.com/anthropics/skills/blob/b0cbd3df1533b396d281a6886d5132f623393a9c/skills/skill-creator/SKILL.md) 和 [Agent Skills 的评测指南](https://agentskills.io/skill-creation/evaluating-skills) 分别提供了按需加载、前后版本对照和分离输出的实际做法。只借鉴能在本机验证的操作，不强制安装这些工具、另开付费模型或套用固定的测试配比。

## 怎样分清测试到底证明了什么

| 需要判断 | 参考的实践 | 1.1.0 采用的做法 |
| --- | --- | --- |
| 用户自然提问时会选中吗 | [Dominik Kundel 和 Gabriel Chua 的实验](https://developers.openai.com/blog/eval-skills)、[Vercel 的反例](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals)、[现行宿主说明](https://learn.chatgpt.com/docs/build-skills) | 给明确可复制的点名入口。只有真实选择记录支持自动触发结论 |
| 做完流程是否就解决问题 | [Thangarajah、Chen 和 Hassan 12 月 16 日的预印本](https://arxiv.org/html/2612.26833v1)、[美团的评测实践](https://tech.meituan.com/2026/08/07/Agent-Evaluation.html) | 分开检查选择、必要动作和最终交付。用能骗过形式检查的坏例试验收条件。编码代理上的数字不外推到其他领域 |
| 得分差异是否可信 | [评测器原文](https://github.com/anthropics/skills/blob/3d59511518591fa82e6cfcf0438d68dd5dad3e76/skills/skill-creator/agents/grader.md)、[匿名比较方法](https://github.com/anthropics/skills/blob/3d59511518591fa82e6cfcf0438d68dd5dad3e76/skills/skill-creator/agents/comparator.md)、[Anthropic 的评测说明](https://claude.com/resources/articles/improving-skill-creator-test-measure-and-refine-agent-skills) | 分开题面与判据。没有可回读产物或条件未核实时，保留执行记录，不统计独立增益。判分矛盾要复核 |
| 离开作者电脑能否使用 | [Pioneer](https://github.com/rock3r/pioneer/blob/d9bf1d71f78ac315ba8a30b397416c6ca9335ce9/README.md)、[skill-evals](https://github.com/maxvandenhoven/skill-evals/blob/b9fd86236fa612d324764b1ab89e6e3622ea91fd/README.md)、[sandiiarov 的维护范围设计](https://github.com/sandiiarov/skill-creator/blob/501d164e897659639db0e9c8077b85e47e199f59/README.md) | 在临时目录用交付包试运行，按文件清单识别可升级版本，保护自定义文件 |

小红书站内检索了 `skill-creator`，阅读了[兰松子关于评测盲区的笔记](https://www.xiaohongshu.com/explore/6addbc9700000000330343d1)。页面仅显示编辑于 12 月 20 日，首次发布时间未知，作为测试问题的线索。X 通过公开索引定位并直接核读作者文章。两处都没有推断全站流行度，原帖可能需要平台登录。

以下是当时的检索范围。近 14 个本地自然日为 2026 年 12 月 16 日至 29 日。本期能核对日期的有一篇预印本、一次 SGLang 合并和三处文件提交（find-skills、Pioneer、sandiiarov）。文件改动日期不能证明某个方法刚被发明或被广泛采用。另向前查 90 天和更早的原始做法。
