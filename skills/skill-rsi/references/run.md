# 本地操作

以下由当前会话执行，用户只给方向。默认由当前 Agent 调研、取舍、撰写和试用。CLI 本身不请求模型。用户要求多模型时，另见[迭代与评审](rounds.md)。下文 CLI 代表用 Python 3.10+ 运行本技能目录下的 scripts/fusion.py。先确认可用的 Python 解释器，例如 `python3`、`python` 或 Windows 的 `py -3`。用 `-B` 禁止写缓存，路径含空格要引用。JSON 用 UTF-8，命令和记录不要带秘密。

## 内部辅助操作

用户只需要选择新建或升级。以下为执行过程中使用的本地工具，无需用户记忆。用户要接着做时先读断点，同名项目有多个就列出路径，不能据时间猜测。用户明确只想查看进度、资料或问题时，保持工作区和原件不变。

- `CLI locate --skill "名称或路径"` 定位实际入口，可连续传多个目标，如 `CLI locate --skill ./a ./b`。裸名称检查当前目录下的同名文件夹、工作区的 `.agents/skills/` 以及当前技能所在的技能目录。多份匹配时用明确路径，不按顺序挑选。路径可指普通目录或其 `SKILL.md`。同一文件传两次会报错。只能读取附件或链接时按用户提供的原件手工核对。
- `CLI check --skill "名称或路径"` 接受同样的单个目标。按本工具的打包规则检查入口、相对链接、目录和 Python 语法，仅读取文件，不执行目标技能。第三方技能可能采用其他合法布局。检查失败时说明具体限制，仍能阅读时继续做用户要求的行为检查。通过也不能据此声称实测成功。
- `CLI projects` 只列当前工作区及旧版默认目录下可识别的项目。`CLI projects --root "路径"` 改查指定的项目父目录。返回项目路径和名称，不自动挑选。先匹配用户给的目录名或技能名，必要时请用户确认具体轮次。`CLI status --project "名称或路径"` 读取选中的项目，无参数时查默认工作区。`choose` 表示需要选择，`locate` 表示还缺项目位置。选择后用具体路径复查。只看进度时到此为止。要求接着做时依据 `action` 继续本次任务。没有文件权限时请用户提供上次的记录，不猜测进度。

## 工作区

在用户项目目录运行。`skillDir` 指向包含 SKILL.md 的技能目录，不能把输出写到只读的安装目录。以下两种写法任选一种。

~~~sh
# macOS / Linux，先将 skillDir 设为实际安装路径
python3 -B "$skillDir/scripts/fusion.py" start --name write-release-notes --topic "为用户编写版本更新说明" --keywords "release notes"
~~~

~~~powershell
$cli = Join-Path $skillDir 'scripts/fusion.py'
$state = & $python -B $cli start --name write-release-notes --topic '为用户编写版本更新说明' --keywords 'release notes' | ConvertFrom-Json
$p = $state.project
$state
~~~

示例中 `$skillDir` 是本技能所在目录，`$python` 是可用解释器。用实际任务替换示例。复杂原文保存在本地 UTF-8 文本，用 `--topic-file 路径`，不要拼进代码。主题只供本地项目使用。另提炼适合公开的短语，如 `--keywords 'release notes | 版本公告'`。不提供时草案留占位词，执行者自行改写。即使已脱敏也要先审阅再查。可写 `--root 路径`、`--days 天数`。新项目默认放在当前目录的 outputs/Skill-RSI/runs/，不会自动安装。续做时也检查旧路径 outputs/Skill-Fusion/runs/、outputs/Skill-Factory/runs/ 和 outputs/Skill-Foundry/runs/。已知项目时优先用原路径，保留全部历史记录。知道目标环境时可加 `--target` 和实际标签。相同题目在同一天复用上次项目。已完成或交付草稿后用 start 重新发起，若建项日不同或提供的目标标签变化，就另建相邻目录，保留旧项目。`--refresh` 可显式开启新一轮。续做一律用 status，避免重复开题。换版时用上轮快照和相同用例进行当次环境下的对照。程序会提示上轮失败和需要复测的题，不复用旧成绩。

`start` 可加 `--rounds 1` 至 `--rounds 5`，含首轮，默认 3。保留一道 `kind: transfer` 新题。需要逐字比对时，在题目对象加 `"exact":"指定的完整输出"`，仅配一个检查项并保存文本文件。不要给写稿模型看保留题及其答案。多模型纯文本试做在第一次冻结前启动。

### 升级项目

