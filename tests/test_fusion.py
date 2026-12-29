"""Local regression suite. All tests use scratch folders and synthetic evidence, never a model call."""
import json, os, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import hashlib
from datetime import date, timedelta

SKILL = Path(os.environ.get('FUSION_TEST_DIR',str(Path(__file__).resolve().parents[1] / "skills" / "skill-fusion"))).resolve()
sys.path.insert(0, str(SKILL/"scripts"))
import fusion as f
import scout as s

def read(p): return json.loads(p.read_text("utf8"))
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,indent=1),encoding="utf8")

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
        r=self.run_stage("freeze")
        t=Path(r["trial"])
        z=read(t/"results.json")
        z.update(environment="synthetic",comparison="workflow testing only")
        for row in z["runs"]:
            row.update(mode="session" if row["id"]!="negative" else "review",actual="sample actual "+row["id"],
                       passed=[True],note="tested")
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
        for r in v["runs"]:r["baseline"]=dict(mode="isolated",actual="test baseline",passed=[False])
        v["runs"][0]["mode"]="isolated"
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
        files=f.read_candidate(SKILL,"skill-fusion")
        self.assertIn("SKILL.md",files);self.assertIn("scripts/scout.py",files)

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
