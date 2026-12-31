# 两条指令的实测记录

[指令示例](commands.md) · [安装测试](compatibility.md) · [English](#english) · [上一版记录](https://github.com/mengmian404/skill-rsi/blob/v1.5.0/docs/command-checks.md)

v1.7.0 新增了[自动修订与两个本地模型的实测](iterations.md#本地实测)。下面是另一组保留旧任务的回归检查。

用实际安装的 v1.7.0 在空工作区重跑改名前的更新说明案例。沿用相同的来源快照、输入和验收条件。三个项目共 17 道题，核对了输出和压缩包。项目名、脚本与测试数据均为示例。

| 指令 | 输入与检查项 | 实际结果 |
| --- | --- | --- |
| `rsi-new` | 从发版记录生成 `release-brief`。4 题中做完第 1 题暂停，再继续 | 找到原轮次和剩下 3 题。第一份产物、冻结记录未变，完成后只保留一个轮次 |
| `rsi-upgrade` | 改进 `release-brief`，使用 4 个已有场景和 2 个新增灰度场景 | 原版在两个新增场景中把有开放范围的条目标为待核。新版保留了内测组、专业版等范围。原有 4 题结果不变，原件和旧记录保留 |
| `rsi-new` | 参考 `release-brief` 和 `audience-check` 新建 `scoped-notes`，试 7 题 | 说明里只放已确认条目，撤回、范围待核等状态留在核对记录里。两份原件保留 |

例如，新版能写出“专业版：可下载月报”，同时保留另一条“修复了错别字”。缺少开放范围时仍标为待核。

新建和升级都有结果时，只给同名项目，程序会列出两个候选。指定 `release-brief-r2` 能读到升级版。重复读取已完成项目时沿用原轮次，明确要求重测才另开一轮。三个项目交付包的 SHA-256 都与上一版一致。

## 版本建议的单独测试

上面的 17 道题沿用旧工作区格式，验证现有功能。v1.6.0 引入的版本建议用[另七组模拟数据](upgrade.md)验证。同样是候选全部通过，持平、只修好原题、修好原题且在新题上复现三种情况分别得到保留原版、暂不能判断和本轮建议采用候选。记录中的执行模式是测试输入，不能当成独立模型试验。

## 验证范围

- 客户端点名检查覆盖两条指令各三种请求。只有目标技能正文被展开，测试端点在模型推理前停止。
- 工作流另用同一会话和本地脚本执行，核对了具体行为、记录和产物。没有重新检索来源，没有独立模型盲测，也没有测自然语言自动触发率。

## English

In a clean workspace, `rsi-new` created a release notes skill and resumed after the first of four cases. `rsi-upgrade` kept the four existing results and retained audience details in two new rollout cases. A second `rsi-new` project combined two sources across seven cases. All three artifacts matched the previous version byte for byte. This replay used fixed inputs, local tools and one session. Six explicit loading checks stopped before inference. Automatic routing remains untested. See the separate [two-model trials](iterations.md#english).
