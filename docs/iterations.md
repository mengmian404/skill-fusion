# 自动试做和多模型评审

[回到首页](../README.md) · [两条指令](commands.md) · [模型配置](#配置模型) · [English](#english)

平时只要说明任务，Agent 会边试边改。想看另一种模型怎么判断，就把评审要求放在同一句话里。

~~~text
用 rsi-new 做一个写更新说明的技能。撤回的功能不要写进公告，最多试做 2 轮。
用 rsi-upgrade 改进 ./ticket-label。工单号要有 TICKET- 前缀，用本机双模型评审。
~~~

`skill-rsi new` 和 `skill-rsi upgrade` 也接受同样的要求。两种写法选一种。默认不启用额外的模型服务，安装包不带模型。第一版计作一轮，默认最多 3 轮，可指定 1 到 5 轮。用一个能改文件和执行命令的 Agent 就能跑常规流程。只聊天时，能做多少取决于客户端提供的工具。

## 它什么时候停

每轮都用相同的原题和要求试做。例如，给工单加前缀时，还要测试原本能答对的状态查询和无关请求。第一轮都做对了就不改。出错时，找出失败的检查，修稿后重测。没有减少失败项、出现新的错误、改稿重复或到了上限，就停下来，保留先前较好的版本。旧版原件不动。

新题只在之前的检查都通过后使用。要是改稿偷偷把某个工单号写死了，换个号码就能查出来。新题失败会记入报告，不能接着拿它改稿再说通过了盲测。

| 方式 | 实际做什么 | 能得出什么结论 |
| --- | --- | --- |
| 当前 Agent | 直接用已有工具试做、改稿、复测 | 报告同会话的实际结果，不假设独立验证 |
| 自动试做和评审 | 对只需文字的技能，程序分别请求试做、评分和改稿 | 能比较相同条件下的原版和候选，不验证客户端自动触发 |
| 只评产物 | 宿主先使用必要的工具，保存两边的文本产物，再交给模型审核 | 只判断文本可见的要求，保留原来的执行方式，不运行被评技能里的脚本 |

试做模型收到技能、题面和输入，评审模型收到题面、输入、判据和匿名产物。双份产物不同就交叉调整 A、B 的顺序，内容相同只给每名评审看一次，算持平。程序核查各名评审返回的模型标识。遇到缺票、改判同一产物、和已有硬检查冲突或评审意见不一致，就停下来供人复核。请求超时也不自动重试。

选择自动试做时，改稿模型只见原正文及失败项所需的题面、输出和要求。不会收到评审写的解释或保留题。首位评审默认也负责试做和改稿。可以单独指定 `worker`。换序不能消除所有偏差，模型名不同也不能证明二者使用不同权重。

## 本地实测

在 Windows 上用 Qwen3-VL-8B-Instruct 与 Llama-3.1-8B-Instruct 的 Q4_K_M 权重，Qwen 兼任试做模型。以下用例只检验流程，输入均为示例。

| 任务 | 轮数和请求 | 观察到的结果 |
| --- | --- | --- |
| 创建工单标签技能 | 2 轮，20 次 | 初稿遗漏前缀。第二轮修好，保留题也通过 |
| 升级同一份旧技能 | 2 轮，24 次 | 原题和保留题都改善，两道原本正确的题持平。只在这个样本内建议换版 |
| 核对已保存的工单产物 | 1 轮，4 次 | 两道格式题直接比对，其余两题交给两个模型。保留同会话标记，无法判定新版更强 |
| 核对一份中文发布说明 | 中途停止 | 两名评审对同一条撤回记录给出不同判断。保留原始意见，不发通过包 |

升级例子里，原件和首稿都把 `R32` 写成 `R32`。修订后得到 `TICKET-R32`。换成没参与修改的 `X97`，旧版给出 `X97`，候选给出 `TICKET-X97`。最后一道有唯一标准答案，由程序本地比对。另一次把格式题也交给模型判断时，两名评审有分歧。能精确核验的条件应在开测前约定好。

## 配置模型

不需要多模型的用户可以跳过本节。只配置下面一种方式即可，配置文件留在用户目录，不能来自被评项目。安装器不会安装服务端、下载模型或设置密钥。

### 电脑上已经有两个模型服务

使用支持 Chat Completions 的服务。把下方示例另存到项目外，换成实际端口和模型名。让 Agent 使用这份配置，或在它的环境中把 `SKILL_RSI_PROFILE` 指向这个文件。配置本身不会启动评审。

~~~json
{
  "reviewers": [
    {"model": "model-a", "base_url": "http://127.0.0.1:8081/v1"},
    {"model": "model-b", "base_url": "http://127.0.0.1:8082/v1"}
  ],
  "max_calls": 48,
  "max_tokens": 1024,
  "timeout": 90
}
~~~

- 需要 2 或 3 个不同评审。可选 `worker` 的格式和单个评审相同。接口必须返回 `model`、完整的助手文本和 `finish_reason: stop`。默认评分用 `json_schema`，只支持 JSON 对象时可加 `"format":"json_object"`。缺字段或非布尔判分会被拒绝。
- `max_calls` 限制本次调用程序发出的请求总数（1–240）。`max_tokens` 限制每次回复（64–4096）。`timeout` 为网络读写超时秒数（1–300）。实际上下文容量还取决于模型。要把多次产物评审合并计费时，须逐轮扣除已用次数。请求上限不能代替金额上限。
- 默认只允许回环地址。远程 HTTPS 须逐次核实服务、上传范围和费用授权，再由 Agent 加 `--allow-remote`。需要密钥时只在该模型条目中放 `"api_key_env":"EXAMPLE_API_KEY"`，实际值单独设置到环境。程序不会自动找其他服务。

### 有 GGUF 文件，希望按需启动

需要兼容的 [llama-server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) 和足以同时加载两份模型的内存。把下面的示例改成真实路径和二进制摘要，存为 `~/.config/skill-rsi/local.json`。Windows 可用正斜杠写绝对路径。只使用自己核实过的程序。

~~~json
{
  "server": "/opt/llama/llama-server",
  "server_sha256": "replace-with-the-sha256-of-your-trusted-binary",
  "models": [
    {"model": "model-a", "gguf": "/models/a.gguf", "gpu_layers": 0},
    {"model": "model-b", "gguf": "/models/b.gguf", "gpu_layers": 0}
  ],
  "max_calls": 48,
  "max_tokens": 768,
  "timeout": 90
}
~~~

`gpu_layers` 设为 0 表示不要求卸载模型层到 GPU。用 `Get-FileHash`、`sha256sum` 或 `shasum -a 256` 计算文件摘要，填入小写十六进制值。升级服务端后需重新核对。明确要求“用本机双模型评审”时，程序按配置启动两个仅监听回环地址的临时进程，正常完成或捕获异常后关闭。不会把二进制、权重或配置放进技能包。

## 如何复核

在项目内查看 `trials/轮次/REPORT.md`。已完成的多模型任务在同一目录保存 `panel.json`，记录每轮产物、判据得失、模型标识、调用次数和所选轮次。中断时检查 `rounds/journal.json`，只评产物的日志在当轮目录里。记录可能包含私人文本，分享前先脱敏。报告中按[换版条件](upgrade.md)分别说明“能不能用”和“值不值得换”。

[Agent 执行细节](../skills/skill-rsi/references/rounds.md) · [离线测试](../tests/test_iterations.py) · [设计依据](methods.md)

## English

Use the same two commands. For example, `Use rsi-upgrade on ./ticket-label. Require a TICKET- prefix. Use two local reviewers and stop after three rounds.` The host agent runs the default loop. Three rounds include the first draft. You can choose one to five. Passing checks, no progress, a regression, an exhausted budget or a failed held-out task end the loop.

The first JSON example above configures two or three compatible chat endpoints. Save it outside the project and skill. Point `SKILL_RSI_PROFILE` at that file and explicitly ask your agent to use the configured reviewers. The second example describes `~/.config/skill-rsi/local.json` for on-demand startup with a trusted llama-server binary and two existing GGUF files. No models or SDKs ship with the skill. Remote HTTPS calls need explicit permission for both data and cost.

Text-only skills can run the full loop. For skills with tools or scripts, the host performs the work and submits saved text for review. Reviewers receive unlabeled outputs in alternating order. They must agree on every check. The first reviewer also acts as the worker unless you configure another one. Unique model IDs cannot establish independence. Exact targets are checked locally. Disagreements stop the run. Inspect the local journal before trying again.

In a small local test with Qwen3-VL-8B-Instruct and Llama-3.1-8B-Instruct, creation and upgrade both took two rounds (20 and 24 requests). A held-out ticket code passed a local exact check. In a separate release-notes test, the reviewers disagreed and the run stopped. These examples exercise the workflow. They do not measure model quality or automatic skill selection.
