"""Offline tests for the optional iteration runner. No external service, token or SDK."""
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

folder = Path(os.environ.get("FUSION_TEST_DIR", Path(__file__).resolve().parents[1]/"skills/skill-rsi"))
sys.path.insert(0, str(folder/"scripts"))
import fusion as f
import iterate as loop
import local_models


class Trials(unittest.TestCase):
    def setUp(self):
        base = tempfile.TemporaryDirectory(prefix="rsi rounds ")
        self.addCleanup(base.cleanup)
        self.d = Path(base.name)
        self.profile = self.d/"hosts.json"
        self.models = [dict(model=n, base_url="http://127.0.0.1:8765/v1") for n in ("oak", "pine")]
        self.cfg = dict(reviewers=self.models)
        self.old = self.d/"original/labels"
        self.header = "---\nname: labels\ndescription: Label requests.\n---\n"
        self.seed = self.header+"First draft\n"
        f.write(self.old/"SKILL.md", self.header+"Original\n")
        self.cases = [dict(id=k,kind=k,prompt=k+" input",checks=["observable "+k])
                      for k in ("normal","edge","negative","transfer")]
        self.ev = dict(search=[dict(where="test",how="local",query="mock",note="mock")],
                       sources=[dict(id="s",kind="practice",who="mock",origin="fixture",at="sample",
                                     url="https://example.org/mock",note="offline fixture")],
                       decisions=[{"route":"core","from":["s"],"rule":"label","why":"test","tests":["edge"]}],
                       gaps=[])
        self.sent = []
        self.revisions = ["Improved"]
        self.bad, self.ballot = set(), None
        self.worker = patch.object(loop, "request", side_effect=self.reply)
        self.worker.start()
        self.addCleanup(self.worker.stop)

    def begin(self, upgrade=True, rounds=3):
        args = ["start","--root",str(self.d/"work"),"--name","labels","--topic","Label request",
                "--rounds",str(rounds)]
        if upgrade:
            args.extend(["--baseline",str(self.old)])
            self.ev["experiment"] = {"change":"better labels","focus":["edge"]}
        self.p = Path(f.cli(args)["project"])
        self.skill = self.p/"candidate/labels"
        f.write(self.skill/"SKILL.md", self.seed)
        f.write(self.p/"cases.json", self.cases)
        f.write(self.p/"evidence.json", self.ev)
        f.write(self.profile, self.cfg)

    def reply(self, model, cfg, system, payload, vote, remote):
        self.sent.append((model["model"],payload))
        if vote:
            result = {"note":"scored"}
            for label, text in payload["outputs"].items():
                for i in payload["requirements"]:
                    result[label+i] = text.startswith("PASS")
            if self.ballot:
                return self.ballot(model["model"],result)
            return model["model"],json.dumps(result)
        if "old_body" in payload:
            return model["model"], self.revisions.pop(0)
        task = payload["task"].split()[0]
        version = payload["skill"].splitlines()[-1]
        bad = (task in {"edge","transfer"} and version in {"Original","First draft"}) or (version,task) in self.bad
        return model["model"], ("FAIL " if bad else "PASS ")+task

    def run_loop(self, review=False):
        return loop.execute(self.p,self.profile,review_only=review)

    def test_upgrade_preserves_original_and_blinds_both_sides(self):
        self.begin()
        old = (self.old/"SKILL.md").read_bytes()
        r = self.run_loop()
        self.assertEqual((r["state"],r["verdict"]["decision"]), ("tested","prefer_candidate"))
        panel = r["panel"]
        self.assertEqual((panel["rounds"],panel["selected"],panel["calls"]),(2,2,26))
        self.assertEqual(panel["reviewers"], ["oak","pine"])
        self.assertEqual(r,f.status(self.p))
        self.assertEqual((self.old/"SKILL.md").read_bytes(),old)
        self.assertEqual((self.p/"rounds/original.md").read_text("utf8"),self.seed)
        with zipfile.ZipFile(r["zip"]) as archive:
            self.assertEqual(archive.namelist(),["labels/SKILL.md"])
            self.assertEqual(archive.read("labels/SKILL.md").decode(),self.header+"Improved\n")
        trace = f.load(Path(r["trial"])/"panel.json")
        self.assertEqual(len(trace["rounds"]),2)
        for review in trace["reviews"]:
            a,b = review["votes"]
            if review["identical"]:
                self.assertEqual(set(a["order"]), {"A"})
                self.assertEqual(a["passed"]["candidate"],a["passed"]["baseline"])
            else:
                self.assertNotEqual(a["order"]["A"],b["order"]["A"])
        for _, body in self.sent:
            if "old_body" in body:
                self.assertNotIn("transfer",str(body))
                self.assertNotIn("Original",str(body))
            if "outputs" in body:
                self.assertNotIn("skill",body)
                self.assertEqual(len(body["outputs"]),len(set(body["outputs"].values())))
            if "skill" in body:
                self.assertNotIn("requirements",body)
        self.assertEqual(sum(payload.get("task")=="transfer input" for _,payload in self.sent),4)
        self.assertEqual(self.run_loop(),r)
        self.assertEqual(len(self.sent),26)

    def test_new_without_baseline(self):
        self.begin(False)
        r = self.run_loop()
        self.assertNotIn("verdict",r)
        self.assertEqual((r["panel"]["rounds"],r["panel"]["calls"]),(2,22))
        self.assertTrue(all(set(v["outputs"]) == {"A"} for _,v in self.sent if "outputs" in v))

    def test_early_success_no_extra_revision(self):
        self.seed = self.header+"Improved\n"
        self.begin()
        r = self.run_loop()
        self.assertEqual(r["panel"]["calls"],16)
        self.assertEqual(self.revisions,["Improved"])

    def test_no_improvement_stops(self):
        self.begin()
        self.revisions = ["Different wording"]
        self.bad = {("Different wording","edge")}
        r = self.run_loop()
        self.assertEqual((r["state"],r["panel"]["stop"]),("revise","no_progress"))
        self.assertEqual(r["panel"]["selected"],1)
        self.assertNotIn("zip",r)
        self.assertFalse(any(v.get("task")=="transfer input" for _,v in self.sent))

    def test_regression_never_trades_a_pass(self):
        self.begin()
        self.bad.add(("Improved","normal"))
        r = self.run_loop()
        self.assertEqual(r["panel"]["stop"],"regression")
        self.assertEqual(r["panel"]["selected"],1)
        self.assertEqual((self.skill/"SKILL.md").read_text("utf8"),self.seed)

    def test_third_round_can_improve_a_partial_fix(self):
        self.begin()
        self.bad = {("First draft","normal"),("Middle","edge")}
        self.revisions = ["Middle","Final"]
        r = self.run_loop()
        self.assertEqual((r["panel"]["selected"],r["state"]),(3,"tested"))
        self.assertEqual(r["panel"]["calls"],36)

    def test_final_transfer_failure_not_used_to_rewrite(self):
        self.begin()
        self.bad.add(("Improved","transfer"))
        r = self.run_loop()
        self.assertEqual((r["panel"]["stop"],r["state"]),("transfer_failed","revise"))
        self.assertNotIn("zip",r)
        self.assertEqual(len(self.sent),26)

    def test_round_limit_and_unused_holdout(self):
        self.begin(rounds=1)
        r = self.run_loop()
        self.assertEqual(r["panel"]["stop"],"round_limit")
        self.assertEqual(r["skipped"],["transfer"])
        self.assertEqual(r["panel"]["calls"],12)

    def test_same_draft_whitespace_ignored(self):
        self.begin()
        self.revisions = ["First    draft\n"]
        r = self.run_loop()
        self.assertEqual(r["panel"]["stop"],"unchanged")
        self.assertEqual(r["panel"]["rounds"],1)

    def test_calls_reserved_before_start(self):
        self.cfg["max_calls"] = 15
        self.begin()
        r = self.run_loop()
        self.assertEqual(r["state"],"stopped")
        self.assertFalse(self.sent)

    def test_calls_reserved_before_revision(self):
        self.cfg["max_calls"] = 25
        self.begin()
        r = self.run_loop()
        self.assertEqual((r["panel"]["stop"],r["panel"]["calls"]),("call_limit",12))

    def test_abstain_on_split_vote_and_avoid_double_billing(self):
        self.begin()
        self.ballot = lambda name,obj:(name,json.dumps(dict(obj,A1=name=="oak")))
        r = self.run_loop()
        self.assertEqual(r["state"],"stopped")
        self.assertIn("disagree",r["reason"])
        self.assertIsNone(f.current(self.p))
        self.assertEqual(f.status(self.p)["panel_state"],"stopped")
        with self.assertRaises(ValueError):
            self.run_loop()
        self.assertEqual(len(self.sent),4)

    def test_same_returned_model_under_alias(self):
        self.begin()
        self.ballot = lambda name,obj:("same-model",json.dumps(obj))
        self.assertIn("same reviewer",self.run_loop()["reason"])

    def test_invalid_grades_and_missing_fields(self):
        for txt in ('{}','{"A1":1,"note":"x"}','{"A1":true,"A1":false,"note":"x"}',
                    '{"A1":"yes","note":"x"}','{"A1":true,"B1":true,"note":"extra"}',
                    'not json','{"A1":true,"note":""}'):
            with self.subTest(txt=txt), self.assertRaises(ValueError):
                loop.evaluate_vote(txt,{"A":"candidate"},1)

    def test_invalid_rewrite_never_changes_the_package(self):
        self.begin()
        self.revisions = ["[data](../outside.doc)"]
        r = self.run_loop()
        self.assertEqual(r["state"],"stopped")
        self.assertEqual((self.skill/"SKILL.md").read_text("utf8"),self.seed)

    def test_duplicate_transfer_rejected(self):
        self.cases[-1]["prompt"] = "  EDGE   input "
        self.begin()
        self.assertEqual(self.run_loop()["state"],"stopped")
        self.assertFalse(self.sent)

    def test_changed_panel_file_invalidates_receipt(self):
        self.begin()
        r = self.run_loop()
        f.write(Path(r["trial"])/"panel.json",{})
        with self.assertRaisesRegex(ValueError,"changed after finish"):
            f.status(self.p)

    def test_exact_is_local_and_held_out(self):
        self.cases[-1]["exact"] = "PASS transfer"
        self.begin()
        r = self.run_loop()
        self.assertEqual(r["verdict"]["decision"],"prefer_candidate")
        self.assertEqual((r["panel"]["calls"],r["panel"]["exact"]),(24,1))
        self.assertFalse(any(v.get("task")=="transfer input" and "outputs" in v for _,v in self.sent))
        self.assertTrue(loop.f.exact_match("x\r\n","x"))
        self.assertFalse(loop.f.exact_match("x ","x"))

    def test_misreported_exact_grade_is_rejected(self):
        c = dict(self.cases[0],exact="expected")
        f.write(self.d/"artifacts/a.txt","wrong")
        with self.assertRaisesRegex(ValueError,"local exact"):
            f.measure(self.d,dict(mode="session",actual="@artifacts/a.txt",passed=[True]),c,{})

    def test_all_local_comparisons_never_claim_reviewers(self):
        for c in self.cases:
            c["exact"] = "PASS "+c["id"]
        self.begin()
        r = self.run_loop()
        self.assertEqual(r["panel"]["reviewers"],[])
        self.assertEqual(r["panel"]["exact"],4)
        self.assertEqual(r["panel"]["calls"],12)

    def ready_for_review(self, mode="session", with_script=False):
        self.begin()
        if with_script:
            f.write(self.skill/"scripts/no_run.py","raise AssertionError('no execution')\n")
        trial = Path(f.freeze(self.p)["trial"])
        res = f.load(trial/"results.json")
        res.update(environment="Host context", comparison="Operator compared all files")
        for row in res["runs"]:
            key = row["id"]
            for side in ("candidate","baseline"):
                rel = f"artifacts/{side}-{key}.txt"
                passed = side=="candidate" or key not in ("edge","transfer")
                f.write(trial/rel, ("PASS " if passed else "FAIL ")+key)
                item = dict(mode=mode,actual="@"+rel,passed=[])
                if side=="candidate":
                    row.update(**item, note="host observation", same_conditions=True)
                else:
                    row["baseline"] = item
        f.write(trial/"results.json",res)
        return trial, res

    def test_review_only_does_not_claim_independence(self):
        trial, vals = self.ready_for_review(with_script=True)
        r = self.run_loop(True)
        self.assertEqual((r["state"], r["verdict"]["decision"]),("tested","inconclusive"))
        self.assertEqual(r["panel"]["calls"],8)
        self.assertIsNone(r["panel"]["worker"])
        self.assertTrue(all("outputs" in v for _,v in self.sent))
        for row in f.load(trial/"results.json")["runs"]:
            self.assertEqual(row["mode"],"session")
            self.assertEqual(row["baseline"]["mode"],"session")

    def test_review_only_preserves_known_failures(self):
        trial, data = self.ready_for_review("isolated")
        data["runs"][0]["passed"] = [False]
        f.write(trial/"results.json",data)
        r = self.run_loop(True)
        self.assertEqual(r["state"],"stopped")
        self.assertIn("existing observations",r["reason"])
        self.assertEqual(f.load(trial/"results.json"),data)
        with self.assertRaisesRegex(ValueError,"panel review"):
            f.finish(self.p)
        self.assertFalse((trial/"receipt.json").exists())

    def test_review_only_script_mode_remains_draft(self):
        self.ready_for_review("script")
        result = self.run_loop(True)
        self.assertEqual(result["state"],"draft")
        self.assertEqual(result["verdict"]["decision"],"inconclusive")

    def test_no_implicit_execution_of_tools(self):
        self.begin()
        f.write(self.skill/"scripts/analysis.py","raise RuntimeError('not executed')\n")
        result = self.run_loop()
        self.assertEqual((result["state"],result["calls"]),("stopped",0))
        self.assertFalse(self.sent)

    def test_disallow_private_attachments_before_inference(self):
        self.cases[0]["files"] = ["sensitive.txt"]
        self.begin()
        f.write(self.p/"sensitive.txt","keep private")
        with self.assertRaisesRegex(ValueError,"registered inputs"):
            self.run_loop()
        self.assertFalse(self.sent)

    def test_oversize_artifact_rejected_before_voting(self):
        trial, data = self.ready_for_review()
        f.write(trial/data["runs"][-1]["actual"][1:],"x"*(loop.MAX_TEXT+1))
        r = self.run_loop(True)
        self.assertEqual((r["state"],r["calls"]),("stopped",0))

    def test_changed_artifact_during_review_aborts(self):
        trial, data = self.ready_for_review()
        def alter(name, scores):
            f.write(trial/data["runs"][0]["actual"][1:],"different")
            return name,json.dumps(scores)
        self.ballot = alter
        result = self.run_loop(True)
        self.assertIn("artifacts changed",result["reason"])
        self.assertEqual(f.load(trial/"results.json"),data)

    def test_untrusted_profile_path(self):
        self.begin()
        inside = self.p/"config.json"
        f.write(inside,self.cfg)
        with self.assertRaisesRegex(ValueError,"trusted profile"):
            loop.execute(self.p,inside)
        self.assertFalse(self.sent)

    def test_duplicate_configured_models(self):
        self.models[1]["model"] = "OAK"
        self.begin()
        with self.assertRaisesRegex(ValueError,"duplicate reviewer"):
            self.run_loop()
        self.assertFalse(self.sent)

    def test_missing_second_reviewer(self):
        self.cfg["reviewers"] = self.models[:1]
        self.begin()
        with self.assertRaisesRegex(ValueError,"two or three"):
            self.run_loop()

    def test_invalid_call_limits(self):
        self.begin()
        for field,n in (("max_calls",False),("max_calls",0),("max_calls",241),("timeout",0),
                        ("max_tokens",99999),("max_tokens",2.5)):
            with self.subTest(field=field,n=n),self.assertRaises(ValueError):
                f.write(self.profile, dict(self.cfg,**{field:n}))
                self.run_loop()
        self.assertFalse(self.sent)

    def test_external_endpoint_requires_both_approval_and_https(self):
        self.begin()
        for uri, consent in [("https://api.example.org/v1",False),("http://api.example.org/v1",True),
                             ("http://127.0.0.1:8000/v1?key=bad",True),("http://x@localhost:8080/v1",True),
                             ("http://localhost.evil.example/v1",False),("http://127.0.0.1/other",False)]:
            with self.subTest(url=uri), self.assertRaises(ValueError):
                loop.endpoint(dict(model="m",base_url=uri),consent)
        value = dict(model="m",base_url="https://example.org/v1")
        self.assertEqual(loop.endpoint(value,True).hostname,"example.org")
        self.assertFalse(self.sent)

    def test_profile_refuses_direct_keys(self):
        self.models[0]["api_key"] = "must not be stored"
        self.begin()
        with self.assertRaises(ValueError):
            self.run_loop()
        self.assertFalse(self.sent)

    def test_frozen_round_does_not_start_silent_generation(self):
        self.begin()
        f.freeze(self.p)
        with self.assertRaisesRegex(ValueError,"review-only"):
            self.run_loop()
        self.assertFalse(self.sent)

    def test_host_automatic_stop_after_same_failure(self):
        self.begin()
        def trial(fail,version):
            f.write(self.skill/"SKILL.md",self.header+version+"\n")
            t = Path(f.freeze(self.p)["trial"])
            v = f.load(t/"results.json")
            v.update(environment="fixture",comparison="same session")
            for row in v["runs"]:
                path = "artifacts/"+row["id"]+".txt"
                f.write(t/path,"session fixture")
                row.update(mode="session",actual="@"+path,passed=[row["id"] not in fail],note="test")
            f.write(t/"results.json",v)
            return f.finish(self.p)["iteration"]
        self.assertTrue(trial({"edge"},"first")["proceed"])
        r = trial({"edge"},"changed")
        self.assertEqual((r["reason"],r["proceed"]),("no_progress",False))
        self.assertEqual(trial({"edge"},"third")["reason"],"round_limit")

    def test_limit_validation(self):
        for n in (0,6):
            with self.assertRaisesRegex(ValueError, "rounds"):
                self.begin(rounds=n)

    def test_separate_worker_and_three_reviewers(self):
        self.cfg.update(worker=dict(self.models[0],model="cedar"),
                        reviewers=self.models+[dict(self.models[0],model="ash")])
        self.begin()
        r = self.run_loop()
        self.assertEqual(r["panel"]["worker"],"cedar")
        self.assertEqual(set(r["panel"]["reviewers"]),{"oak","pine","ash"})

    def test_outage_does_not_trigger_fallback(self):
        self.begin()
        def fail(name,obj):
            raise TimeoutError("do not echo server detail")
        self.ballot = fail
        r = self.run_loop()
        self.assertEqual(r["state"],"stopped")
        self.assertEqual(r["calls"],3)
        self.assertNotIn("server detail",str(r))
        self.assertIsNone(f.current(self.p))

    def test_loopback_transport_and_no_key_in_receipts(self):
        self.worker.stop()
        responses = []
        owner = self
        class API(BaseHTTPRequestHandler):
            def log_message(self,*args):
                pass
            def do_POST(self):
                data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                responses.append((self.path,data.get("response_format",{}).get("type"),
                                  self.headers.get("Authorization")=="Bearer synthetic-local"))
                messages = data["messages"]
                model, body = owner.reply(dict(model=data["model"]),{},messages[0]["content"],
                                           json.loads(messages[1]["content"]),"response_format" in data,False)
                answer = json.dumps({"model":model,"choices":[{"message":{"content":body},"finish_reason":"stop"}]}).encode()
                self.send_response(200)
                self.send_header("Content-Length",str(len(answer)))
                self.end_headers()
                self.wfile.write(answer)
        with HTTPServer(("127.0.0.1",0),API) as server:
            thread = threading.Thread(target=server.serve_forever,kwargs={"poll_interval":0.01},daemon=True)
            thread.start()
            try:
                for item in self.models:
                    item.update(base_url=f"http://127.0.0.1:{server.server_port}/v1",api_key_env="SKILL_TEST_API_KEY")
                self.begin()
                with patch.dict(os.environ,SKILL_TEST_API_KEY="synthetic-local"):
                    r = self.run_loop()
                self.assertEqual(r["state"],"tested")
                self.assertEqual(len(responses),26)
                self.assertTrue(all(v[0]=="/v1/chat/completions" and v[2] for v in responses))
                self.assertEqual(sum(v[1]=="json_schema" for v in responses),14)
                self.assertFalse(any(b"synthetic-local" in p.read_bytes() for p in self.p.rglob("*") if p.is_file()))
            finally:
                server.shutdown()
                thread.join(2)


    def local_config(self):
        cfg = self.d/".config/skill-rsi/local.json"
        exe = self.d/"llama-server"
        f.write(exe, "test fixture, do not run")
        models = []
        for i, label in enumerate(("oak","pine")):
            path = self.d/(label+".gguf")
            f.write(path, "a"*(12+i))
            models.append(dict(model=label, gguf=str(path), gpu_layers=0))
        f.write(cfg, dict(server=str(exe), server_sha256=f.file_hash(exe), models=models))
        return cfg, f.load(cfg)

    def test_local_adapter_requires_config(self):
        with patch.object(Path,"home",return_value=self.d), self.assertRaisesRegex(ValueError,"unavailable"):
            with local_models.local_profile():
                self.fail()

    def test_local_requires_trusted_binary(self):
        path, cfg = self.local_config()
        f.write(Path(cfg["server"]), "changed")
        with self.assertRaisesRegex(ValueError, "digest"):
            local_models.validate(path)

    def test_local_rejects_identical_copies_and_aliases(self):
        path, cfg = self.local_config()
        left, right = cfg["models"]
        f.write(Path(right["gguf"]), Path(left["gguf"]).read_bytes())
        with self.assertRaisesRegex(ValueError, "different"):
            local_models.validate(path)
        right["gguf"] = left["gguf"]
        f.write(path,cfg)
        with self.assertRaisesRegex(ValueError, "different"):
            local_models.validate(path)

    def test_local_validates_options_before_loading(self):
        path, cfg = self.local_config()
        for key, value in (("model","-bad"),("gguf","sample.gguf"),("gpu_layers",True)):
            changed = f.load(path)
            changed["models"][1][key] = value
            f.write(self.d/"bad.json",changed)
            with self.subTest(key=key), self.assertRaises(ValueError):
                local_models.validate(self.d/"bad.json")
        f.write(path,dict(cfg, max_calls=0))
        with self.assertRaisesRegex(ValueError, "max_calls"):
            local_models.validate(path)

    def test_local_never_combines_with_remote(self):
        with patch.object(sys, "argv", ["iterate.py","--project",str(self.d),"--local","--allow-remote"]), \
             self.assertRaisesRegex(ValueError, "remote"):
            loop.main()

    def test_local_stops_first_server_if_second_fails(self):
        self.local_config()
        proc = unittest.mock.Mock()
        proc.poll.return_value = None
        with patch.object(Path,"home",return_value=self.d), patch.object(local_models,"ready"), \
             patch.object(local_models.subprocess,"Popen",side_effect=[proc,OSError("missing")]) as start:
            with self.assertRaises(OSError), local_models.local_profile():
                self.fail()
            proc.terminate.assert_called_once()
            proc.wait.assert_called_once()
            args = start.call_args_list[0].args[0]
            self.assertFalse(Path(args[args.index("--api-key-file")+1]).exists())

    def test_local_cleanup_and_env_on_exception(self):
        self.local_config()
        proc = unittest.mock.Mock()
        proc.poll.return_value = None
        with patch.object(Path,"home",return_value=self.d), patch.object(local_models,"ready"), \
             patch.dict(os.environ, EXTRA_TOKEN="do-not-inherit"), \
             patch.object(local_models.subprocess,"Popen",return_value=proc) as start:
            with self.assertRaises(TimeoutError), local_models.local_profile() as file:
                loaded = loop.settings(file, self.d/"work", False)
                key = loaded["reviewers"][0]["api_key_env"]
                self.assertIn(key,os.environ)
                self.assertNotIn(os.environ[key], file.read_text("utf8"))
                self.assertNotIn("EXTRA_TOKEN",start.call_args.kwargs["env"])
                self.assertTrue(all(v["base_url"].startswith("http://127.0.0.1:") for v in loaded["reviewers"]))
                raise TimeoutError()
            self.assertNotIn(key,os.environ)
            self.assertFalse(file.exists())
            self.assertEqual(proc.terminate.call_count,2)
            self.assertEqual(proc.wait.call_count,2)

    def test_sealed_local_runs_do_not_reload_models(self):
        self.begin()
        result = self.run_loop()
        with patch.object(sys,"argv",["iterate.py","--project",str(self.p),"--local"]), \
             patch.object(local_models,"local_profile",side_effect=AssertionError("reload")):
            self.assertEqual(result,loop.main())

    def test_host_should_not_rewrite_on_transfer_failure(self):
        t, data = self.ready_for_review()
        row = data["runs"][-1]
        self.assertEqual(row["id"], "transfer")
        f.write(t/row["actual"][1:], "FAIL transfer")
        result = self.run_loop(True)
        self.assertEqual(result["iteration"]["reason"],"transfer_failed")
        self.assertFalse(result["iteration"]["proceed"])
        self.assertNotIn("zip", result)

    def test_unchanged_output_cannot_gain_in_later_round(self):
        self.begin(False)
        self.bad.add(("Improved","edge"))
        def change_score(name,result):
            if len(self.sent) > 10:
                result.update(A1=True)
            return name,json.dumps(result)
        self.ballot = change_score
        r = self.run_loop()
        self.assertEqual(r["state"],"stopped")
        self.assertIn("unchanged",r["reason"])

    def test_exact_match_only_normalizes_line_ending(self):
        self.assertTrue(f.exact_match("unit\r\ntest\n","unit\ntest"))
        for text in (" unit","unit ","unit\n\n","UNIT","unit\t"):
            self.assertFalse(f.exact_match(text,"unit"))

    def test_missing_model_profile_makes_no_requests(self):
        self.begin(False)
        with patch.object(sys,"argv",["iterate.py","--project",str(self.p)]), \
             patch.dict(os.environ,{},clear=True), \
             self.assertRaisesRegex(ValueError,"no model profile"):
            loop.main()
        self.assertFalse(self.sent)

    def host_pair(self, fail, withheld=True):
        t = Path(f.freeze(self.p)["trial"])
        res = f.load(t/"results.json")
        res.update(environment="synthetic",comparison="controlled replay")
        for row in res["runs"]:
            k = row["id"]
            if fail and k == "transfer":
                row.update(mode="skip",actual="No trial yet",note="Reserved",withheld=withheld)
                continue
            for side in ("candidate","baseline"):
                ok = k not in ("edge","transfer") or (side=="candidate" and not fail)
                path = "artifacts/"+side+"-"+k+".txt"
                f.write(t/path, k+(" expected" if ok else " wrong"))
                attrs = dict(mode="isolated",actual="@"+path,passed=[ok])
                if side=="candidate":
                    row.update(**attrs,same_conditions=True,note="synthetic")
                else:
                    row["baseline"] = attrs
        f.write(t/"results.json",res)
        return f.finish(self.p)

    def test_host_keeps_unopened_transfer_fresh_after_repair(self):
        self.begin()
        first = self.host_pair(True)
        self.assertTrue(first["iteration"]["proceed"])
        f.write(self.skill/"SKILL.md",self.header+"Improved\n")
        result = self.host_pair(False)
        self.assertEqual(result["verdict"]["fresh"],["transfer"])
        self.assertEqual(result["verdict"]["decision"],"prefer_candidate")
        self.assertFalse(result["iteration"]["proceed"])

    def test_unmarked_or_exposed_transfer_cannot_be_fresh(self):
        self.begin()
        self.host_pair(True,withheld=False)
        f.write(self.skill/"SKILL.md",self.header+"Improved\n")
        result = self.host_pair(False)
        self.assertFalse(result["verdict"]["fresh"])
        self.assertEqual(result["verdict"]["decision"],"inconclusive")

    def test_exported_packet_prevents_withholding(self):
        self.begin()
        f.freeze(self.p)
        f.packet(self.p,"transfer")
        with self.assertRaisesRegex(ValueError, "withheld"):
            self.host_pair(True)

    def test_export_after_first_round_counts_as_seen(self):
        self.begin()
        self.host_pair(True)
        f.packet(self.p,"transfer")
        f.write(self.skill/"SKILL.md",self.header+"Improved\n")
        result = self.host_pair(False)
        self.assertFalse(result["verdict"]["fresh"])

    def test_no_manual_freeze_after_panel_stops(self):
        self.begin()
        self.ballot = lambda name,obj:(name,json.dumps(dict(obj,A1=name=="oak")))
        self.assertEqual(self.run_loop()["state"],"stopped")
        with self.assertRaisesRegex(ValueError,"journal"):
            f.freeze(self.p)
        self.assertFalse(list((self.p/"trials").iterdir()))

    def test_interrupted_finalization_cannot_be_bypassed(self):
        self.begin()
        with patch.object(f,"finish",side_effect=RuntimeError("simulated crash")):
            self.assertEqual(self.run_loop()["state"],"stopped")
        self.assertEqual(f.status(self.p)["panel_state"],"stopped")
        with self.assertRaisesRegex(ValueError,"panel review"):
            f.finish(self.p)

    def test_long_review_note_retained_outside_short_report(self):
        self.begin(False)
        self.ballot = lambda name,obj:(name,json.dumps(dict(obj,note="q"*1300+"tail")))
        res = self.run_loop()
        self.assertEqual(res["state"],"tested")
        path = Path(res["trial"])
        self.assertIn("q"*1300+"tail",(path/"panel.json").read_text("utf8"))
        self.assertNotIn("q"*801,(path/"REPORT.md").read_text("utf8"))

    def test_stopped_trial_when_model_identity_drifts(self):
        self.begin()
        self.ballot = lambda name,obj:(name+("-v2" if len(self.sent)>5 else ""),json.dumps(obj))
        result = self.run_loop()
        self.assertEqual(result["state"],"stopped")
        self.assertIn("model changed",result["reason"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