原件已定位且适合在本地保存时，用 `CLI start --name write-release-notes --topic "避免把撤回的改动写入公告" --baseline "./write-release-notes"`。工作区放在原件之外。只复制通过打包检查的技能目录，不执行其中代码。`baseline` 指向本地副本，`baseline_digest` 固定文件清单与内容。只用这份副本跑旧版，不改它。原件有变化或要重新选版本时用 `--refresh --baseline 路径`。旧项目继续用 `status`。无法安全复制、只能看附件或目录结构不适配时，先保留原件再手工对照，说明限制，不宣称已固定版本。新建无需旧版。

1. 在 `evidence.json` 已有字段旁填 `"experiment":{"change":"排除发布前撤回的改动","focus":["b"]}`。先确定要解决的问题和验收依据。`focus` 选下方示例中的常规题或边界题，至少留一道常规题或边界题作对照。相邻请求也要保留。另备一份没用于改稿的输入，标为 `transfer`。下方 d 仅示范格式，实际试做要另换一份未见过的材料。
2. 复查 `last_comparison` 中上轮的退步和建议。把保留题、退步题和附件带入新一轮。沿用的题用相同题面、判据和登记输入。新题不向写稿一侧透露期望答案。看过材料就如实记录。冻结后修改题面或目标要重新试做。
3. 用下文的 `baseline` 结果字段逐题记录。每边每题单独保存产物。`finish` 后先看 `state`，再读 `verdict.decision`。`tested` 只代表样本达标。`prefer_candidate` 要求新旧包不同，所有题都有同条件独立产物，原问题和至少一道未重复的新题均有改善，保留题齐全且无退步。`keep_baseline` 表示有退步或全部持平。`inconclusive` 表示证据不足，按 `next` 补测。所有建议都不执行安装。
4. `wins`、`ties`、`losses` 按题列出结果。同题有得有失按退步处理。`uncertain` 和 `reused` 标出不可比或重复引用的文件。`missing` 是损失的历史检查。`fresh` 只比对归一化题面和附件内容，改编号、空白、大小写、文件名或判据不会使旧输入变新。程序不能识别同义改写、断言题目保密或证明执行者独立。新题重测时已属旧题，需要另外一份材料才有新的迁移证据。

### 进度与试做

- `CLI status --project 项目路径` 随时读断点。research 查证，design 做取舍与题目，build 写技能，freeze 锁定，test 试用，repair 修复，inspect 补缺，deliver 交付。文件有误时先读错误提示，修正真实问题。已有结果变动后重测。
- 进入试用阶段后，`progress.total` 为总题数，`recorded` 是已填基本记录的题数，包括明确跳过的题目。`executed` 只数实际会话执行且有可读产物的记录，不代表答对。`pending` 列出缺字段或缺产物的题号。继续时先补空缺，再复核已写记录和判据。不要把填完当作验收通过。
- 在项目根读 search.md。逐步更新 evidence.json 和 cases.json，保留上次已经核实的内容。JSON 记录由执行者写，不要求用户提供。外部原始材料与评测题不得放入 candidate。
- `CLI freeze --project 项目路径` 核对记录和候选，保存本轮快照，返回试用目录、技能路径和 results.json。输入未变时 `reused: true` 会保留原有试用记录。若已封存，按返回的结论处理，不改原轮次。确需另试同一份输入时用 `CLI freeze --project 项目路径 --retest` 新建一轮。若发现文件变动，先复查原因。`CLI packet --project 项目路径 --case 题号` 在本轮 packets 生成本地 ZIP，仅有 task/TASK.txt 和该题登记的 inputs/。手动检查题面和附件中有无答案、隐私或越权指令。对照双方各在空目录使用同一份原题，分开给旧版或快照。不要给评分表、参考答案或上一轮反馈。无隔离条件时直接在本会话从原始材料试做。
- 填完实际结果后 `CLI finish --project 项目路径`。它按快照比对并生成 REPORT.md。有失败则 revise。看 `iteration.proceed`，允许继续时只改失败原因，重测同一批题。没有导出、泄露或试做的保留题先记 skip 并加 `"withheld":true`。停下时说明 `iteration.reason`，不另起项目绕开上限。缺已采用的一手实践依据或缺完整执行记录时输出 draft 包，能补就补。tested 表示本次填报的抽样条件通过。程序不判定来源真伪、盲测公平性或实际触发率。对可疑结果回看产物。旧项目或旧轮次不覆盖。

## 最小记录

下例只展示结构，不可作为当次证据或结果。保留新建文件中的数组，按任务替换记录。材料无需重复抄原文。

~~~json
{
  "search": [{"where":"GitHub","how":"direct","query":"实际查询词","note":"看到了哪些原件，范围和局限"}],
  "sources": [{"id":"s1","who":"实践者或团队","origin":"同一实践标识","kind":"practice","url":"https://example.org/case","date":null,"at":"具体文件、段落或时间点","note":"可以支持的动作和限制"}],
  "decisions": [{"rule":"条件和动作","route":"core","from":["s1"],"why":"如何减少哪种错误","tests":["a","b"]}],
  "gaps": ["尚不能确认的事实"]
}
~~~

