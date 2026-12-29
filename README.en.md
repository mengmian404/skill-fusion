# Skill Fusion

[中文](README.md) · [Commands](#commands) · [Quick start](#quick-start) · [Chat-only prompt](docs/portable.md#english) · [Downloads](https://github.com/mengmian404/skill-fusion/releases/tag/v1.3.1)

![Describe a task. Get a skill you can test in a fresh chat.](docs/fusion-en.png)

**An Agent Skill that builds other skills.** Describe a recurring task. Skill Fusion compares existing skills, examples and failure cases. It turns useful steps into a standalone `SKILL.md` and records why it kept them, along with sources and test results.

Use the [Agent Skills format](https://agentskills.io/specification) with a compatible client such as Claude Code, Cursor, Gemini CLI, GitHub Copilot, OpenCode, OpenClaw or Codex. If your agent only accepts text, [paste this self-contained prompt](docs/portable.md#english).

## Commands

One installation includes all eight commands. In your agent's chat, try `Use skill-fusion research data visualization`. Use your own skill locations in place of `./chart` and `./stats`.

| Command | Example for your agent | Result |
| --- | --- | --- |
| `new` | `Use skill-fusion new paper charts` | Build a standalone skill and try it on a fresh case |
| `research` | `Use skill-fusion research error bars` | Compare sources and tradeoffs only |
| `merge` | `Use skill-fusion merge ./chart and ./stats for chart review` | Resolve conflicts and create a separate skill |
| `upgrade` | `Use skill-fusion upgrade ./chart to check error bars` | Keep the original and compare both versions |
| `test` | `Use skill-fusion test ./chart` | Report failures without editing the skill |
| `resume` | `Use skill-fusion resume chart` | Continue a saved project |
| `status` | `Use skill-fusion status chart` | Read progress and the next step |
| `help` | `Use skill-fusion help` | Show the menu and examples |

For `test`, `merge` or `upgrade`, supply file paths or unambiguous local skill names. For `resume` and `status`, a project name or path is optional. If multiple projects match, the agent asks which one to use. You can also describe your task in natural language.

[Install](#quick-start) · [Enable six optional shortcuts such as `sf-merge`](docs/commands.md#english) · [See the eight commands in use](docs/command-checks.md#english) · [Try the sample](docs/try-it.md)

## Will the skill work in a fresh chat?

In one v1.1.0 trial, Skill Fusion built a Chinese copy editor for reports. It drew on two data analysis skills and statistical guidance from China's National Bureau of Statistics and Eurostat. It kept checks for denominators and time periods. It dropped the charting step because the editor only needed a corrected sentence.

A fresh chat received the generated file and a mock report. The draft claimed the overall pass rate **fell by 2.5 percentage points**.

| Group | Passed last quarter | Passed this quarter |
| --- | ---: | ---: |
| A | 9 / 10 | 8 / 10 |
| B | 20 / 100 | 25 / 100 |
| **All participants** | **29 / 110** | **33 / 110** |

Averaging the two group rates gives 55% and 52.5%. But group B has ten times as many people as group A. The generated skill counted participants and corrected the claim. The overall pass rate **rose by about 3.64 percentage points**, from 26.36% to 30%.

[Try the original Chinese task and inspect the generated file](docs/try-it.md) · [Read the trial notes in Chinese](docs/validation.md)

The chat was explicitly told to use the skill. It had no scoring rubric. This single trial did not test automatic selection or compare against the same model working without the skill.

## Quick start

Use the [skills CLI](https://github.com/vercel-labs/skills) with Node.js 22.20+ in your project directory. Choose the clients and scope when prompted.

~~~sh
npx skills add mengmian404/skill-fusion --skill skill-fusion
~~~

Or [download the skill folder as a ZIP](https://github.com/mengmian404/skill-fusion/releases/download/v1.3.1/skill-fusion-1.3.1.zip) and put the extracted `skill-fusion/` directory in the skills directory your client reads. Keep its scripts and references together. The [full installer](https://github.com/mengmian404/skill-fusion/releases/download/v1.3.1/Skill-Fusion-1.3.1-Installer.zip) also includes an offline prompt builder and an installer with backup support.

[Client paths and invocation examples](docs/agents.md#english) · [Compatibility checks](docs/compatibility.md#english) · [Source](skills/skill-fusion/SKILL.md)

## Build your first skill

Start a fresh session and describe a task with a specific failure you care about.

~~~text
Use skill-fusion to build a skill for writing release notes. Test it on a mock commit history where a feature was added and then reverted before release. Leave the reverted feature out of the notes.
~~~

For a narrower request, ask for research only. For upgrades, point to the original skill and ask to keep it for comparison.

Research requires access to sources. The local workflow needs file access, a shell and Python 3.10+ with the standard library. Chat-only mode provides text and manual checks without automatic discovery, persistent project files or script execution.

## What you get

With local execution enabled, look under `outputs/Skill-Fusion/runs/` in your workspace. Skill Fusion reports the exact folder and leaves installation of your new skill up to you.

| Output | What to look for |
| --- | --- |
| `candidate/<name>/SKILL.md` | A standalone skill, with supporting files when needed |
| `evidence.json` | Sources, decisions and gaps in the evidence |
| `cases.json` | Tasks, edge cases and acceptance criteria |
| `trials/<round>/REPORT.md` | Outputs, failures and comparison conditions |
| `trials/<round>/<name>.zip` | The skill package, marked as a draft when evidence or trials are incomplete |

## How a false improvement was caught

In v1.0.0, two identical outputs labeled “fail” and “pass” could count as a gain. In v1.1.0, the same pair is flagged for review. The comparison still accepts distinct outputs tested under matching conditions.

[Reproduction script](tests/probe_versions.py) · [Design notes in Chinese](docs/methods.md) · [Release and checksums](https://github.com/mengmian404/skill-fusion/releases/tag/v1.3.1)

To run the local tests from the repository root, use Python 3.10+.

~~~sh
python -I -B -S tests/test_fusion.py
python -I -B -S tests/test_install.py
~~~

## Have a counterexample?

[Open an issue](https://github.com/mengmian404/skill-fusion/issues/new) with a small public or synthetic input, the expected output and what went wrong. Leave out private data and credentials.
