# Skill Fusion for Codex

[中文](README.md) · [Try the sample](docs/try-it.md) · [Quick start](#quick-start) · [Windows download](https://github.com/mengmian404/skill-fusion/releases/download/v1.1.0/Skill-Fusion-1.1.0-Installer.zip) · [Source](skills/skill-fusion/SKILL.md)

![Give Codex a task. Get a skill you can test in a fresh chat.](docs/fusion-en.png)

**A Codex skill that builds other skills.** Describe a task you do repeatedly. Skill Fusion compares existing skills, examples and failure cases, then turns the steps worth keeping into a standalone `SKILL.md`. You get the sources, the reasons behind each choice and the results of trial runs.

## Will the skill work in a fresh chat?

For one trial, Skill Fusion built a Chinese copy editor for reports. It drew on two data analysis skills and statistical guidance from China's National Bureau of Statistics and Eurostat. It kept checks for denominators and time periods. It dropped the charting step because the editor only needed a corrected sentence.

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

Choose one installation method. You need your own Codex environment and network access to research public sources. The validation and packaging scripts use Python 3.10+ and its standard library.

**Install in a project.** From your project directory, use the [skills CLI](https://github.com/vercel-labs/skills) with Node.js 22.20+ to install from the default branch.

~~~sh
npx skills add mengmian404/skill-fusion --skill skill-fusion -a codex
~~~

**Windows installer.** [Download the v1.1.0 ZIP](https://github.com/mengmian404/skill-fusion/releases/download/v1.1.0/Skill-Fusion-1.1.0-Installer.zip), verify the [checksum](https://github.com/mengmian404/skill-fusion/releases/download/v1.1.0/Skill-Fusion-1.1.0-Installer.zip.sha256), extract the archive and run `Install-Windows.cmd`. Look for `READY`. The installer backs up an unmodified v1.0.0 installation before upgrading and stops on conflicts. It was tested on Windows x64. macOS and Linux were not tested on physical devices.

**Install globally with Codex.** For a first install pinned to v1.1.0, send Codex this request.

~~~text
Use $skill-installer to install https://github.com/mengmian404/skill-fusion/tree/v1.1.0/skills/skill-fusion globally. Keep any existing custom version.
~~~

## Build your first skill

Start a fresh Codex chat in your project. Restart Codex if the skill is missing. Try a task with a specific failure you care about.

~~~text
$skill-fusion Build a skill for writing release notes. Test it on a mock commit history where a feature was added and then reverted before release. Leave the reverted feature out of the notes.
~~~

You can also ask for research only, or give it the path to an existing skill and ask for a side-by-side comparison. Keep the original for the comparison.

## What you get

Look under `outputs/Skill-Fusion/runs/` in your workspace. Skill Fusion reports the exact folder and leaves installation of your new skill up to you.

| Output | What to look for |
| --- | --- |
| `candidate/<name>/SKILL.md` | A standalone skill, with supporting files when needed |
| `evidence.json` | Sources, decisions and gaps in the evidence |
| `cases.json` | Tasks, edge cases and acceptance criteria |
| `trials/<round>/REPORT.md` | Outputs, failures and comparison conditions |
| `trials/<round>/<name>.zip` | The skill package, marked as a draft when evidence or trials are incomplete |

## How a false improvement was caught

In v1.0.0, two identical outputs labeled “fail” and “pass” could count as a gain. In v1.1.0, the same pair is flagged for review. The comparison still accepts distinct outputs tested under matching conditions.

[Reproduction script](tests/probe_versions.py) · [Design notes in Chinese](docs/methods.md) · [Release and checksums](https://github.com/mengmian404/skill-fusion/releases/tag/v1.1.0)

To run the local tests from the repository root, use Python 3.10+.

~~~sh
python -I -B -S tests/test_fusion.py
python -I -B -S tests/test_install.py
~~~

## Have a counterexample?

[Open an issue](https://github.com/mengmian404/skill-fusion/issues/new) with a small public or synthetic input, the expected output and what went wrong. Leave out private data and credentials.
