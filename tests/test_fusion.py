"""Local regression suite. All tests use scratch folders and synthetic evidence, never a model call."""
import json, os, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import hashlib
from datetime import date, timedelta

SKILL = Path(os.environ.get('FUSION_TEST_DIR',str(Path(__file__).resolve().parents[1] / "skills" / "skill-rsi"))).resolve()
sys.path.insert(0, str(SKILL/"scripts"))
import fusion as f
import scout as s

def read(p): return json.loads(p.read_text("utf8"))
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,indent=1),encoding="utf8")

class Commands(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="sf command ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pkg = self.root / "chart"
        self.pkg.mkdir()
        self.entry = self.pkg / "SKILL.md"
        write(self.entry, '---\nname: chart\ndescription: Test a chart\n---\n# Chart\nCheck axis units.\n')

    def snapshot(self):
        return {p.relative_to(self.root): (p.read_bytes(), p.stat().st_mtime_ns) if p.is_file() else None
                for p in self.root.rglob("*")}

    def working_dir(self):
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)

    def test_locate_direct_path_and_entry(self):
        self.working_dir()
        self.assertEqual(f.cli(["locate", "--skill", "chart"]), {"skills": [str(self.pkg.resolve())]})
        self.assertEqual(f.cli(["locate", "--skill", str(self.entry)]), f.locate_skills(["./chart"]))

    def test_locate_shared_and_installed_name(self):
        self.working_dir()
        write(self.root / ".agents/skills/summary/SKILL.md", self.entry.read_text().replace("chart", "summary"))
        external = self.root / "other/skills"
        write(external / "note/SKILL.md", self.entry.read_text().replace("chart", "note"))
        with patch.object(f, "__file__", str(external / "skill-rsi/scripts/fusion.py")):
            v = f.cli(["locate", "--skill", "summary", "note"])
            self.assertEqual([Path(p).name for p in v["skills"]], ["summary", "note"])
            self.assertEqual(f.cli(["check", "--skill", "note"])["packaging"], "pass")
            with self.assertRaises(ValueError):
                f.cli(["check", "--skill", "./note"])

    def test_locate_detects_collisions(self):
        self.working_dir()
        write(self.root / ".agents/skills/chart/SKILL.md", self.entry.read_bytes().decode())
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "ambiguous skill"):
            f.cli(["check", "--skill", "chart"])
        self.assertEqual(f.cli(["check", "--skill", "./chart"])["skill"], "chart")
        self.assertEqual(before, self.snapshot())

    def test_locate_repeated_source(self):
        with self.assertRaisesRegex(ValueError, "same skill"):
            f.cli(["locate", "--skill", str(self.pkg), str(self.entry)])

    def test_project_choice_never_guesses(self):
        self.working_dir()
        self.assertEqual(f.cli(["status"])["action"], "locate")
        args = ["start", "--name", "chart", "--topic", "chart notes"]
        first = f.cli(args)
        self.assertEqual(f.cli(["status"]), first)
        self.assertEqual(f.cli(["status", "--project", "chart"]), first)
        second = f.cli(args + ["--refresh"])
        before = self.snapshot()
        for args in (["status"], ["status", "--project", "chart"]):
            result = f.cli(args)
            self.assertEqual(result["action"], "choose")
            self.assertEqual(len(result["projects"]), 2)
        self.assertEqual(f.cli(["status", "--project", "chart-r2"]), second)
        self.assertEqual(f.cli(["status", "--project", "missing"])["action"], "locate")
        self.assertEqual(f.cli(["status", "--project", first["project"]]), first)
        self.assertEqual(self.snapshot(), before)

    def test_no_auto_selection_with_unreadable_sibling(self):
        self.working_dir()
        f.cli(["start", "--name", "notes", "--topic", "brief"])
        write(self.root / "outputs/Skill-RSI/runs/other/brief.json", "{")
        self.assertEqual(f.cli(["status"])["action"], "choose")
        self.assertEqual(f.cli(["status", "--project", "notes"])["name"], "notes")

    def test_transient_windows_lock(self):
        src = self.root / "staging"
        src.mkdir()
        dst = self.root / "final"
        rename = Path.rename
        seen = []
        def busy(p, target):
            seen.append(target)
            if len(seen) == 1:
                error = PermissionError("held briefly")
                error.winerror = 32
                raise error
            return rename(p, target)
        with patch.object(Path, "rename", busy), patch.object(f.time, "sleep"):
            f.commit_trial(src, dst)
        self.assertEqual(seen, [dst, dst])
        self.assertTrue(dst.is_dir())

    def test_trial_race_preserves_new_target(self):
        dst = self.root / "other"
        def race(p, target):
            target.mkdir()
            write(target / "keep", "another trial")
            error = PermissionError("locked")
            error.winerror = 5
            raise error
        with patch.object(Path, "rename", race), patch.object(f.time, "sleep"):
            with self.assertRaisesRegex(ValueError, "already exists"):
                f.commit_trial(self.pkg, dst)
        self.assertEqual((dst / "keep").read_text(), "another trial")
        self.assertTrue(self.entry.exists())

    def test_check_is_static_and_read_only(self):
        write(self.pkg / "scripts" / "unused.py",
              'raise RuntimeError("the checker must never execute this file")\n')
        before = self.snapshot()
        for path in (self.pkg, self.entry):
            output = f.cli(["check", "--skill", str(path)])
            self.assertEqual(output, dict(skill="chart", files=2, packaging="pass", behavior="untested"))
        self.assertEqual(before, self.snapshot())

    def test_check_detects_broken_link_without_repair(self):
        write(self.entry, self.entry.read_text() + "[missing](references/gone.md)\n")
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "broken"):
            f.cli(["check", "--skill", str(self.pkg)])
        self.assertEqual(before, self.snapshot())

    def test_check_rejects_arbitrary_text_file(self):
        other = self.pkg / "other.txt"
        write(other, "arbitrary text")
        with self.assertRaisesRegex(ValueError, "folder"):
            f.cli(["check", "--skill", str(other)])

    def test_check_rejects_bad_python(self):
        write(self.pkg / "scripts" / "fail.py", "def missing(:\n")
        with self.assertRaises(SyntaxError):
            f.cli(["check", "--skill", str(self.pkg)])

    def test_projects_preserve_multiple_revisions(self):
        args = ["start", "--root", str(self.root), "--name", "note", "--topic", "private topic"]
        p = f.cli(args)
        r = f.cli(args + ["--refresh"])
        before = self.snapshot()
        data = f.cli(["projects", "--root", str(self.root)])
        self.assertEqual([x["project"] for x in data["projects"]], [p["project"], r["project"]])
        self.assertNotIn("private topic", json.dumps(data))
        self.assertEqual(f.cli(["status", "--project", r["project"]]), r)
        self.assertEqual(before, self.snapshot())

    def test_projects_ignore_unrelated_and_flag_corrupt(self):
        write(self.root / "broken" / "brief.json", "{")
        good = f.cli(["start", "--root", str(self.root), "--name", "ok", "--topic", "public"])
        data = f.cli(["projects", "--root", str(self.root)])
        self.assertEqual([x["project"] for x in data["projects"]], [good["project"]])
        self.assertEqual(data["skipped"], [str(self.root / "broken")])

    def test_projects_scan_old_workspaces_without_creating_directories(self):
        here = Path.cwd()
        self.addCleanup(os.chdir, here)
        os.chdir(self.root)
        before = self.snapshot()
        self.assertEqual(f.cli(["projects"]), dict(projects=[], skipped=[]))
        self.assertEqual(before, self.snapshot())
        for family in ("Skill-RSI", "Skill-Fusion", "Skill-Factory", "Skill-Foundry"):
            f.cli(["start", "--root", str(Path("outputs") / family / "runs"),
                   "--name", "demo", "--topic", "test"])
        rows = f.cli(["projects"])["projects"]
        self.assertEqual(len(rows), 4)
        self.assertEqual(len({row["project"] for row in rows}), 4)

    def test_pre_rename_project_resumes_without_moving(self):
        self.working_dir()
        args = ["start", "--name", "notes", "--topic", "release notes"]
        first = f.cli(args + ["--root", "outputs/Skill-Fusion/runs"])
        before = self.snapshot()
        self.assertEqual(f.cli(["status", "--project", "notes"]), first)
        self.assertEqual(self.snapshot(), before)
        current = f.cli(args)
        self.assertEqual(Path(current["project"]).parent, self.root / "outputs/Skill-RSI/runs")
        self.assertEqual(f.cli(["status", "--project", "notes"])["action"], "choose")
        self.assertEqual(f.cli(["status", "--project", first["project"]]), first)


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix="技能 工具 ")
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.name="make-sample"
        self.args=["start","--name",self.name,"--topic",'题目 "A" $HOME & 字符', "--root",str(self.root)]
        result=f.cli(self.args)
        self.p=p=Path(result["project"])
        self.c=p/"candidate"/self.name
        self.t=p/"trials/t0001"
        self.b=read(p/"brief.json")
        self.today=date.fromisoformat(self.b["started"][:10])
        self.src=[dict(id="s1",who="团队甲",origin="o1",kind="practice",url="https://example.org/run",
                  at="实验 1",note="演示记录",date=self.today.isoformat(),event="发布"),
                  dict(id="s2",who="维护者",origin="o1",kind="skill",url="https://example.org/a",at="规则",note="同一来源"),
                  dict(id="s3",who="乙",origin="o2",kind="spec",url="https://example.org/other",at="规范",note="边界")]
        self.ev=dict(search=[dict(where="人工测试",how="local",query="公开模拟",note="测试")],sources=self.src,
                decisions=[{"route":"core","from":["s1"],"rule":"使用证据","why":"正确","tests":["normal"]},
                           {"route":"drop","from":["s2"],"rule":"多余","why":"重复"}],gaps=[])
        self.cases=[dict(id=k,kind=k,prompt=k+" request",checks=[k+" should work"]) for k in ["normal","edge","negative"]]
        self.doc='---\nname: make-sample\ndescription: "测试用例，只做一件事。"\n---\n核实来源。[参考](references/use.md)\n'
    def setup_files(self):
        write(self.p/"evidence.json",self.ev); write(self.p/"cases.json",self.cases)
        write(self.c/"SKILL.md",self.doc); write(self.c/"references/use.md","参考内容")
        write(self.c/"scripts/small.py",'print(1)\n')
        write(self.p/"unshared.md","local project notes")
    def run_stage(self,key):
        return f.cli([key,"--project",str(self.p)])
    def prepare(self):
        self.setup_files()
        # Each synthetic fixture needs a clean round, including explicit re-tests.
        if f.current(self.p):
            r=f.cli(["freeze","--project",str(self.p),"--retest"])
        else:
            r=self.run_stage("freeze")
        t=Path(r["trial"])
        z=read(t/"results.json")
        z.update(environment="synthetic",comparison="workflow testing only")
        for row in z["runs"]:
            name = row["id"] + ".txt"
            write(t/"artifacts"/name, "synthetic example for "+row["id"])
            row.update(mode="session",actual="@artifacts/"+name,passed=[True],note="tested")
        write(t/"results.json",z)
        return z
    def expect_error(self,stage="freeze"):
        with self.assertRaises((ValueError,OSError,KeyError,SyntaxError)): self.run_stage(stage)
    def test_resume_and_refresh(self):
        self.assertEqual(f.cli(self.args)["action"],"research")
        self.setup_files()
        x=f.cli(self.args)
        self.assertEqual(x["action"],"freeze")
        self.assertEqual(x["started"],self.b["started"])
        y=f.cli(self.args+["--refresh"])
        self.assertEqual(y["action"],"research")
        self.assertEqual(y["previous"],self.name)
        self.assertNotEqual(x["project"],y["project"])
        self.assertEqual(read(self.p/"evidence.json"),self.ev)
        self.assertEqual(f.cli(self.args)["project"],y["project"])
    def test_auto_refresh_only_on_completed(self):
        self.setup_files()
        self.assertEqual(f.cli(self.args+["--target","new engine"])["action"],"freeze")
        self.prepare();old=self.run_stage("finish")
        self.assertEqual(old["project"],f.cli(self.args)["project"])
        new=f.cli(self.args+["--target","new engine"])
        self.assertEqual(new["refresh_reason"],"target changed")
        self.assertEqual(new["prior_trial"],"t0001")
        self.assertEqual(new["action"],"research")
        self.p=Path(new["project"]);self.c=self.p/"candidate"/self.name
        self.prepare()
        v=self.run_stage("finish")
        self.assertTrue(Path(old["report"]).is_file())
        self.assertIn("题面、检查条件和登记输入与上轮一致的题号为 normal, edge, negative",Path(v["report"]).read_text("utf-8"))
    def test_new_date(self):
        self.prepare()
        z=self.run_stage("finish")
        with patch.object(f,"now",return_value="2099-01-01T08:00:00+00:00"):
            self.assertEqual(z["trial"],self.run_stage("status")["trial"])
            new=f.cli(self.args)
            self.assertEqual(new["refresh_reason"],"new date")
            self.assertNotEqual(z["project"],new["project"])
    def test_no_raw_prompts_in_report(self):
        self.cases[0]["prompt"]="Synthetic transcript: hidden-em@example.invalid"
        self.cases[0]["title"]="匿名样本"
        self.prepare()
        report=Path(self.run_stage("finish")["report"]).read_text("utf8")
        self.assertNotIn("hidden-em",report);self.assertIn("匿名样本",report)
    def test_scope_conflict(self):
        with self.assertRaises(ValueError): f.cli(self.args+["--days","9"])
        with self.assertRaises(ValueError): f.cli(self.args+["--days","0"])
    def test_topic_as_data_and_bom(self):
        src=self.root/"方向.txt"
        src.write_text("双语 'abc' $null\n第二行",encoding="utf-8-sig")
        y=f.cli(["start","--root",str(self.root),"--topic-file",str(src),"--name","second"])
        self.assertEqual(read(Path(y["project"])/"brief.json")["topic"],src.read_text(encoding="utf-8-sig"))
    def test_no_escape(self):
        for arg in ("../also","../../z","ok/..","con","COM1","x"*65,"a--b","ABC",r"..\x",""):
            with self.assertRaises(ValueError): f.check_name(arg)
        for arg in ("../q","/q","../a/b",r"..\2","c:/a","aux.md","a//b","a/../h","x:y"):
            with self.assertRaises(ValueError): f.inside(self.root,arg)
    def test_boundary_dates(self):
        self.src[1].update(date=(self.today-timedelta(days=13)).isoformat(),event="提交")
        self.src[2].update(date=(self.today-timedelta(days=14)).isoformat(),event="发布")
        self.setup_files();v=self.run_stage("freeze")
        self.assertEqual(v["origins"],2)
        self.assertEqual(v["recent"],["s1","s2"])
    def test_future_date(self):
        self.src[1].update(date=(self.today+timedelta(days=3)).isoformat(),event="发布")
        self.setup_files(); self.expect_error()
    def test_duplicate_x_urls(self):
        self.src[0]["url"]="https://x.com/who/status/12345?s=1"
        self.src[1]["url"]="https://twitter.com/a/status/12345?utm_campaign=demo"
        self.setup_files();self.expect_error()
    def test_no_token_in_link(self):
        for token in ("token","xsec_token","api_key","Signature"):
            self.src[0]["url"]="https://example.org/p?"+token+"=redacted"
            self.setup_files();self.expect_error()
    def test_lead_cannot_justify_default(self):
        self.src[0]["kind"]="lead";self.setup_files();self.expect_error()
    def test_invalid_refs(self):
        for key in ("from","tests"):
            old=self.ev["decisions"][0][key]
            self.ev["decisions"][0][key]=["missing"];self.setup_files();self.expect_error()
            self.ev["decisions"][0][key]=old
    def test_missing_case_type(self):
        self.cases=self.cases[:-1];self.setup_files();self.expect_error()
    def test_duplicate_case(self):
        self.cases.append(self.cases[0]);self.setup_files();self.expect_error()
    def test_json_duplicate_key(self):
        self.setup_files();write(self.p/"cases.json",'[{"id":1,"id":2}]');self.expect_error()
    def test_schema_and_links(self):
        for what in ("make-sample","references/use.md","description:"):
            self.setup_files();write(self.c/"SKILL.md",self.doc.replace(what,"missing"))
            self.expect_error()
    def test_syntax_error(self):
        self.setup_files();write(self.c/"scripts/small.py","if abc:\n");self.expect_error()
    def test_no_private_bundling(self):
        for what in (".env","runtime.json","notes.txt","assets/file.key","assets/a.pem","assets/file.zip","assets/.git/config"):
            self.setup_files();write(self.c/what,"local");self.expect_error()
            (self.c/what).unlink()
            if (self.c/what).parent.name==".git": (self.c/what).parent.rmdir()
    def test_secret(self):
        self.setup_files();write(self.c/"references/use.md","ghp_"+"A"*31);self.expect_error()
    def test_hardlink(self):
        self.setup_files();(self.c/"assets").mkdir()
        try: os.link(self.p/"unshared.md",self.c/"assets/link")
        except OSError as e: self.skipTest(str(e))
        self.expect_error()
    def test_unchanged_freeze_keeps_pending_results(self):
        self.setup_files()
        first = self.run_stage("freeze")
        r = read(self.t / "results.json")
        write(self.t / "artifacts/first.txt", "real output")
        r["runs"][0].update(mode="session", actual="@artifacts/first.txt", passed=[True], note="ran")
        write(self.t / "results.json", r)
        again = self.run_stage("freeze")
        self.assertFalse(first["reused"])
        self.assertTrue(again["reused"])
        self.assertEqual(first["trial"], again["trial"])
        self.assertEqual(again["progress"], dict(total=3, recorded=1, executed=1, pending=["edge", "negative"]))
        self.assertEqual(read(self.t / "results.json"), r)
        self.assertEqual(len(list((self.p / "trials").iterdir())), 1)

    def test_incomplete_or_static_run_not_counted_as_executed(self):
        r = self.prepare()
        r["runs"][0].update(note="")
        r["runs"][1].update(mode="review")
        r["runs"][2].update(mode="skip", actual="unavailable", passed=[])
        write(self.t / "results.json", r)
        self.assertEqual(self.run_stage("status")["progress"],
                         dict(total=3, recorded=2, executed=0, pending=["normal"]))

    def test_sealed_freeze_reuse_and_explicit_retest(self):
        self.prepare()
        sealed = self.run_stage("finish")
        before = (self.t / "receipt.json").read_bytes()
        again = self.run_stage("freeze")
        self.assertEqual(again["trial"], sealed["trial"])
        self.assertEqual(again["action"], "deliver")
        self.assertTrue(again["reused"])
        other = f.cli(["freeze", "--project", str(self.p), "--retest"])
        self.assertFalse(other["reused"])
        self.assertNotEqual(again["trial"], other["trial"])
        self.assertEqual((self.t / "receipt.json").read_bytes(), before)

    def test_new_inputs_need_new_snapshot(self):
        self.prepare()
        write(self.c / "references/use.md", "updated")
        result = self.run_stage("freeze")
        self.assertFalse(result["reused"])
        self.assertEqual(Path(result["trial"]).name, "t0002")

    def test_reuse_never_accepts_changed_snapshot(self):
        self.prepare()
        write(self.t / "snapshot" / self.name / "SKILL.md", self.doc + "changed")
        self.expect_error()
        self.assertEqual(len(list((self.p / "trials").iterdir())), 1)

    def test_trial_changes(self):
        for what in (self.c/"references/use.md",self.t/"snapshot"/self.name/"SKILL.md",
                     self.p/"cases.json",self.p/"evidence.json"):
            self.prepare()
            if what==self.p/"cases.json": self.cases[0]["checks"][0]="new"; write(what,self.cases)
            elif what==self.p/"evidence.json":self.ev["gaps"]=["change"];write(what,self.ev)
            elif "snapshot" in str(what):write(f.current(self.p)/"snapshot"/self.name/"SKILL.md",self.doc+"extra")
            else:write(what,"edited")
            self.expect_error("finish")
    def test_skip(self):
        v=self.prepare();v["runs"][1].update(mode="skip",passed=[],actual="no inputs")
        write(self.t/"results.json",v);x=self.run_stage("finish")
        self.assertEqual(x["state"],"draft"); self.assertIn("draft",x["zip"])
    def test_review_is_not_execution(self):
        v=self.prepare();v["runs"][0]["mode"]="review"
        write(self.t/"results.json",v);x=self.run_stage("finish")
        self.assertFalse(x["practiced"]);self.assertEqual(x["state"],"draft")
    def test_failure_does_not_ship(self):
        v=self.prepare();v["runs"][0]["passed"]=[False];write(self.t/"results.json",v)
        x=self.run_stage("finish");self.assertEqual(x["action"],"repair")
        self.assertFalse(list(self.t.glob("*.zip")))
        self.prepare();y=self.run_stage("finish")
        self.assertEqual(y["state"],"tested");self.assertNotEqual(x["trial"],y["trial"])
        self.assertTrue(Path(x["report"]).is_file())
    def test_bad_pass_and_skip(self):
        v=self.prepare()
        for mode,val in (("session",[]),("unknown",[True]),("session",["yes"]),("session",[1]),("skip",[True])):
            v["runs"][0].update(mode=mode,passed=val);write(self.t/"results.json",v);self.expect_error("finish")
    def test_missing_or_escaped_artifact(self):
        v=self.prepare()
        for ref in ("@artifacts/does-not-exist.txt","@artifacts/../results.json","@results.json","@../not-here.txt"):
            v["runs"][0]["actual"]=ref;write(self.t/"results.json",v);self.expect_error("finish")
    def test_receipt_checks_artifacts(self):
        v=self.prepare(); v["runs"][0]["actual"]="@artifacts/case1.md";a=self.t/"artifacts/case1.md"
        write(a,"one");write(self.t/"results.json",v);self.run_stage("finish")
        write(a,"two");self.expect_error("status")
    def test_compare_pair(self):
        v=self.prepare()
        write(self.t/"artifacts/old.txt", "another answer")
        v["runs"][0].update(mode="isolated",same_conditions=True,
            baseline=dict(mode="isolated",actual="@artifacts/old.txt",passed=[False]))
        write(self.t/"results.json",v);r=self.run_stage("finish")
        self.assertEqual(r["pairs"],[dict(id="normal",gain=1,loss=0,checks=1)])
    def test_packaging(self):
        self.prepare();x=self.run_stage("finish")
        self.assertEqual(x["state"],"tested");self.assertEqual(x["pairs"],[])
        with zipfile.ZipFile(x["zip"]) as z:
            self.assertEqual(set(z.namelist()),{self.name+"/"+s for s in ("SKILL.md","scripts/small.py","references/use.md")})
            self.assertEqual(z.read(self.name+"/SKILL.md"),(self.c/"SKILL.md").read_bytes())
        self.assertEqual(x,self.run_stage("finish"));self.prepare()
        y=self.run_stage("finish");self.assertEqual(x["sha256"],y["sha256"])
    def test_tampered_zip(self):
        self.prepare();x=self.run_stage("finish");write(Path(x["zip"]),"other"); self.expect_error("status")

    def test_input_hash(self):
        file=self.p/"input"/"一.txt";write(file,"one")
        self.cases[0]["files"]=["input/一.txt"];self.prepare()
        self.assertTrue((self.t/"artifacts").is_dir())
        write(file,"two")
        self.expect_error("finish");self.assertEqual(self.run_stage("status")["action"],"freeze")
    def test_bad_input_path(self):
        for ref in ["../outside.dat","trials/abc","candidate/make-sample/SKILL.md","missing"]:
            self.cases[0]["files"]=[ref];self.setup_files();self.expect_error()
    def test_reference_decision_needs_file(self):
        self.ev["decisions"][0]["route"]="script";self.setup_files()
        (self.c/"scripts/small.py").unlink();self.expect_error()
    def test_local_only_is_draft(self):
        self.src[0].update(kind="local",url=None);self.prepare()
        self.assertEqual(self.run_stage("finish")["state"],"draft")
    def test_moved(self):
        self.prepare();self.run_stage("finish")
        new=self.root/"new";self.p.rename(new);self.p=new
        self.assertTrue(Path(self.run_stage("status")["zip"]).is_file())
    def test_real_link(self):
        r=self.prepare();r["runs"][0]["actual"]="@artifacts/回答 1.md"
        write(self.t/"artifacts/回答 1.md","可核对")
        write(self.t/"results.json",r)
        final=self.run_stage("finish")
        self.assertIn("artifacts/%E5%9B%9E%E7%AD%94%201.md",Path(final["report"]).read_text("utf8"))
    def test_real_skill_is_valid(self):
        files=f.read_candidate(SKILL,"skill-rsi")
        self.assertIn("SKILL.md",files);self.assertIn("scripts/scout.py",files)

    def test_no_raw_topic_in_public_plan(self):
        self.assertNotIn(self.b["topic"], (self.p/"search.md").read_text("utf8"))
        plan=f.plan(dict(self.b, keywords="release notes | 版本公告"))
        self.assertNotIn(self.b["topic"],plan)
        self.assertIn("版本公告",plan)
        self.assertIn("release notes",plan)

    def test_no_local_path_in_public_terms(self):
        for x in (r"C:\Private\Work", "/tmp/sample", "someone@example.invalid", "https://example.org/q",
                  "A\nB", "x"*161, "a|b|c"):
            with self.subTest(x=x), self.assertRaises(ValueError):
                f.plan(dict(self.b, keywords=x))
        self.assertFalse((self.root/"bad-words").exists())
        with self.assertRaises(ValueError):
            f.cli(["start","--topic","secret","--root",str(self.root),"--name","bad-words","--keywords","/private"])
        self.assertFalse((self.root/"bad-words").exists())

    def test_same_x_article_and_xhs_paths(self):
        for a,b in (("https://x.com/a/article/123","https://twitter.com/a/status/123"),
                    ("https://www.xiaohongshu.com/search_result/"+"a"*24,
                     "https://xiaohongshu.com/explore/"+"a"*24)):
            self.assertEqual(f.label_url(a),f.label_url(b))

    def test_nested_skill_not_bundled(self):
        self.setup_files()
        write(self.c/"references/archive/sKiLl.md",self.doc)
        self.expect_error()

    def test_yaml_without_optional_dependency(self):
        self.setup_files()
        with patch.dict(sys.modules, {"yaml":None}):
            for bad in ('"oops','"foo: bar','false','|','yes','[wrong]','[1,2]','>'):
                write(self.c/"SKILL.md", self.doc.replace('"测试用例，只做一件事。"',bad))
                self.expect_error()
            write(self.c/"SKILL.md", self.doc.replace('"测试用例，只做一件事。"', '"valid: value"'))
            self.run_stage("freeze")

    def test_packet_only_input_and_task(self):
        self.cases[0].update(files=["inputs/资料 a.txt"],title="DO NOT LEAK",checks=["hidden answer"])
        write(self.p/"inputs/资料 a.txt","匿名原始材料")
        write(self.p/"inputs/extra.txt","unrelated")
        self.prepare()
        args=["packet","--case","normal","--project",str(self.p)]
        got=f.cli(args)
        self.assertEqual(got,f.cli(args))
        with zipfile.ZipFile(got["packet"]) as z:
            self.assertEqual(sorted(z.namelist()),["task/TASK.txt","task/inputs/资料 a.txt"])
            self.assertEqual(z.read("task/TASK.txt"),b"normal request")
            self.assertEqual(z.read("task/inputs/资料 a.txt").decode(),"匿名原始材料")
        write(self.p/"inputs/资料 a.txt","changed")
        with self.assertRaises(ValueError): f.cli(args)

    def test_packet_avoids_non_input_paths(self):
        self.cases[0]["files"]=["unshared.md"]
        self.prepare()
        with self.assertRaises(ValueError): f.packet(self.p,"normal")
        with self.assertRaises(ValueError): f.packet(self.p,"../other")

    def test_export_keeps_existing_file(self):
        self.prepare()
        target=Path(f.packet(self.p,"normal")["packet"])
        target.write_bytes(b"custom")
        with self.assertRaises(ValueError): f.packet(self.p,"normal")
        self.assertEqual(target.read_bytes(),b"custom")

    def finish_result(self,v):
        write(self.t/"results.json",v)
        return self.run_stage("finish")

    def isolated_results(self):
        v=self.prepare()
        write(self.t/"artifacts/old.txt","a different outcome")
        v["runs"][0].update(mode="isolated",same_conditions=True,
            baseline=dict(mode="isolated",actual="@artifacts/old.txt",passed=[False]))
        return v

    def test_same_file_session_score_conflict(self):
        v = self.prepare()
        v["runs"][0]["baseline"] = dict(mode="session", actual="@artifacts/normal.txt", passed=[False])
        result = self.finish_result(v)
        self.assertEqual(result["state"], "revise")
        self.assertNotIn("zip", result)
        self.assertIn("判分冲突", result["failures"][0])

    def test_mixed_mode_copied_score_conflict(self):
        v = self.prepare()
        write(self.t / "artifacts/copy.txt", (self.t / "artifacts/normal.txt").read_text())
        v["runs"][0]["baseline"] = dict(mode="isolated", actual="@artifacts/copy.txt", passed=[False])
        self.assertEqual(self.finish_result(v)["action"], "repair")

    def test_sealed_legacy_conflict_read_only(self):
        v = self.prepare()
        v["runs"][0]["baseline"] = dict(mode="session", actual="@artifacts/normal.txt", passed=[False])
        with patch.object(f, "score_conflict", return_value=False):
            old = self.finish_result(v)
        self.assertEqual(old["state"], "tested")
        before = {p: p.read_bytes() for p in self.t.rglob("*") if p.is_file()}
        out = self.run_stage("status")
        self.assertEqual(out["action"], "repair")
        self.assertNotIn("zip", out)
        self.assertNotIn("sha256", out)
        self.assertEqual(before, {p: p.read_bytes() for p in self.t.rglob("*") if p.is_file()})

    def test_conflict_from_copied_artifacts(self):
        v=self.isolated_results()
        write(self.t/"artifacts/old.txt",(self.t/"artifacts/normal.txt").read_text("utf8"))
        r=self.finish_result(v)
        self.assertEqual((r["state"],r["pairs"]),("revise",[]))
        self.assertNotIn("zip",r)

    def test_pair_equal_scores_and_same_result(self):
        v=self.isolated_results()
        v["runs"][0]["baseline"].update(actual="@artifacts/normal.txt",passed=[True])
        r=self.finish_result(v)
        self.assertEqual(r["pairs"],[])
        self.assertEqual(r["state"],"tested")
        self.assertIn("产物相同",r["unpaired"][0])

    def test_loss_is_reported_not_averaged_away(self):
        v=self.isolated_results()
        v["runs"][0]["baseline"]["passed"]=[True]
        v["runs"][0]["passed"]=[False]
        r=self.finish_result(v)
        self.assertEqual((r["pairs"][0]["loss"],r["state"]),(1,"revise"))

    def test_different_conditions_not_a_pair(self):
        for flag in (False,None,1,"true"):
            v=self.isolated_results()
            v["runs"][0]["same_conditions"]=flag
            self.assertEqual(self.finish_result(v)["pairs"],[])

    def test_legacy_inline_pair_not_evidence(self):
        v=self.isolated_results()
        v["runs"][0].update(actual="OK",baseline=dict(mode="isolated",actual="text",passed=[False]))
        r=self.finish_result(v)
        self.assertEqual((r["state"],r["pairs"]),("draft",[]))

    def test_static_neighbor_is_not_execution(self):
        v=self.prepare()
        v["runs"][2]["mode"]="review"
        r=self.finish_result(v)
        self.assertFalse(r["practiced"])
        self.assertEqual(r["unverified"],["negative"])
        self.assertEqual(r["state"],"draft")

    def test_script_cannot_prove_core(self):
        self.cases.append(dict(self.cases[1],id="only-code"))
        self.ev["decisions"][0]["tests"]=["only-code"]
        v=self.prepare()
        v["runs"][-1]["mode"]="script"
        r=self.finish_result(v)
        self.assertTrue(r["practiced"])
        self.assertEqual(r["uncovered"],[1])
        self.assertEqual(r["state"],"draft")

    def test_explicit_call_not_trigger_test(self):
        v=self.prepare()
        v["runs"][0]["selection"]="explicit"
        r=self.finish_result(v)
        self.assertEqual(r["selection"],{})
        self.assertIn("未测隐式触发",Path(r["report"]).read_text("utf8"))

    def test_routing_needs_trace(self):
        v=self.prepare()
        v["runs"][0].update(selection="auto")
        write(self.t/"results.json",v)
        self.expect_error("finish")
        v["runs"][0]["trace"]="@artifacts/absent"
        write(self.t/"results.json",v)
        self.expect_error("finish")

    def test_unwanted_selection_fails(self):
        v=self.prepare()
        v["runs"][2].update(selection="auto",trace="@artifacts/trace.txt")
        write(self.t/"artifacts/trace.txt","automatic selection")
        self.assertEqual(self.finish_result(v)["state"],"revise")

    def test_expected_selection_and_trace_integrity(self):
        v=self.prepare()
        v["runs"][0].update(selection="auto",trace="@artifacts/trace.txt")
        v["runs"][2].update(selection="bypass",trace="@artifacts/negative-route.txt")
        write(self.t/"artifacts/trace.txt","automatic selection")
        write(self.t/"artifacts/negative-route.txt","no selection")
        r=self.finish_result(v)
        self.assertEqual(r["selection"],dict(normal="auto",negative="bypass"))
        self.assertEqual(r["state"],"tested")
        write(self.t/"artifacts/trace.txt","edited")
        self.expect_error("status")

    def test_retained_recent_separate_from_seen(self):
        self.src[2].update(date=self.today.isoformat(),event="published")
        self.setup_files()
        r=self.run_stage("freeze")
        self.assertEqual(r["recent"],["s1","s3"])
        self.assertEqual(r["retained_recent"],["s1"])
        self.assertEqual(r["retained_origins"],1)