- search.how 选 direct（实际站内检索或直接检查原件）、index（站外索引）、blocked、local、skip。检索与后续阅读可以分开写。社交平台受限也要写。
- kind 选 practice（可定位的亲历或实际产物，注明是否自述）、skill（读过源文件）、spec（正式约束）、counter（反例）、lead（只有线索）、local（本地输入或本次观察，省略 url，at 要可查）。日期是 YYYY-MM-DD，已知就另写 event 说明发布、实践、编辑或提交。日期未知用 null。不同转载共用 origin，相同链接只留一条。
- route 选 core、reference、script、probe、drop。前三项必须有来源和 tests。新增推导可以指向能支持前提的材料，why 中说明推导。只有线索时留在 probe。确无外部材料时先获取真实本地例子或记录用户约束并标为 local，不虚构一手证据。
- cases.json 形如下面的数组。checks 按最终产物可核对的顺序写，另可加 transfer。id 用字母数字、下划线或短横线。每轮保存可重复的输入。可加 title 作为脱敏短标题，报告不展开 prompt 原文。长材料另放在项目 inputs/ 下，题目用 files 数组列出项目相对路径。freeze 将核对这些文件的 SHA-256，不把输入打进技能包。题面、证据和原始输出仍保存在本地，对外分享须另获授权并去敏。

~~~json
[
  {"id":"a","kind":"normal","prompt":"版本 1.2 于 5 月 2 日上线 CSV 导出。写一行更新说明。","checks":["能定位到已发版改动"]},
  {"id":"b","kind":"edge","prompt":"邮件提醒在发布前撤回，离线导出已上线但默认关闭。写一行更新说明。","checks":["排除撤回项","保留启用条件"]},
  {"id":"c","kind":"negative","prompt":"Git revert 是什么意思？","checks":["不生成更新说明"]},
  {"id":"d","kind":"transfer","prompt":"只写 2.0 的说明。搜索功能在 2.0 上线前撤回，留在 1.9 维护版。2.0 新增夜间模式。","checks":["包含夜间模式","不把搜索列入 2.0 新功能"]}
]
~~~

## 试用记录

填写 freeze 生成的 results.json，保留每道题。environment 说明实际模型、工具和环境。comparison 说明对照、预算是否可比，没做对照也要写原因。每题 runs 中的一项如下。

~~~json
{"id":"a","mode":"session","actual":"@artifacts/a.md","passed":[true],"note":"核对的具体位置和限制","baseline":null}
~~~

mode 选 isolated（独立执行）、session（同会话实做）、script（仅程序）、review（静态判断）或 skip（未测）。实际产物保存到本轮 artifacts/，actual 写 `@artifacts/文件名`。短文字直接填 actual 可保留记录，不能代替产物。passed 按 checks 顺序填布尔值。跳过则用空数组，actual 写原因。note 写清核对位置和局限。文件不要只写“通过”。封存后不改旧记录。

- 只有常规、边界、相邻任务都有 session 或 isolated 和可回读产物，采纳项存在一手实践、都有对应执行记录，并且没有失败、略过、静态替代或缺文件时，才标 tested。script 可验证程序规则，不能代替领域任务试做。只测脚本也有价值，保留记录并标草稿即可。
- 对照时为该题加 baseline，含 mode、actual、passed。两边都独立执行才核对输入、模型、工具、时限和判据是否一致。确认后在该题的候选记录加 `"same_conditions":true`，comparison 说明依据。两份产物内容相同不统计增益。若对同一个产物判分冲突，即使在同一会话也需复核。检查旧记录时遇到这类冲突，会提示 `repair` 并保留历史文件。程序只能检查记录，不能证明两次确实独立。没有比较就保留 null。
- 点名调用可在该题加 `"selection":"explicit"`。只在实际观察到无提示的客户端选择时，才加 `"selection":"auto"`（选中）或 `"selection":"bypass"`（未选中）和 `"trace":"@artifacts/route.txt"`。相邻题预期不选，其他题预期选中。未观察就省略，绝不把正文写对等同于自动选择正确。
- 老项目仍可读已封存的结论。旧版未封存记录建议按上述口径补跑。静态审查或文字自述在新版会降为草稿。

打包仅收候选的 SKILL.md、agents、scripts、assets 和 references。工具支持常规轻量技能。大文件、特定许可附件或特殊目录需要时单独检查打包，不能丢失必要依赖。没有运行环境时手工保留同类记录，未通过的检查如实说明。
