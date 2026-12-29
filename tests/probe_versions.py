"""Run the same isolated, synthetic probes against a local Skill Fusion checkout. No web, no LLM."""
import json
from pathlib import Path
import sys
import tempfile

src=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(src/"scripts"))
import fusion as f
import scout


def create(tmp, name, words=False):
    args=["start","--name",name,"--topic","sample PRIVATE-42 internal work","--root",str(tmp)]
    p=Path(f.cli(args+(["--keywords","public term"] if words else []))["project"])
    return p


def exercise(tmp,case):
    p=create(tmp,case)
    skill=p/"candidate"/case
    f.write(skill/"SKILL.md",f"---\nname: {case}\ndescription: Verify the status of a booking.\n---\nUse the signed receipt.\n")
    if case=="nested":
        f.write(skill/"references/old/SKILL.md","A copy that should not ship.\n")
        try:
            f.read_candidate(skill,case)
        except ValueError:
            return "blocked"
        return "allowed"
    checks=[dict(id=x,kind=x,prompt="WHAT "+x,checks=["CHECK "+x]) for x in ("normal","edge","negative")]
    if case=="static-core":
        checks.append(dict(id="extra",kind="edge",prompt="core path",checks=["recompute"]))
    f.write(p/"cases.json",checks)
    f.write(p/"evidence.json",dict(search=[dict(where="fixture",how="local",query="example",note="synthetic")],
      sources=[dict(id="demo",who="example",origin="example",kind="practice",url="https://example.org/fixture",
                    at="test",note="synthetic for unit tests")],gaps=[],
      decisions=[dict(route="core",rule="check receipt",why="example",**{"from":["demo"]},
                      tests=["extra" if case=="static-core" else "normal"])]))
    t=Path(f.freeze(p)["trial"])
    v=f.load(t/"results.json")
    v.update(environment="synthetic example",comparison="synthetic, same environment")
    for r in v["runs"]:
        k=r["id"]
        f.write(t/("artifacts/"+k+".txt"),"observed result for "+k)
        mode="review" if k=="extra" or (k=="negative" and case=="static-negative") else "session"
        r.update(mode=mode,actual="@artifacts/"+k+".txt",passed=[True],note="synthetic")
        if case=="hollow":
            r.update(actual="OK")
        if k=="normal" and case in {"copied","control","unmatched"}:
            f.write(t/"artifacts/base.txt","observed result for normal" if case=="copied" else "other outcome")
            r.update(mode="isolated",same_conditions=(case!="unmatched"),
                     baseline=dict(mode="isolated",actual="@artifacts/base.txt",passed=[False]))
    f.write(t/"results.json",v)
    out=f.finish(p)
    return dict(state=out["state"],pairs=out["pairs"])


with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    out={"version":f.VERSION}
    for word in (True,False):
        p=create(root,"public-words" if word else "no-words",word)
        plan=(p/"search.md").read_text("utf-8")
        out["raw_topic_in_plan_"+str(word)]="PRIVATE-42" in plan
    for k in ("nested","copied","hollow","static-negative","static-core","unmatched","control"):
        try:
            out[k]=exercise(root,k)
        except ValueError as e:
            out[k]=dict(blocked=str(e))
    print(json.dumps(out,indent=2,ensure_ascii=False))