class UpgradeDecision(unittest.TestCase):
    """Synthetic record fixtures only. No statements about model quality."""
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="upgrade 比较 ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.original = self.root / "original/receipts"
        self.doc = "---\nname: receipts\ndescription: Check receipts.\n---\nVerify dates.\n"
        write(self.original/"SKILL.md", self.doc)
        write(self.original/"references/old.txt", "private baseline")
        self.args = ["start", "--topic", "Check amounts", "--root", str(self.root/"runs"),
                     "--name", "receipts", "--baseline", str(self.original)]
        self.first = f.cli(self.args)
        self.change = "Correct local tax amounts"
        self.setup_round(self.first)

    def setup_round(self, info):
        self.p = Path(info["project"])
        self.c = self.p/"candidate/receipts"
        write(self.c/"SKILL.md", self.doc + "Check tax.\n")
        self.ev = dict(search=[dict(where="local", how="local", query="fixture", note="test")],
                       sources=[dict(id="src", kind="practice", origin="fixture", who="test", at="test",
                                     url="https://example.org/test", note="synthetic")],
                       decisions=[{"route":"core", "from":["src"], "rule":"tax", "why":"fix", "tests":["tax"]}],
                       gaps=[], experiment=dict(change=self.change, focus=["tax"]))
        self.cases = [dict(id=k, kind=kind, prompt="request "+k, checks=["amount correct", "no side effects"])
                      for k,kind in (("dates","normal"), ("tax","edge"), ("skip","negative"), ("new","transfer"))]

    def freeze(self, again=False):
        write(self.p/"cases.json", self.cases)
        write(self.p/"evidence.json", self.ev)
        trial = f.freeze(self.p, retest=again)
        self.t = Path(trial["trial"])
        self.v = read(self.t/"results.json")
        self.v.update(environment="fixture", comparison="synthetic, no agents")
        self.rows = {}
        for row in self.v["runs"]:
            k = row["id"]
            self.rows[k] = row
            for side in ("old", "new"):
                path = "artifacts/"+k+"-"+side+".txt"
                write(self.t/path, "test "+k+" "+side)
                data = dict(mode="isolated", actual="@"+path, passed=[True, True])
                if side == "old":
                    data["passed"][0] = k not in ("tax", "new")
                    row["baseline"] = data
                else:
                    row.update(**data, same_conditions=True, note="test fixture")
        return trial

    def outcome(self, decision="inconclusive", state="tested"):
        write(self.t/"results.json", self.v)
        r = f.finish(self.p)
        self.assertEqual(r["state"], state)
        self.assertEqual(r["verdict"]["decision"], decision)
        self.assertEqual(r, f.status(self.p))
        return r["verdict"]

    def test_pin_copy_is_private_and_separate(self):
        before = Path(self.first["baseline"])
        self.assertEqual(self.first, f.cli(self.args))
        self.assertTrue((before/"references/old.txt").is_file())
        self.assertNotIn(str(self.original), str(read(self.p/"brief.json")))
        write(self.original/"SKILL.md", self.doc+"external edit\n")
        self.assertEqual((before/"SKILL.md").read_text(), self.doc)
        with self.assertRaisesRegex(ValueError, "different baseline"):
            f.cli(self.args)
        self.freeze()
        self.outcome("prefer_candidate")
        with zipfile.ZipFile(f.status(self.p)["zip"]) as bundle:
            self.assertEqual(bundle.namelist(), ["receipts/SKILL.md"])
        self.assertIn("external edit", (self.original/"SKILL.md").read_text())

    def test_baseline_never_becomes_a_workspace(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            f.cli(self.args+["--root",str(self.original/"runs")])
        self.assertFalse((self.original/"runs").exists())

    def test_changed_baseline_cannot_pass(self):
        self.freeze()
        write(Path(self.first["baseline"])/"SKILL.md", self.doc+"tamper\n")
        for action in (f.finish, f.status, f.freeze):
            with self.assertRaisesRegex(ValueError, "baseline changed"):
                action(self.p)

    def test_invalid_plan_before_freeze(self):
        for choice in ([], ["ghost"], ["skip"], ["new"], ["tax","dates"], ["tax","tax"], "tax", [[]]):
            with self.subTest(focus=choice), self.assertRaisesRegex(ValueError, "focus"):
                self.ev["experiment"]["focus"] = choice
                self.freeze()
        self.ev.pop("experiment")
        with self.assertRaises(ValueError):
            self.freeze()
        self.assertIsNone(f.current(self.p))

    def test_goal_post_move_requires_retest(self):
        self.freeze()
        self.ev["experiment"]["focus"] = ["dates"]
        write(self.p/"evidence.json", self.ev)
        self.assertEqual(f.status(self.p)["action"], "freeze")
        with self.assertRaises(ValueError):
            f.finish(self.p)

    def test_gain_needs_a_second_distinct_task(self):
        self.freeze()
        v = self.outcome("prefer_candidate")
        self.assertEqual(v["wins"], ["tax","new"])
        self.assertEqual(v["stable"], ["dates","skip"])
        self.assertEqual(v["ties"], ["dates","skip"])
        self.assertEqual(v["fresh"], ["new"])
        report = (self.t/"REPORT.md").read_text("utf8")
        self.assertTrue(all(k in report for k in ("版本建议", self.change, "tax, new", "dates, skip")))
        self.assertEqual(f.finish(self.p)["verdict"], v)

    def test_equal_output_distinct_files_only_ties(self):
        self.freeze()
        for k, row in self.rows.items():
            row["baseline"]["passed"] = [True,True]
            write(self.t/row["baseline"]["actual"][1:], "test "+k+" new")
        v = self.outcome("keep_baseline")
        self.assertEqual(set(v["ties"]), set(self.rows))
        self.assertEqual(f.status(self.p)["pairs"], [])

    def test_identical_file_with_conflicting_grades(self):
        self.freeze()
        self.rows["tax"]["baseline"]["actual"] = self.rows["tax"]["actual"]
        self.outcome(state="revise")

    def test_only_one_fix(self):
        self.freeze()
        self.rows["new"]["baseline"]["passed"] = [True,True]
        self.assertEqual(self.outcome()["wins"], ["tax"])

    def test_only_an_unrelated_win(self):
        self.freeze()
        self.rows["tax"]["baseline"]["passed"] = [True,True]
        self.assertEqual(self.outcome()["wins"], ["new"])

    def test_no_transfer_not_a_victory(self):
        self.cases.pop()
        self.freeze()
        self.assertEqual(self.outcome()["fresh"], [])

    def test_same_input_renamed_and_rescored(self):
        self.cases[-1].update(prompt="  REQUEST    Tax  ",checks=["changed check", "units"])
        self.freeze()
        self.assertEqual(self.outcome()["fresh"], [])

    def test_attachment_renaming_does_not_count(self):
        for i in (1,3):
            path = f"inputs/{i}.txt"
            write(self.p/path, "42.00 tax")
            self.cases[i].update(prompt="check this receipt", files=[path])
        self.freeze()
        self.assertEqual(self.outcome()["fresh"], [])

    def test_different_input_material_can_transfer(self):
        for i in (1,3):
            path = f"inputs/{i}.txt"
            write(self.p/path, f"{i}.00 tax")
            self.cases[i].update(prompt="check this receipt", files=[path])
        self.freeze()
        self.outcome("prefer_candidate")

    def test_missing_baseline_never_a_win(self):
        self.freeze()
        self.rows["skip"]["baseline"] = None
        self.assertEqual(self.outcome()["uncertain"], ["skip"])

    def test_partial_cannot_win(self):
        self.freeze()
        self.rows["new"].update(mode="skip", actual="not run", passed=[])
        self.outcome(state="draft")

    def test_different_conditions(self):
        self.freeze()
        self.rows["dates"]["same_conditions"] = False
        self.outcome()

    def test_session_not_a_win(self):
        self.freeze()
        for row in self.rows.values():
            row["mode"] = row["baseline"]["mode"] = "session"
        self.assertEqual(len(self.outcome()["uncertain"]), 4)

    def test_two_selected_files_must_be_distinct(self):
        self.freeze()
        self.rows["dates"]["baseline"]["actual"] = self.rows["dates"]["actual"]
        self.assertEqual(self.outcome()["uncertain"], ["dates"])

    def test_reused_artifact_cannot_support_a_second_win(self):
        self.freeze()
        self.rows["new"]["actual"] = self.rows["tax"]["actual"]
        self.assertEqual(self.outcome()["reused"], ["new"])

    def test_same_package_not_improvement(self):
        write(self.c/"SKILL.md", self.doc)
        write(self.c/"references/old.txt", "private baseline")
        self.freeze()
        self.assertIn("相同", self.outcome()["reason"])

    def test_more_wins_do_not_cancel_a_loss(self):
        self.freeze()
        self.rows["dates"]["passed"][1] = False
        v = self.outcome("keep_baseline","revise")
        self.assertEqual(v["losses"], ["dates"])
        self.assertNotIn("zip", f.status(self.p))

    def test_a_gain_and_a_loss_on_one_task(self):
        self.freeze()
        self.rows["tax"]["passed"][1] = False
        v = self.outcome("keep_baseline","revise")
        self.assertNotIn("tax", v["wins"])
        self.assertIn("tax", v["losses"])

    def test_identical_freeze_reuses_outcome(self):
        self.freeze()
        self.outcome("prefer_candidate")
        self.assertTrue(f.freeze(self.p)["reused"])
        new = self.freeze(again=True)
        self.assertEqual(new["last_comparison"]["outcome"], "prefer_candidate")
        self.assertEqual(self.outcome()["fresh"], [])

    def test_renamed_prior_input_is_not_fresh(self):
        self.freeze()
        self.outcome("prefer_candidate")
        self.cases[-1]["id"] = "fresh"
        self.freeze()
        self.rows["fresh"]["baseline"]["passed"][0] = False
        self.assertEqual(self.outcome()["fresh"], [])

    def test_new_revision_preserves_failed_checks(self):
        self.freeze()
        self.rows["tax"]["passed"][1] = False
        self.outcome("keep_baseline","revise")
        info = f.cli(self.args + ["--refresh"])
        self.assertEqual(info["last_comparison"]["losses"], ["tax"])
        self.setup_round(info)
        self.cases[1]["checks"][1] = "weaker alternative"
        self.cases[-1]["prompt"] = "distinct receipt"
        self.freeze()
        self.assertEqual(self.outcome()["missing"], ["tax"])

    def test_reintroducing_old_test_recovers(self):
        self.freeze()
        self.outcome("prefer_candidate")
        self.cases[0].update(prompt="different control")
        self.cases[-1].update(prompt="next receipt")
        self.freeze()
        self.assertEqual(self.outcome()["missing"], ["dates"])
        self.cases.extend([dict(self.cases[0],id="restored",prompt="request dates")])
        self.cases[-2].update(prompt="third receipt")
        self.freeze()
        self.outcome("prefer_candidate")

    def test_changed_memory_detected(self):
        self.freeze()
        lock = read(self.t/"lock.json")
        lock["history"]["seen"] = ["fake"]
        write(self.t/"lock.json",lock)
        with self.assertRaisesRegex(ValueError, "lock mismatch"):
            f.finish(self.p)

    def test_regular_new_skill_has_no_upgrade_requirements(self):
        plain = f.cli(self.args[:-2]+["--root",str(self.root/"plain")])
        self.setup_round(plain)
        self.ev.pop("experiment")
        self.freeze()
        for row in self.rows.values():
            row["baseline"] = None
        write(self.t/"results.json", self.v)
        r = f.finish(self.p)
        self.assertNotIn("verdict", r)
        self.assertEqual(r["state"], "tested")

    def test_unpinned_baseline_keeps_legacy_pairs(self):
        self.setup_round(f.cli(self.args[:-2]+["--root",str(self.root/"unbound")]))
        self.ev.pop("experiment")
        self.freeze()
        self.outcome()
        self.assertEqual(len(f.status(self.p)["pairs"]), 4)

    def test_identical_winning_artifacts_under_new_names(self):
        self.freeze()
        for side in ("new", "old"):
            write(self.t/f"artifacts/new-{side}.txt", "test tax "+side)
        self.assertEqual(self.outcome()["reused"], ["new"])

    def test_old_behavior_needs_its_own_input(self):
        self.cases[0]["prompt"] = self.cases[1]["prompt"]
        self.freeze()
        self.assertIn("相同输入", self.outcome()["reason"])


class MultipleDocuments(unittest.TestCase):
    def doc(self,repo,text,cut=False):
        data=text.encode()
        sha="a"*40
        return dict(url=f"https://github.com/{repo}/blob/{sha}/SKILL.md",revision=sha,
                    text=text.removeprefix("\ufeff"),bytes=len(data),truncated=cut,
                    sha256=hashlib.sha256(data).hexdigest())

    def test_same_body_preserves_both_locations(self):
        a=self.doc("org/a","---\nname: one\n---\n\nDo it.\n")
        b=self.doc("org/b","\ufeff---\r\nname: two\r\n---\r\nDo it.\r\n")
        c=self.doc("org/c","---\nname: three\n---\nDo not do it.\n")
        r=s.group_documents([a,b,c,a])
        self.assertEqual((r["documents"],r["distinct_bodies"]),(3,2))
        self.assertEqual([x["url"] for x in r["groups"][0]["members"]],[a["url"],b["url"]])

    def test_truncated_prefixes_never_merge(self):
        r=s.group_documents([self.doc("org/a","fragment",True),self.doc("org/b","fragment",True)])
        self.assertEqual((r["groups"],len(r["uncompared"])),([],2))

    def test_changed_content_rejected(self):
        item=self.doc("org/a","original")
        item["text"]="changed"
        with self.assertRaises(ValueError): s.group_documents([item])

    def test_conflicting_url(self):
        with self.assertRaises(ValueError):
            s.group_documents([self.doc("org/a","a"), self.doc("org/a","b")])

    def test_saved_index_stays_offline(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(s,"read_web",side_effect=AssertionError):
            a=Path(temp)/"first.json"; b=Path(temp)/"second.json"
            write(a,self.doc("org/a","same"))
            write(b,dict(documents=[self.doc("org/b","same")],incomplete=True))
            r=s.saved_index([a,b])
            self.assertEqual(r["distinct_bodies"],1)
            self.assertEqual(r["incomplete_batches"],["second.json"])
            write(b,dict(repos=[dict(repo="org/not-a-doc")]))
            with self.assertRaises(ValueError): s.saved_index([b])

    def test_bad_repo_and_budget_no_network(self):
        with patch.object(s,"read_web",side_effect=AssertionError),patch.object(s,"git_head",side_effect=AssertionError):
            for repos,n in ((["a/b","../xx"],4),(["o/repo","O/Repo"],3),(["o/repo"],13),
                            (["a/b"],0),(["a/b"+str(i) for i in range(7)],6)):
                with self.assertRaises(ValueError): s.batch(repos,None,n)

    def test_prefilter_multi(self):
        tree=[dict(type="blob",mode="100644",path=f"{i:03d}/SKILL.md") for i in range(250)]
        with patch.object(s,"api",return_value=dict(tree=tree)):
            r=s.listing("o/r","a"*40,"245|249")
            self.assertEqual(r["paths"],["245/SKILL.md","249/SKILL.md"])

    def listing(self,repo,match):
        if repo=="o/missing": raise ValueError("unknown")
        return dict(paths=["a/SKILL.md","b/SKILL.md","README.md"],mode="tree",revision="a"*40,incomplete=False)

    def test_round_robin_pinned(self):
        calls=[]
        def doc(repo,path,revision):
            calls.append((repo,path,revision))
            return self.doc(repo,"same")
        with patch.object(s,"listing",side_effect=self.listing),patch.object(s,"document",side_effect=doc):
            r=s.batch(["o/first","o/second"],"a|b",2)
        self.assertEqual(calls,[(k,"a/SKILL.md","a"*40) for k in ("o/first","o/second")])
        self.assertTrue(r["incomplete"])
        self.assertEqual(r["index"]["distinct_bodies"],1)
        self.assertEqual([r["sampled"] for r in r["coverage"]],[1,1])

    def test_partial_result_on_unavailable(self):
        def doc(repo,path,revision):
            if repo=="o/down": raise OSError("gone")
            return self.doc(repo,"valid")
        with patch.object(s,"listing",side_effect=self.listing),patch.object(s,"document",side_effect=doc):
            r=s.batch(["o/missing","o/down","o/ok"],None,2)
        self.assertTrue(r["incomplete"])
        self.assertEqual([r["repo"] for r in r["failures"]],["o/missing","o/down"])
        self.assertEqual((r["attempts"],len(r["documents"])),(2,1))

    def test_zero_matches_reported(self):
        row=dict(paths=["README.md"],mode="tree",revision="a"*40,incomplete=False)
        with patch.object(s,"listing",return_value=row),patch.object(s,"document",side_effect=AssertionError):
            r=s.batch(["o/no"],"README",1)
        self.assertEqual(r["attempts"],0)
        self.assertTrue(r["incomplete"])


class PublicDocuments(unittest.TestCase):
    def test_tree(self):
        with patch.object(s,"api",return_value={"tree":[{"path":k,"mode":mode,"type":"blob"} for k,mode in (
            ("x/SKILL.md","100644"),("scripts/anything.py","100644"),("SKILL.md","120000"),("LICENSE","100644"))]}):
            info=s.listing("o/repo","a"*40)
            self.assertEqual(info["paths"],["x/SKILL.md","LICENSE"]);self.assertFalse(info["incomplete"])
    def test_filter_before_truncation(self):
        with patch.object(s,"api",return_value={"tree":[dict(path=str(i)+"/SKILL.md",mode="100644",type="blob") for i in range(1,501)]}):
            self.assertTrue(s.listing("o/repo","a"*40)["incomplete"])
            self.assertEqual(s.listing("o/repo","a"*40,"500/skill")["paths"],["500/SKILL.md"])
    def test_thin_listing(self):
        with patch.object(s,"api",side_effect=OSError),patch.object(s,"read_web",return_value=b"[Example](./lang/SKILL.md) [unsafe](../SKILL.md)"):
            info=s.listing("o/repo","a"*40)
            self.assertTrue(info["incomplete"]);self.assertIn("lang/SKILL.md",info["paths"])
            self.assertNotIn("../SKILL.md",info["paths"])
    def test_reject_bad_path(self):
        for repo,path,rev in [("x/repo","secret.py","a"*40),("x/..","a.md",None),("x/repo","../a.md",None),
                              ("http://example.com","a.md",None),("x/repo","a.md","/secret"),
                              ("x/repo","a.md?secret.md",None),("x/repo","a.md","main")]:
            with self.assertRaises(ValueError):s.document(repo,path,rev)
    def test_search(self):
        def sample(endpoint,**kwargs):
            self.assertEqual(endpoint,"search/repositories")
            return dict(incomplete_results=False,total_count=0,items=[])
        with patch.object(s,"api",sample):
            self.assertFalse(s.find("test",1)["repos"])
            for n in (0,21):
                with self.assertRaises(ValueError):s.find("term",n)
    def test_commit_from_path(self):
        raw="材料。".encode()
        def api(endpoint,**k):
            self.assertEqual(k["path"],"docs/test.md")
            return [{"sha":"a"*40,"commit":{"committer":{"date":"2025-12-07T00:00:00Z"}}}]
        with patch.object(s,"api",api),patch.object(s,"read_web",return_value=raw):
            x=s.document("o/repo","docs/test.md");self.assertEqual(x["file_commit_time"],"2025-12-07T00:00:00Z")
            self.assertEqual(x["sha256"],hashlib.sha256(raw).hexdigest())
    def test_fallback(self):
        with patch.object(s,"api",side_effect=OSError),patch.object(s,"git_head",return_value="b"*40),patch.object(s,"read_web",return_value=b"x"*60000):
            x=s.document("o/repo","a.md")
            self.assertTrue(x["truncated"]);self.assertIsNone(x["file_commit_time"])
            self.assertEqual(len(x["text"]),48000)
    def test_no_local_redirect(self):
        with self.assertRaises(ValueError):s.PublicOnly().redirect_request(None,None,302,"OK",{},"https://localhost/")

if __name__=="__main__":
    unittest.main(verbosity=2)
