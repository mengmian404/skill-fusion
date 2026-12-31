# Skill RSI

[中文](README.md) · [Commands](#commands) · [Quick start](#quick-start) · [Chat-only prompt](docs/portable.md#english) · [Downloads](https://github.com/mengmian404/skill-rsi/releases/tag/v1.7.0)

![Skill RSI builds skills and can improve its own evaluation process. A conflicting score on identical output now triggers review.](docs/rsi-en.png)

**Create or upgrade a skill with two commands.** Give your agent a recurring task or a `SKILL.md` that failed on a real example. It tries the skill, revises the failing part and tests again. The default is up to three rounds, including the first draft. It stops early when the checks pass.

RSI stands for **Recursive Self-Improvement**. The tool can apply its upgrade process to its own evaluation rules. [See how we reproduced a false improvement](#how-a-false-improvement-was-caught).

Previously **Skill Fusion**. [Migrate an existing installation](docs/agents.md#english).

## Commands

| Goal | What to send your agent | What you get |
| --- | --- | --- |
| `rsi-new` | `Use rsi-new to create a release notes skill that excludes withdrawn features.` | A standalone skill, sources and trial results |
| `rsi-upgrade` | `Use rsi-upgrade on ./release-notes to distinguish pilots from full releases.` | A separate candidate, task-level results and a recommendation on whether to switch. |

Add **“use two local reviewers”** to either request to use two configured models. By default only your current agent runs. The portable ZIP is about 61 KiB and ships without model weights or SDKs.

In one local test, a draft produced `R32` where the ticket label needed a prefix. The second round produced `TICKET-R32` and passed a held-out example. In a separate release-notes test, the reviewers disagreed and the run stopped. [Review setup and trial details](docs/iterations.md#english)

**Should you switch if the candidate passes every check?** Keep the original if it also passes. If a fix works on just one example, test it on fresh material. [See how the decision works](docs/upgrade.md#english).

To combine several skills, give them to `rsi-new` as references. To resume, repeat the command with “continue the last project”. For a review, ask `rsi-upgrade` to “check only, leave files unchanged”.

[Download both commands](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/Skill-RSI-1.7.0-Commands.zip) · [Usage examples](docs/commands.md#english) · [Workflow checks](docs/command-checks.md#english) · [Chat-only prompt](docs/portable.md#english)

The portable `npx` package uses `skill-rsi new` and `skill-rsi upgrade`. See the [client guide](docs/agents.md#english) for tools that support [Agent Skills](https://agentskills.io/specification).

## Will the skill work in a fresh chat?

In one v1.1.0 trial, Skill RSI built a Chinese copy editor for reports. It drew on two data analysis skills and statistical guidance from China's National Bureau of Statistics and Eurostat. It kept checks for denominators and time periods. It dropped the charting step because the editor only needed a corrected sentence.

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

For two entries in your client’s skill picker, choose one of the following.

- For a fresh install, [unzip the commands](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/Skill-RSI-1.7.0-Commands.zip) and put `rsi-new/` and `rsi-upgrade/` in your client’s skills directory. Either folder can run on its own.
- To migrate from a previous version, [extract the full installer](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/Skill-RSI-1.7.0-Installer.zip). Run `Install-Windows.cmd` on Windows or `python -I -B -S install.py --shortcuts` elsewhere. The installer requires Python 3.10+, backs up stock copies and stops on a modified destination. See the [migration guide](docs/agents.md#english).

If you prefer a single portable package, [download the skill ZIP](https://github.com/mengmian404/skill-rsi/releases/download/v1.7.0/skill-rsi-1.7.0.zip) or run the [skills CLI](https://github.com/vercel-labs/skills) from your project.

~~~sh
npx skills add mengmian404/skill-rsi --skill skill-rsi
~~~

Start a fresh conversation and try the portable package.

~~~text
Use skill-rsi new to create a release notes skill. Test it on sample commits that include a change withdrawn before launch.
~~~

[Client paths and examples](docs/agents.md#english) · [Compatibility checks](docs/compatibility.md#english) · [Source](skills/skill-rsi/SKILL.md)

Web research requires access to sources. Local checks, persistent projects and packaging require file access, a shell and Python 3.10+. The [chat-only prompt](docs/portable.md#english) provides text and manual checks.

## What you get

With local execution enabled, look under `outputs/Skill-RSI/runs/` in your workspace. Skill RSI reports the exact folder and leaves installation of your new skill up to you.

| Output | What to look for |
| --- | --- |
| `candidate/<name>/SKILL.md` | A standalone skill, with supporting files when needed |
| `evidence.json` | Sources, decisions and gaps in the evidence |
| `cases.json` | Tasks, edge cases and acceptance criteria |
| `trials/<round>/REPORT.md` | Outputs, failures and comparison conditions |
| `trials/<round>/panel.json` | Local round and reviewer records when model review is enabled |
| `trials/<round>/<name>.zip` | The skill package, marked as a draft when evidence or trials are incomplete |

## How a false improvement was caught

We ran the same checks against v1.0.0, v1.1.0, v1.4.0 and the current version. In v1.0.0, two identical outputs labeled “fail” and “pass” counted as a gain. All three later versions flagged the contradiction for review. The control with two different outputs and matched conditions still counted the gain.

~~~sh
python -I -B -S tests/probe_versions.py skills/skill-rsi
~~~

Compare `copied` with `control`. To try [v1.0.0](https://github.com/mengmian404/skill-rsi/releases/tag/v1.0.0), point the last argument to its extracted skill directory. This tests the evaluator itself. Improvements on other tasks need their own evidence. The agent runs in a user-initiated session and leaves the original intact by default.

[Reproduction script](tests/probe_versions.py) · [Design notes in Chinese](docs/methods.md) · [Release and checksums](https://github.com/mengmian404/skill-rsi/releases/tag/v1.7.0)

To run the local tests from the repository root, use Python 3.10+.

~~~sh
python -I -B -S tests/test_fusion.py
python -I -B -S tests/test_install.py
python -I -B -S tests/test_iterations.py
~~~

## Have a counterexample?

[Open an issue](https://github.com/mengmian404/skill-rsi/issues/new) with a small public or synthetic input, the expected output and what went wrong. Leave out private data and credentials.
