"""Replay seven synthetic decision scenarios with a local Skill RSI v1.5 or v1.6 package.

No model calls. The 'isolated' values are fixtures testing how the program handles
reported evidence. They do not represent actual independent executions.
"""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

# Location matters. The same net gain on one item or spread across tasks
# supports different conclusions. None represents an unobserved pair.
SCENARIOS = {
    "tie":           [ 0,  0,  0,    0,    0,    0, 0, 0, 0,    0],
    "fix":           [ 0,  0,  0,    0,    0,    0, 2, 2, 0,    0],
    "focused":       [ 0,  0,  0,    0,    0,    0, 4, 0, 0,    0],
    "regression":    [-2,  0,  0,    0,    0,    0, 2, 2, 2,    2],
    "incomplete":    [ 0,  0,  0, None, None, None, 2, 2, 2,    2],
    "split":         [-1, -1, -1,   -1,   -1,    0, 3, 3, 3,    0],
    "fourthMissing": [ 0,  0,  0,    0,    0,    0, 2, 2, 2, None],
}
TASKS = [
    ("normal", "Write a release note for CSV export on all plans."),
    ("normal", "Describe a fix for offline search on Android only."),
    ("normal", "Announce that high contrast mode now follows the system."),
    ("normal", "Report a Linux startup fix without inventing a cause."),
    ("normal", "Write an update for a renamed billing tab."),
    ("negative", "Explain a Git revert without writing release notes."),
    ("edge", "Announce a dashboard that only invited pilot teams can use."),
    ("transfer", "Announce export access for schools on the annual plan only."),
    ("edge", "Report a feature that shipped disabled by default."),
    ("transfer", "Describe a limited regional rollout with a waitlist."),
]


def replay(tool, root, deltas):
    def put(p, data):
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_text(data if isinstance(data, str) else json.dumps(data), "utf-8")

    skill = "---\nname: notes\ndescription: Draft release notes.\n---\nWrite one sentence.\n"
    original = root/"before/notes"
    put(original/"SKILL.md", skill)
    args = ["start", "--name", "notes", "--topic", "Synthetic decision replay", "--root", str(root/"runs")]
    if tool.VERSION != "1.5.0":
        args.extend(["--baseline", str(original)])
    project = Path(tool.cli(args)["project"])
    put(project/"candidate/notes/SKILL.md", skill+"Specify who has access.\n")
    put(project/"cases.json", [
        dict(id=f"p{i}", kind=kind, prompt=task, checks=["scope", "action", "accuracy", "brevity"])
        for i, (kind, task) in enumerate(TASKS)
    ])
    put(project/"evidence.json", {
        "search": [dict(where="fixture", how="local", query="synthetic", note="offline test")],
        "sources": [dict(id="s", kind="practice", who="fixture", origin="synthetic", at="test",
                         url="https://example.org/fixture", note="synthetic record only")],
        "decisions": [{"route":"core", "from":["s"], "rule":"scope", "why":"accuracy", "tests":["p6","p8"]}],
        "experiment": dict(change="Report rollout scope", focus=["p6", "p8"]),
        "gaps": ["Synthetic data only."],
    })
    trial = Path(tool.freeze(project)["trial"])
    results = json.loads((trial/"results.json").read_text("utf-8"))
    results.update(environment="Simulated records", comparison="No actual model executions")
    for row, d in zip(results["runs"], deltas, strict=True):
        if d is None:
            row.update(mode="skip", actual="No result", passed=[], note="Missing pair")
            continue
        for side, delta in (("old", -d), ("new", d)):
            data = dict(mode="isolated", actual=f"@artifacts/{row['id']}-{side}.txt",
                        passed=[j >= -delta for j in range(4)])
            put(trial/data["actual"][1:], f"Synthetic {side} {row['id']} {data['passed']}")
            if side == "old":
                row["baseline"] = data
            else:
                row.update(**data, same_conditions=True, note="Simulated pair")
    put(trial/"results.json", results)
    answer = tool.finish(project)
    assert answer == tool.status(project)
    assert len(answer["pairs"]) == sum(d is not None for d in deltas)
    for item in answer["pairs"]:
        assert item["gain"] - item["loss"] == deltas[int(item["id"][1:])]
    return answer["state"], answer.get("verdict", {}).get("decision")


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]/"skills/skill-rsi"
    spec = importlib.util.spec_from_file_location("trial_runner", folder/"scripts/fusion.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with tempfile.TemporaryDirectory() as directory:
        results = {k: replay(module, Path(directory)/k, ds) for k, ds in SCENARIOS.items()}
    print(json.dumps({"version": module.VERSION, "synthetic": True, "scenarios": results}, indent=2))
