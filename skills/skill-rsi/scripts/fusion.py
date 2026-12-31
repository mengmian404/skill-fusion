"""Local workspace, provenance, snapshots and test evidence for Skill RSI. Python 3.10+."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import time
from urllib.parse import quote, urlsplit, urlunsplit
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

VERSION = "1.7.0"
SLUG = re.compile("[a-z0-9]+(?:-[a-z0-9]+)*")
RESERVED = re.compile(r"(?:aux|nul|con|prn|com[1-9]|lpt[1-9])(?:\..*)?", re.I)
ROUTES = {"core": "正文", "reference": "按需参考", "script": "程序", "drop": "舍弃", "probe": "待验证"}
KINDS = {"practice": "实践记录", "skill": "技能原文", "spec": "规范", "counter": "反例",
         "local": "本地材料", "lead": "线索"}
CHANNELS = {"direct": "直接检索", "index": "公开索引", "blocked": "受限", "local": "本地", "skip": "未查"}
MODE = {"isolated": "独立执行", "session": "同会话试做", "script": "仅脚本", "review": "静态判断", "skip": "未测"}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def string(s):
    return isinstance(s, str) and bool(s.strip())


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")


def unique(pairs):
    result = {}
    for k, v in pairs:
        need(k not in result, f"duplicate JSON key {k}")
        result[k] = v
    return result


def safe_part(x):
    return (x not in {"", ".", ".."} and not RESERVED.fullmatch(x)
            and not re.search(r'[\x00-\x1f\\:*?"<>|/]', x) and x[-1] not in " .")


def plain(path):
    need(not path.is_symlink() and not (getattr(path.lstat(), "st_file_attributes", 0)
                                       & stat.FILE_ATTRIBUTE_REPARSE_POINT), f"link not allowed: {path}")


def inside(root, rel):
    need(string(rel) and all(map(safe_part, rel.split("/"))), f"expected safe relative path: {rel}")
    p = root
    for piece in rel.split("/"):
        p = p / piece
        if p.exists() or p.is_symlink():
            plain(p)
    need(p.resolve().is_relative_to(root.resolve()), "path outside project")
    return p


def load(p):
    plain(p)
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    except ValueError as e:
        raise ValueError(f"{p.name}: {e}") from e


def write(p, obj):
    if isinstance(obj, str):
        obj = obj.encode("utf-8")
    elif not isinstance(obj, bytes):
        obj = (json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf-8")
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(obj)
        tmp.replace(p)
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)


def check_name(name):
    need(string(name) and len(name) <= 64 and SLUG.fullmatch(name) and safe_part(name), "choose a short lowercase hyphenated name")


def plan(b):
    anchor = date.fromisoformat(b["started"][:10])
    start = anchor - timedelta(days=b["days"] - 1)
    back = anchor - timedelta(days=max(b["days"], 90) - 1)
    # Deliberately no fallback to the brief or its project name, even in local search drafts.
    words = b.get("keywords", "").strip()
    need(len(words) <= 160 and not re.search(r"[\x00-\x1f\\/@\x60]|://|[a-zA-Z]:\\", words),
         "use short public search terms, not paths, URLs or addresses")
    terms = [s.strip() for s in words.split("|") if s.strip()]
    need(len(terms) <= 2, "use public keywords, optionally English | 中文")
    alt = terms[0] if terms else "〔公开任务词〕"
    key = terms[-1] if terms else "〔公开中文词〕"
    return f"""# 公开检索草案

建项 {b['started']}。近期按本地自然日 {start} 至 {anchor}，扩展检索起于 {back}。原始做法不限年代。若用户另有精确时段，按用户要求，记下时区。续跑时沿用原时间，查新用新轮次。

程序没有联网。由执行者用公开的领域、动作和产物替换占位词，核实中英文叫法。先搜作品和原始文件，再搜失败情形与替代方案。不要发送整段需求、私有资料或内部标识。

- 找技能 `site:github.com "{alt}" "SKILL.md"`。找实际用例 `"{alt}" workflow case study before after`。
- 找近期改动 `"{alt}" changelog after:{start - timedelta(days=1)}`。查文件的改动或发行记录。
- 找实践者 `{key} 我的工作流 复盘 具体步骤`。再按作者、公司、产品或产物名追个人主页、分享和原始文件。
- 找反例 `"{alt}" failed regression limitations` 和 `{key} 踩坑 弃用 返工`。对立预测用相同任务检验。
- 社区 `site:x.com "{alt}" workflow`、`site:xiaohongshu.com "{key}" 实操`。用站内搜索时另记排序、原帖和可见范围，补本领域的专业社区。
- 查工具现行文档、样例与限制，另找不用技能或只用一句话的做法。把新发现的术语和反例带入下一轮。
"""


def test_key(case, inputs):
    refs = {r: inputs.get("materials", {}).get(r) for r in case.get("files", [])}
    values = [case["prompt"], case["checks"], refs]
    if "exact" in case:
        values.append(case["exact"])
    return sha(canonical(values))


def task_key(case, inputs):
    """Renaming a task, attachment or check does not make it an unseen input."""
    refs = sorted({inputs.get("materials", {})[k] for k in case.get("files", [])})
    return sha(canonical([" ".join(case["prompt"].casefold().split()), refs]))


def baseline_copy(project, meta):
    check_name(meta["name"])
    path = inside(project, "baseline/" + meta["name"])
    files = read_candidate(path, meta["name"])
    need(sha(canonical(manifest(files))) == meta["digest"],
         "baseline changed; inspect the local copy and start a fresh comparison with --refresh --baseline")
    return path


def record_key(inputs, memory):
    return sha(canonical([inputs, memory] if memory is not None else inputs))


def trial_memory(trial, lock):
    """Keep input fingerprints, protected checks and a short hint. Never reuse a score."""
    old, history = lock["inputs"], lock.get("history")
    need(lock["digest"] == record_key(old, history), "prior trial metadata changed; inspect before reusing")
    plan = old["evidence"].get("experiment") or {}
    memory = history or (old["brief"].get("prior") or {}).get("history", {})
    seen = set(memory.get("seen", []))
    keep = dict(memory.get("protected", {}))
    last = {"trial": trial.name, "outcome": "unfinished"}
    if plan:
        last["change"] = plan["change"][:160]
    withheld = set()
    receipt = inside(trial, "receipt.json")
    if receipt.is_file():
        record = load(receipt)
        scores = record["result"]
        advice = scores.get("verdict") or {}
        if all(inside(trial, k).is_file() and record["digests"].get(k) == file_hash(inside(trial, k))
               for k in ("lock.json", "results.json")):
            last.update(outcome=advice.get("decision", scores["state"]), reason=advice.get("reason", ""),
                        next=advice.get("next", ""), losses=advice.get("losses", []))
            withheld = {r["id"] for r in load(inside(trial, "results.json"))["runs"]
                        if r.get("withheld") is True and r["mode"] == "skip" and not r.get("baseline")}
    for case in old["cases"]:
        if not (case["kind"] == "transfer" and case["id"] in withheld and
                not inside(trial, "packets/" + case["id"] + ".zip").exists()):
            seen.add(task_key(case, old))
        if (plan and case["id"] not in plan["focus"] and case["kind"] != "transfer") or case["id"] in last.get("losses", []):
            keep[test_key(case, old)] = case["id"]
    return dict(seen=sorted(seen), protected=keep, last=last)


def previous_info(previous):
    trial = current(previous)
    if not trial or not inside(trial, "receipt.json").exists():
        return None
    result = status(previous)
    if result["action"] not in {"deliver", "inspect", "repair"}:
        return None
    lock = load(inside(trial, "lock.json"))
    old = lock["inputs"]
    return dict(trial=trial.name, state=result["state"], started=old["brief"]["started"],
                target=old["brief"].get("target") or "未标注", files=old["files"],
                cases={c["id"]:test_key(c, old) for c in old["cases"]}, history=trial_memory(trial, lock))


def start(a):
    check_name(a.name)
    need(1 <= a.rounds <= 5, "rounds must be in 1..5")
    need(1 <= a.days <= 3650, "days must be in 1..3650")
    topic = (a.topic if a.topic is not None else Path(a.topic_file).read_text("utf-8-sig")).strip()
    need(topic, "topic is empty")
    root = Path(a.root or "outputs/Skill-RSI/runs").resolve()
    # Continue existing pre-rename projects without moving their evidence or changing explicit roots.
    if a.root is None and not (root / a.name).exists():
        for prior_root in ("Skill-Factory", "Skill-Foundry"):
            original = (Path("outputs") / prior_root / "runs").resolve()
            if (original / a.name / "brief.json").is_file():
                root = original
                break
    base = original = None
    if a.baseline:
        source = skill_folder(a.baseline)
        need(not root.is_relative_to(source), "put the workspace outside the original skill")
        check_name(source.name)
        original = read_candidate(source, source.name)
        base = dict(name=source.name, digest=sha(canonical(manifest(original))))
    root.mkdir(parents=True, exist_ok=True)
    n, prev = 1, None
    while True:
        p = inside(root, a.name if n == 1 else f"{a.name}-r{n}")
        if not p.exists():
            break
        prev, n = p, n + 1
    prior = None
    reason = "explicit" if a.refresh else None
    if prev:
        old = brief(prev)
        need(old["name"] == a.name, "name collision")
        if not a.refresh:
            need(old["topic"] == topic and old["days"] == a.days, "previous project has another scope; choose a new name or --refresh")
            need(not base or base == old.get("baseline"), "different baseline; use --refresh --baseline")
            latest = status(prev)
            if latest.get("state") not in {"tested", "draft"}:
                return latest
            if a.target and old.get("target") != a.target:
                reason = "target changed"
            elif old["started"][:10] != now()[:10]:
                reason = "new date"
            else:
                return latest
        try:
            prior = previous_info(prev)
        except (ValueError, KeyError, OSError, TypeError):
            # An explicit fresh start must remain possible when an older record is incomplete.
            prior = None
    b = dict(schema=1, version=VERSION, name=a.name, topic=topic, keywords=a.keywords, target=a.target,
             days=a.days, started=now(), previous=prev.name if prev else None, refresh_reason=reason, prior=prior)
    b["round_limit"] = a.rounds
    if base:
        b["baseline"] = base
    elif prev and not a.refresh and old.get("baseline"):
        need(False, "repeat --baseline when starting a new comparison")
    search_plan = plan(b)
    p.mkdir()
    (p / "candidate" / a.name).mkdir(parents=True)
    (p / "trials").mkdir()
    if original:
        for rel, content in original.items():
            write(p / "baseline" / base["name"] / rel, content)
    write(p / "brief.json", b)
    write(p / "search.md", search_plan)
    evidence = dict(search=[], sources=[], decisions=[], gaps=[])
    if base:
        evidence["experiment"] = dict(change="", focus=[])
    write(p / "evidence.json", evidence)
    write(p / "cases.json", [])
    return status(p)


def brief(p):
    b = load(inside(p, "brief.json"))
    need(isinstance(b, dict) and b.get("schema") == 1, "not a Skill RSI project")
    check_name(b["name"])
    return b


def indexed(rows, label):
    need(isinstance(rows, list), f"{label} must be an array")
    out = {}
    for r in rows:
        need(isinstance(r, dict) and string(r.get("id")) and re.fullmatch("[a-zA-Z0-9_-]{1,48}", r["id"]), f"invalid {label} ID")
        need(r["id"] not in out, f"duplicate {label} {r['id']}")
        out[r["id"]] = r
    return out


def fields(r, *names):
    need(isinstance(r, dict), "expected an object")
    for k in names:
        need(string(r.get(k)), f"missing {k} in {r.get('id','record')}")


def label_url(s):
    u = urlsplit(s)
    need(u.scheme in {"http", "https"} and u.hostname and not u.username and not u.password
         and not re.search(r'[\s<>\\]', s), "use a clean public link or a local source")
    need(not re.search(r"(?i)[?&](?:token|access_token|auth|key|signature|xsec_token|api_key|x-amz-signature)=", s),
         "remove private link parameters")
    host = u.netloc.lower().removeprefix("www.")
    host = "x.com" if host in {"twitter.com", "mobile.twitter.com"} else host
    path = u.path.rstrip("/")
    if host == "x.com" and (m := re.search(r"/(?:status|article)/(\d+)", path)):
        path = "/status/" + m[1]
    if host == "xiaohongshu.com" and (m := re.search(r"/(?:explore|search_result)/([a-f0-9]{24})$", path, re.I)):
        return "https://xiaohongshu.com/explore/" + m[1].lower()
    query = "&".join(k for k in u.query.split("&") if not re.match(r"(utm_\w+|s|t|ref|fbclid|gclid)=", k))
    return urlunsplit(("https", host, path, query, ""))


def review(b, evidence, cases):
    e = evidence
    need(isinstance(e, dict) and isinstance(e.get("search"), list) and e["search"], "record where you searched, including gaps")
    for r in e["search"]:
        fields(r, "where", "how", "query", "note")
        need(r["how"] in CHANNELS, "search.how should be " + "/".join(CHANNELS))
    need(isinstance(e.get("gaps"), list) and all(map(string, e["gaps"])), "gaps must be a list of notes")
    ids = indexed(cases, "case")
    for c in cases:
        fields(c, "kind", "prompt")
        need(c["kind"] in {"normal", "edge", "negative", "transfer"}, "unknown case kind")
        checks = c.get("checks")
        need(isinstance(checks, list) and checks and all(map(string, checks)) and len(set(checks)) == len(checks),
             f"{c['id']}: list distinct observable checks")
        if "exact" in c:
            need(len(checks) == 1 and string(c["exact"]) and len(c["exact"].encode()) <= 16384,
                 "exact needs one check and one nonempty UTF-8 target up to 16 KiB")
    need({"normal", "edge", "negative"} <= {c["kind"] for c in cases}, "cover normal, edge and negative prompts")
    if b.get("baseline") or "experiment" in e:
        plan = e.get("experiment")
        need(isinstance(plan, dict), "set experiment.change and experiment.focus in evidence.json")
        fields(plan, "change")
        focus = plan.get("focus")
        candidates = {k for k, c in ids.items() if c["kind"] in {"normal", "edge"}}
        need(isinstance(focus, list) and focus and all(string(k) for k in focus)
             and len(focus) == len(set(focus)) and set(focus) < candidates,
             "experiment.focus must name distinct normal or edge cases; reserve at least one as a control")
    sources = indexed(e.get("sources"), "source")
    end = date.fromisoformat(b["started"][:10])
    first = end - timedelta(days=b["days"] - 1)
    recent, origins, seen, warnings = [], set(), {}, []
    for s in sources.values():
        fields(s, "who", "origin", "kind", "at", "note")
        need(s["kind"] in KINDS, "unknown source kind")
        local = s["kind"] == "local"
        if not local:
            fields(s, "url")
            key = label_url(s["url"])
            need(key not in seen, f"same source {s['id']} / {seen.get(key)}; merge and cite its distinct sections")
            seen[key] = s["id"]
        if s.get("date") is not None:
            d = date.fromisoformat(s["date"])
            need(d <= datetime.now().astimezone().date(), f"future source {s['id']}")
            fields(s, "event")
            if first <= d <= end and not local and s["kind"] != "lead":
                recent.append(s["id"])
        if s["kind"] not in {"lead", "local"}:
            origins.add(s["origin"].strip().casefold())
    need(isinstance(e.get("decisions"), list) and e["decisions"], "record decisions")
    adopted = set()
    for item in e["decisions"]:
        fields(item, "rule", "route", "why")
        route, refs = item["route"], item.get("from")
        need(route in ROUTES and isinstance(refs, list) and all(k in sources for k in refs), "invalid decision route or origin")
        need(isinstance(item.get("tests", []), list) and all(i in ids for i in item.get("tests", [])),
             "use existing test IDs in each decision")
        if route in {"core", "reference", "script"}:
            need(any(sources[k]["kind"] != "lead" for k in refs), "a lead alone cannot support an adopted rule; use probe or identify local evidence")
            need(item.get("tests"),
                 "link each retained rule to an existing test ID")
            adopted.update(k for k in refs if sources[k]["kind"] != "lead")
    kinds = {sources[k]["kind"] for k in adopted}
    if "practice" not in kinds:
        warnings.append("保留项缺少可定位的一手实践，不能推断业内在用。")
    if not any(s["kind"] == "skill" for s in sources.values()):
        warnings.append("没有核对到现成技能原文。")
    if not recent:
        warnings.append("未核实近期有日期的非线索材料，不能称为近期新做法。")
    if len(origins) < 2:
        warnings.append("外部原始出处不足两组，不能据此声称业内共识。")
    if not any(x["route"] in {"drop", "probe"} for x in e["decisions"]):
        warnings.append("未记录舍弃或待验证项，请检查有无重复、冲突或冗余。")
    retained = {sources[k]["origin"].strip().casefold() for k in adopted if sources[k]["kind"] != "local"}
    return dict(origins=len(origins), recent=recent, warnings=warnings, retained_origins=len(retained),
                retained_recent=[k for k in recent if k in adopted],
                anchored="practice" in kinds, local_basis="local" in kinds)


def read_candidate(folder, name):
    """Package only the skill, never trial data or downloaded inputs."""
    plain(folder)
    files, size = {}, 0
    for base, dirs, names in os.walk(folder, onerror=raise_error):
        for file in sorted(dirs + names):
            p = Path(base) / file
            rel = p.relative_to(folder).as_posix()
            plain(p)
            if file == "__pycache__":
                if file in dirs:
                    dirs.remove(file)
                continue
            need(safe_part(file) and not file.startswith(".") and not file.lower().endswith(
                (".pfx", ".key", ".pem", ".env", ".kdbx", ".p12", ".exe", ".dll", ".pyc", ".zip")),
                f"unexpected file in candidate: {rel}")
            need(rel == "SKILL.md" or rel.split("/")[0] in {"scripts", "references", "assets", "agents"},
                 f"keep only the skill in candidate, move {rel} outside it")
            need(rel == "SKILL.md" or file.casefold() != "skill.md", f"nested skill entry: {rel}")
            if file in dirs:
                continue
            need("/" in rel or rel == "SKILL.md", f"resource must be in a subdirectory: {rel}")
            need(p.is_file() and p.stat().st_nlink == 1, f"expected a regular file: {rel}")
            size += p.stat().st_size
            need(size <= 48 * 1024 * 1024 and len(files) < 1024, "keep large datasets and downloads outside the skill")
            data = p.read_bytes()
            need(not re.search(rb"-----BEGIN (?:OPENSSH |RSA |EC |DSA )?PRIVATE KEY-----|(?:github_pat_|ghp_|sk-proj-)[a-zA-Z0-9_-]{24,}", data),
                 f"possible private credential in {rel}")
            files[rel] = data
    need(len({k.casefold() for k in files}) == len(files), "case-insensitive filename collision")
    need("SKILL.md" in files, "write candidate/<name>/SKILL.md")
    text = files["SKILL.md"].decode("utf8").replace("\r\n", "\n")
    header = re.match(r"\A---\n(.*?)\n---(?:\n|$)(.*)\Z", text, re.S)
    need(header and header[2].strip(), "add YAML frontmatter and a nonempty body")
    head = header[1]
    props = {}
    for key in ("name", "description"):
        v = re.findall("^" + key + r":[ \t]*(.*)$", head, re.M)
        need(len(v) == 1, f"provide a single-line {key}")
        props[key] = v[0].strip().strip("\"'")
    desc = props["description"]
    need(props["name"] == name and 1 <= len(desc.strip()) <= 1024 and desc not in {">", "|"} and not set("<>") & set(desc),
         "verify skill name and description")
    raw_desc = re.search(r"^description:[ \t]*(.*)$", head, re.M)[1].strip()
    if raw_desc.startswith(("'", '"')):
        need(len(raw_desc) >= 2 and raw_desc[-1] == raw_desc[0], "unclosed description quotes")
    else:
        need(raw_desc.casefold() not in {"true", "false", "yes", "no", "null", "on", "off", "~"}
             and not re.match(r"^(?:[\[\]{}#&*!|>@%]|-(?:\s|$))", raw_desc),
             "write a text description, quoting YAML special values")
    try:
        import yaml
    except ImportError:
        if not raw_desc.startswith(("'", '"')):
            need(not re.search(r":(?:[ \t]|$)", raw_desc), "quote description containing a colon")
    else:
        try:
            parsed = yaml.safe_load(head)
        except yaml.YAMLError as e:
            raise ValueError("invalid SKILL.md frontmatter") from e
        need(isinstance(parsed, dict) and parsed.get("name") == name and string(parsed.get("description")), "invalid YAML values")
    need(not re.search(r"(?im)^\s*\[TODO[:\]]", text), "replace scaffold placeholders")
    for rel, data in files.items():
        if rel.endswith(".py"):
            compile(data, rel, "exec")
        if rel.endswith(".md"):
            for target in re.findall(r"\]\(([^) \n]+)\)", data.decode("utf-8-sig")):
                target = target.split("#", 1)[0]
                if target and not target.startswith(("https://", "http://", "mailto:")):
                    base = folder / rel
                    loc = (base.parent / target).resolve()
                    need(loc.is_relative_to(folder.resolve()) and loc.relative_to(folder.resolve()).as_posix() in files,
                         f"broken or nonportable link in {rel}: {target}")
    return files


def raise_error(err):
    raise err


def manifest(files):
    return {k: sha(v) for k, v in sorted(files.items())}


def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def materials(p, cases):
    result = {}
    for c in cases:
        refs = c.get("files", [])
        need(isinstance(refs, list) and all(map(string, refs)), "case files must be a list of relative input paths")
        for rel in refs:
            need(rel.split("/")[0].casefold() not in {"trials", "candidate"}, "keep original test input outside candidate and trials")
            source = inside(p, rel)
            need(source.is_file(), f"missing input file: {rel}")
            if rel not in result:
                result[rel] = file_hash(source)
    return result


def data(p):
    b = brief(p)
    e = load(inside(p, "evidence.json"))
    c = load(inside(p, "cases.json"))
    summary = review(b, e, c)
    if b.get("baseline"):
        baseline_copy(p, b["baseline"])
    folder = inside(p, "candidate/" + b["name"])
    files = read_candidate(folder, b["name"])
    meta = dict(brief=b, evidence=e, cases=c, files=manifest(files))
    extra = materials(p, c)
    if extra:
        meta["materials"] = extra
    for kind, path in (("reference", "references/"), ("script", "scripts/")):
        if any(d["route"] == kind for d in e["decisions"]):
            need(any(k.startswith(path) for k in files), f"decision {kind} has no resource in {path}")
    return meta, files, summary


def current(p):
    trials = inside(p, "trials")
    items = sorted(t for t in trials.iterdir() if re.fullmatch(r"t\d{4}", t.name))
    if items:
        plain(items[-1])
        return items[-1]


def verify(t, metadata):
    lock = load(inside(t, "lock.json"))
    need(lock["inputs"] == metadata, "evidence, cases or candidate changed; freeze again and retest")
    need(lock["digest"] == record_key(metadata, lock.get("history")), "lock mismatch")
    name = metadata["brief"]["name"]
    actual = read_candidate(inside(t, "snapshot/" + name), name)
    need(manifest(actual) == metadata["files"], "trial snapshot changed; inspect the discrepancy, then freeze --retest")


def commit_trial(stage, target):
    """Windows indexers may briefly hold a just-written file. Never replace an existing trial."""
    delays = (0.04, 0.12, 0.25, 0.45)
    for attempt in range(len(delays) + 1):
        need(not os.path.lexists(target), "trial already exists, check status before continuing")
        try:
            stage.rename(target)
            return
        except PermissionError as exc:
            if getattr(exc, "winerror", None) not in (5, 32, 33) or attempt == len(delays):
                raise
            time.sleep(delays[attempt])


def freeze(p, retest=False, after_panel=False):
    if not after_panel and not current(p):
        need(not inside(p, "rounds/journal.json").exists(),
             "automatic evaluation started; inspect the journal, use --refresh for a new comparison")
    content, files, warnings = data(p)
    name = content["brief"]["name"]
    latest = current(p)
    if latest and not retest and load(inside(latest, "lock.json"))["inputs"] == content:
        # Status verifies the snapshot and any sealed artifacts before we reuse it.
        return dict(status(p), skill=str(latest / "snapshot" / name), reused=True)
    num = int(latest.name[1:]) + 1 if latest else 1
    need(num < 10000, "too many trials in this project")
    target = inside(p, f"trials/t{num:04d}")
    history = None
    if content["evidence"].get("experiment"):
        history = ((content["brief"].get("prior") or {}).get("history") or {})
        if latest:
            history = trial_memory(latest, load(inside(latest, "lock.json")))
    lock = dict(created=now(), inputs=content, digest=record_key(content, history))
    if history is not None:
        lock["history"] = history
        if history.get("last"):
            warnings["last_comparison"] = history["last"]
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / target.name
        for path, payload in files.items():
            write(stage / "snapshot" / name / path, payload)
        (stage / "artifacts").mkdir(parents=True, exist_ok=True)
        write(stage / "lock.json", lock)
        tests = [dict(id=c["id"], mode="", actual="", passed=[], note="", baseline=None) for c in content["cases"]]
        write(stage / "results.json", dict(environment="", comparison="", runs=tests))
        commit_trial(stage, target)
    return dict(project=str(p), action="test", trial=str(target), skill=str(target / "snapshot" / name),
                results=str(target / "results.json"), reused=False, **warnings)


def packet(p, case_id):
    """Make a portable question, without either skill, the evaluation rubric or past answers."""
    inputs, _, _ = data(p)
    t = current(p)
    need(t, "freeze before exporting a task")
    verify(t, inputs)
    cases = indexed(inputs["cases"], "case")
    need(case_id in cases, "select a frozen case ID")
    case = cases[case_id]
    payload = {"TASK.txt": case["prompt"].encode("utf8")}
    total = 0
    for rel in case.get("files", []):
        need(rel.startswith("inputs/"), "packet exports only registered files in inputs/")
        src = inside(p, rel)
        total += src.stat().st_size
        need(total <= 48 * 1024 * 1024 and len(payload) < 1024, "packet too large; use verified originals directly")
        content = src.read_bytes()
        need(sha(content) == inputs["materials"][rel], "input changed while exporting")
        payload[rel] = content
    need(len({k.casefold() for k in payload}) == len(payload), "case-insensitive packet collision")
    blob = pack(payload, "task")
    dest = inside(t, "packets/" + case_id + ".zip")
    if dest.exists():
        need(file_hash(dest) == sha(blob), "existing packet differs; inspect before proceeding")
    else:
        write(dest, blob)
    return dict(packet=str(dest), sha256=sha(blob), files=len(payload),
                scope="Local only. Check task and input contents for hints or private data. Provide the skill separately.")


def projects(root=None):
    """List local briefs without opening trial files or choosing between revisions."""
    roots = ([Path(root).expanduser()] if root else
             [Path("outputs") / name / "runs" for name in ("Skill-RSI", "Skill-Fusion", "Skill-Factory", "Skill-Foundry")])
    rows, skipped = [], []
    for base in roots:
        if not base.exists():
            continue
        plain(base)
        for folder in sorted(base.iterdir(), key=lambda p: p.name.casefold()):
            try:
                plain(folder)
                if not folder.is_dir():
                    continue
                entry = inside(folder, "brief.json")
                if not entry.is_file():
                    continue
                b = brief(folder)
                rows.append(dict(project=str(folder.resolve()), name=b["name"], started=b["started"]))
            except (KeyError, OSError, ValueError, TypeError):
                skipped.append(str(folder.absolute()))
    return dict(projects=rows, skipped=skipped)


def skill_folder(path):
    """Resolve an explicit path or a unique local skill name. Never scan arbitrary directories."""
    raw = os.fspath(path)
    folder = Path(raw).expanduser().absolute()
    if SLUG.fullmatch(raw):
        check_name(raw)
        roots = (Path.cwd(), Path.cwd() / ".agents/skills", Path(__file__).absolute().parents[2])
        matches = []
        for base in roots:
            item = base / raw
            if (item / "SKILL.md").is_file() and not any(item.samefile(x) for x in matches):
                matches.append(item)
        need(len(matches) <= 1, "ambiguous skill name, use an explicit path: " +
             " | ".join(str(x) for x in matches))
        if matches:
            folder = matches[0]
    if folder.name == "SKILL.md" and folder.is_file():
        plain(folder)
        folder = folder.parent
    entry = folder / "SKILL.md"
    need(folder.is_dir() and entry.is_file(), "expected a skill folder or its SKILL.md, or a unique installed name")
    plain(folder)
    plain(entry)
    return folder.resolve()


def locate_skills(paths):
    folders = []
    for path in paths:
        folder = skill_folder(path)
        need(not any((folder / "SKILL.md").samefile(f / "SKILL.md") for f in folders),
             "same skill supplied more than once, select distinct sources")
        folders.append(folder)
    return dict(skills=[str(f) for f in folders])


def check_skill(path):
    """Run our conservative packaging checks without executing any code from the skill."""
    folder = skill_folder(path)
    check_name(folder.name)
    files = read_candidate(folder, folder.name)
    return dict(skill=folder.name, files=len(files), packaging="pass", behavior="untested")


def project_status(project=None):
    """An explicit path wins. A bare name may denote multiple saved revisions."""
    if project is not None:
        raw = os.fspath(project)
        need(string(raw), "provide a project name or path")
        path = Path(raw).expanduser()
        if raw != path.name or raw in {".", ".."}:
            return status(path.resolve())
    listing = projects()
    rows = listing["projects"]
    if project is not None:
        rows = [r for r in rows if raw in {r["name"], Path(r["project"]).name}]
        if (path / "brief.json").is_file() and not any(path.samefile(r["project"]) for r in rows):
            plain(path)
            b = brief(path)
            rows.append(dict(project=str(path.resolve()), name=b["name"], started=b["started"]))
    if len(rows) == 1 and (project is not None or not listing["skipped"]):
        return status(Path(rows[0]["project"]))
    return dict(action="choose" if rows else "locate", projects=rows, skipped=listing["skipped"])


def trial_progress(t, cases):
    """Count complete records separately from actual runs. Never infer that checks passed."""
    results = load(inside(t, "results.json"))
    recorded, performed, pending = [], [], []
    runs = indexed(results["runs"], "run")
    need(set(runs) == {c["id"] for c in cases}, "each frozen case needs exactly one record")
    for case in cases:
        key = case["id"]
        run = runs[key]
        try:
            fields(run, "note")
            mode, _ = measure(t, run, case, {})
        except (KeyError, TypeError, ValueError, OSError):
            pending.append(key)
            continue
        recorded.append(key)
        if mode in {"session", "isolated"} and run["actual"].startswith("@"):
            performed.append(key)
    return dict(total=len(cases), recorded=len(recorded), executed=len(performed), pending=pending)


def status(p):
    b = brief(p)
    e = load(inside(p, "evidence.json"))
    c = load(inside(p, "cases.json"))
    out = dict(project=str(p), name=b["name"], started=b["started"], previous=b["previous"],
               candidate=str(p / "candidate" / b["name"]), plan=str(p / "search.md"), action="research")
    out["round_limit"] = b.get("round_limit", 3)
    if b.get("baseline"):
        out["baseline"] = str(baseline_copy(p, b["baseline"]))
        out["baseline_digest"] = b["baseline"]["digest"]
    if b.get("target"):
        out["target"] = b["target"]
    if b.get("previous"):
        out.update(refresh_reason=b.get("refresh_reason"), prior_trial=(b.get("prior") or {}).get("trial"))
        last = (b.get("prior") or {}).get("history", {}).get("last")
        if last:
            out["last_comparison"] = last
    if not isinstance(e, dict) or not e.get("search"):
        return out
    if not e.get("decisions") or not c:
        return dict(out, action="design")
    out.update(review(b, e, c))
    if not inside(p, "candidate/" + b["name"] + "/SKILL.md").exists():
        return dict(out, action="build")
    inputs, files, _ = data(p)
    t = current(p)
    if t is None or load(inside(t, "lock.json"))["inputs"] != inputs:
        if t is None and inside(p, "rounds/journal.json").is_file():
            return panel_hold(p, out)
        return dict(out, action="freeze")
    verify(t, inputs)
    out.update(trial=str(t), results=str(t / "results.json"), action="test",
               progress=trial_progress(t, inputs["cases"]))
    last = load(inside(t, "lock.json")).get("history", {}).get("last")
    if last:
        out["last_comparison"] = last
    sealed = inside(t, "receipt.json")
    if not sealed.exists():
        if inside(t, "rounds/journal.json").is_file():
            return panel_hold(t, out)
        if t.name == "t0001" and inside(p, "rounds/journal.json").is_file():
            return panel_hold(p, out)
    if sealed.exists():
        receipt = load(sealed)
        for k, digest in receipt["digests"].items():
            f = inside(t, k)
            need(f.is_file() and file_hash(f) == digest, f"changed after finish: {k}; inspect the discrepancy, then freeze --retest")
        out.update(receipt["result"])
        # Earlier versions only blocked contradictory scores for two isolated runs.
        # Surface old contradictions on read without modifying historical evidence.
        if out.get("state") in {"tested", "draft"}:
            issues = []
            for row in load(inside(t, "results.json"))["runs"]:
                baseline = row.get("baseline")
                if baseline and score_conflict(row, baseline, receipt["digests"]):
                    issues.append(row["id"] + " / " + SCORE_CONFLICT)
            if issues:
                out.update(state="revise", action="repair", failures=issues)
                out.pop("zip", None)
                out.pop("sha256", None)
        # Receipts remain usable if the entire project is moved.
        out["report"] = str(t / "REPORT.md")
        if "zip" in out:
            archive = [k for k in receipt["digests"] if "/" not in k and k.endswith(".zip")]
            need(len(archive) == 1, "ambiguous package in receipt")
            out["zip"] = str(inside(t, archive[0]))
    return out


def exact_match(text, target):
    def normalized(value):
        return value.replace("\r\n", "\n").removesuffix("\n")
    return normalized(text) == normalized(target)


def measure(t, run, c, artifacts):
    mode, actual, passed = run["mode"], run["actual"], run["passed"]
    need(mode in MODE and isinstance(passed, list), f"{c['id']}: verify test mode and passed")
    need(string(actual), f"{c['id']}: record actual outcome, file or reason to skip")
    if mode == "skip":
        need(not passed, "a skipped run cannot pass checks")
    else:
        need(len(passed) == len(c["checks"]) and all(isinstance(b, bool) for b in passed),
             f"{c['id']}: record one true/false per check")
    if actual.startswith("@"):
        rel = actual[1:]
        need(rel.startswith("artifacts/"), "put observed output under the trial's artifacts/ directory")
        f = inside(t, rel)
        need(f.is_file() and f.stat().st_size, f"missing test artifact {rel}")
        artifacts[rel] = file_hash(f)
    if mode != "skip" and "exact" in c:
        need(actual.startswith("@") and f.stat().st_size <= 16384, "exact requires a saved text file up to 16 KiB")
        need(passed == [exact_match(f.read_bytes().decode("utf-8-sig"), c["exact"])],
             f"{c['id']}: recorded grade differs from the local exact check")
    return mode, passed


SCORE_CONFLICT = "两边产物内容相同但判分冲突，须复查依据"


def score_conflict(r, baseline, artifacts):
    if "skip" in (r["mode"], baseline["mode"]) or r["passed"] == baseline["passed"]:
        return False
    a, b = r["actual"], baseline["actual"]
    if not (a.startswith("@") and b.startswith("@")):
        return False
    return a[1:] in artifacts and artifacts[a[1:]] == artifacts.get(b[1:])


def pair_issue(r, baseline, artifacts):
    if score_conflict(r, baseline, artifacts):
        return SCORE_CONFLICT
    if r["mode"] != "isolated" or baseline["mode"] != "isolated":
        return "两边未都独立执行"
    if not (r["actual"].startswith("@") and baseline["actual"].startswith("@")):
        return "未留两份可回读产物"
    if artifacts[r["actual"][1:]] == artifacts[baseline["actual"][1:]]:
        return "产物相同，不据此断言独立增益"
    if r.get("same_conditions") is not True:
        return "未明确核对两边题面、环境、工具、预算和判据"
    return None


def evaluate(t, inputs, res):
    fields(res, "environment", "comparison")
    ids, failures, paired, artifacts = indexed(res["runs"], "run"), [], [], {}
    live, skipped, checked = set(), [], []
    execution, limited, excluded, routing = set(), [], [], {}
    need(set(ids) == {c["id"] for c in inputs["cases"]}, "each frozen case needs exactly one record, including skips")
    for c in inputs["cases"]:
        key = c["id"]
        r = ids[key]
        fields(r, "note")
        mode, values = measure(t, r, c, artifacts)
        if r.get("withheld"):
            need(r["withheld"] is True and c["kind"] == "transfer" and mode == "skip"
                 and not r.get("baseline") and not r["actual"].startswith("@")
                 and not inside(t, "packets/" + key + ".zip").exists(),
                 "only a skipped transfer task with no packet or prior output can be withheld")
        saved = r["actual"].startswith("@")
        if mode in {"isolated", "session"} and saved:
            live.add(c["kind"])
            execution.add(key)
        elif mode == "script" and saved:
            execution.add(key)
        elif mode == "skip":
            skipped.append(key)
        else:
            limited.append(key)
        for i, v in enumerate(values):
            if not v:
                failures.append(key + " / " + c["checks"][i])
        # Only an observed routing record, separate from a quality verdict, can support this claim.
        selection = r.get("selection", "unknown")
        need(selection in {"explicit", "auto", "bypass", "unknown"}, "unknown selection")
        if selection in {"auto", "bypass"}:
            trace = r.get("trace", "")
            need(key in execution and mode != "script" and isinstance(trace, str) and trace.startswith("@artifacts/"),
                 f"{key}: observed routing needs execution and a trace file")
            rel = trace[1:]
            file = inside(t, rel)
            need(file.is_file() and file.stat().st_size, f"missing selection trace {rel}")
            artifacts[rel] = file_hash(file)
            routing[key] = selection
            if (selection == "auto") == (c["kind"] == "negative"):
                failures.append(key + " / 客户端选择与预期不符")
        baseline = r.get("baseline")
        if baseline is not None:
            _, scores = measure(t, baseline, c, artifacts)
            issue = pair_issue(r, baseline, artifacts)
            if issue:
                excluded.append(key + " / " + issue)
                if issue == SCORE_CONFLICT:
                    failures.append(key + " / " + issue)
            else:
                paired.append(dict(id=key, gain=sum(a and not b for a, b in zip(values, scores)),
                                   loss=sum(b and not a for a, b in zip(values, scores)), checks=len(values)))
        checked.append((c, r))
    uncovered = []
    for n, d in enumerate(inputs["evidence"]["decisions"], 1):
        if d["route"] not in {"core", "script", "reference"}:
            continue
        covered = [k for k in d["tests"] if k in execution and
                   (d["route"] == "script" or ids[k]["mode"] != "script")]
        if not covered:
            uncovered.append(n)
    return dict(pairs=paired, failures=failures, skipped=skipped, unverified=limited,
                unpaired=excluded, selection=routing, uncovered=uncovered,
                practiced={"normal", "edge", "negative"} <= live), artifacts, checked


def compare_versions(t, inputs, checked, stats, state, history, digests):
    """A release recommendation is separate from absolute acceptance and never installs anything."""
    plan = inputs["evidence"].get("experiment") or {}
    base = inputs["brief"].get("baseline")
    if not (plan or base or any(r.get("baseline") for _, r in checked)):
        return None
    cases = {c["id"]: c for c, _ in checked}
    focus = plan.get("focus", [])
    transfer = [k for k, c in cases.items() if c["kind"] == "transfer"]
    stable = [k for k in cases if k not in focus and k not in transfer]
    protected = history.get("protected", {})
    present = {test_key(c, inputs) for c in cases.values()}
    missing = sorted({label for token, label in protected.items() if token not in present})
    tags = {k: task_key(c, inputs) for k, c in cases.items()}
    seen = set(history.get("seen", [])) | {tags[k] for k in stable + focus}
    fresh = []
    for k in transfer:
        if tags[k] not in seen:
            fresh.append(k)
            seen.add(tags[k])
    pairs = {p["id"]: p for p in stats["pairs"]}
    wins, ties, losses, uncertain, reused = [], [], [], [], []
    artifacts, winning_outputs = {}, set()
    for c, r in checked:
        k, old = c["id"], r.get("baseline")
        if k in pairs:
            data = pairs[k]
            if data["loss"]:
                losses.append(k)
            elif data["gain"]:
                wins.append(k)
                signature = tuple(digests[x["actual"][1:]] for x in (r, old))
                if signature in winning_outputs:
                    reused.append(k)
                winning_outputs.add(signature)
            else:
                ties.append(k)
        elif (old and r["mode"] == old["mode"] == "isolated" and r.get("same_conditions") is True
              and r["passed"] == old["passed"] and all(x["actual"].startswith("@") for x in (r, old))
              and not inside(t, r["actual"][1:]).samefile(inside(t, old["actual"][1:]))):
            # Equal bytes in two distinct saved files can be a tie, never a win.
            ties.append(k)
        else:
            uncertain.append(k)
            continue
        for row in (r, old):
            info = inside(t, row["actual"][1:]).stat()
            token = info.st_dev, info.st_ino
            if token in artifacts and artifacts[token] != k:
                reused.append(k)
            artifacts[token] = k

    def decide(decision, reason, next_step):
        return dict(decision=decision, reason=reason, next=next_step, wins=wins, ties=ties, losses=losses,
                    uncertain=uncertain, reused=sorted(set(reused)), focus=focus, stable=stable,
                    transfer=transfer, fresh=fresh, missing=missing)

    keep, wait = "keep_baseline", "inconclusive"
    if losses:
        return decide(keep, "旧版能通过的检查出现退步", "先修复退步项，再重跑原题和新题。")
    if stats["failures"]:
        return decide(wait, "候选未通过或判分冲突", "回读失败项和两边的产物，修复或纠正判分。")
    if state != "tested" or uncertain or reused:
        return decide(wait, "对照不完整或证据不足", "补齐同条件的独立试做，每题每边单独保存产物。")
    if missing:
        return decide(wait, "上轮保留题缺失或判据有变化", "恢复原题、判据与附件后重测。")
    if not wins:
        return decide(keep, "可比题全部持平", "保留简单版本。有新失败样例时再试。")
    if not base or not plan:
        return decide(wait, "未固定旧版或未预先指定改进目标", "下一轮先登记原版和本次要修的题。")
    if base["digest"] == sha(canonical(inputs["files"])):
        return decide(wait, "两个技能包内容相同", "先核实版本，再排查执行波动。")
    if not {tags[k] for k in stable if cases[k]["kind"] != "negative"}.difference(tags[k] for k in focus):
        return decide(wait, "保留题与要修的题使用了相同输入", "单独选一道正常使用时原本就能做对的题。")
    if not set(focus).intersection(wins):
        return decide(wait, "要修的问题还没解决", "复查改动是否真正解决了原问题。")
    if not set(fresh).intersection(wins):
        return decide(wait, "改善尚未在另一道新题上复现", "保留原题，再加入未参与修改的迁移题做对照。")
    return decide("prefer_candidate", "原问题和新题都有改善，其余检查没有退步", "仅支持本批样本，替换原件仍需用户授权。")


def verdict_lines(summary, plan):
    labels = {"prefer_candidate": "本轮建议采用候选", "keep_baseline": "保留原版", "inconclusive": "暂不能判断"}
    lines = ["", "## 版本建议", "", f"**{labels[summary['decision']]}**　{summary['reason']}。{summary['next']}"]
    if plan:
        lines += ["", "本轮改动　" + md(plan["change"])]
    for key, title in (("focus", "要修的题"), ("stable", "保留题"), ("transfer", "迁移题"), ("fresh", "输入未重复"),
                       ("wins", "改善"), ("ties", "持平"), ("losses", "退步"), ("uncertain", "不可比"),
                       ("reused", "产物重复"), ("missing", "缺失或改过的保留题")):
        if summary[key]:
            lines.append(f"- {title}　{md(', '.join(summary[key]))}")
    lines += ["", "结论取决于执行记录。输入未重复按题面和附件内容识别，不能证明盲测、独立性或普遍优势。未自动替换任何技能。"]
    return lines


def md(value):
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", " ").replace("\r", "").replace("|", r"\|").replace("[", r"\[").replace("]", r"\]")


def describe(inputs, res, counts, stats, checked, state, archive):
    b, e = inputs["brief"], inputs["evidence"]
    label = {"revise": "有失败项，先修复", "draft": "草稿，证据或实测有限", "tested": "本轮抽样通过"}[state]
    lines = ["# " + md(b["topic"]), "", f"**{label}**　{b['name']}　{now()}",
             "", f"本轮记录 {len(e['sources'])} 条材料，按记录归并为 {counts['origins']} 组外部非线索来源。"
             f"保留做法引用其中 {counts['retained_origins']} 组。"
             f"近 {b['days']} 天有明确日期的条目为 {', '.join(counts['recent']) or '无'}，"
             f"其中用于保留做法的有 {', '.join(counts['retained_recent']) or '无'}。日期指下表所列事件，不代表方法首创时间。",
             "", "## 取舍", "", "|去向|动作及适用条件|材料|理由|测试|", "|---|---|---|---|---|"]
    loop = stats["iteration"]
    explanations = dict(round_limit="已达轮次上限", regression="出现新退步，先回看上一轮",
                        no_progress="没有减少失败项", needs_evidence="需要补齐证据",
                        target_met="已完成验收", check_grades="同一产物判分不一致，先核对",
                        development_passed="常规检查已通过，已另测保留的新题",
                        transfer_failed="最终新题出现失败", unchanged="改稿重复",
                        call_limit="剩余请求额度不足以完成下一轮")
    details = ["", "## 迭代记录", "", f"本次第 {loop['round']} 轮，自动上限 {loop['limit']} 轮。"
               + ("按未通过的检查修订后继续。" if loop["proceed"] else explanations.get(loop["reason"], loop["reason"]) + "。")]
    if stats.get("panel"):
        v = stats["panel"]
        details += ["", f"评审模型　{md(' / '.join(v['reviewers'])) or '未调用'}。共 {v['calls']} 次请求，{v['exact']} 道题由本机精确比对。"
                    " [查看每轮产物、评分和模型记录](panel.json)",
                    "模型名由服务返回。不同标识不保证底层权重或判断独立。"]
        if v.get("worker"):
            details.append(f"试做与改稿　{md(v['worker'])}。采用第 {v['selected']} 轮候选进行最终验收。")
    pos = lines.index("## 取舍") - 1
    lines[pos:pos] = details
    if stats.get("verdict"):
        pos = lines.index("## 迭代记录") - 1
        lines[pos:pos] = verdict_lines(stats["verdict"], e.get("experiment"))
    for d in e["decisions"]:
        lines.append(f"|{ROUTES[d['route']]}|{md(d['rule'])}|{md(', '.join(d['from']))}|{md(d['why'])}|{md(', '.join(d.get('tests', [])))}|")
    old = b.get("prior")
    if old:
        changed = [k for k in set(old["files"]) | set(inputs["files"]) if old["files"].get(k) != inputs["files"].get(k)]
        common = [c["id"] for c in inputs["cases"] if test_key(c, inputs) in old["cases"].values()]
        lines.extend(["", "## 与上次版本核对", "",
                      f"上次记录 {md(b['previous'])} / {md(old['trial'])}（{md(old['state'])}）。"
                      f"目标环境从 {md(old['target'])} 到 {md(b.get('target') or '未标注')}。",
                      f"按内容变更、新增或移除的文件共 {len(changed)} 个。"
                      f"题面、检查条件和登记输入与上轮一致的题号为 {md(', '.join(common)) or '无'}。",
                      "这里只比对版本与测试输入。旧成绩不作为本轮同环境的对照。"])
    lines.extend(["", "## 证据与边界", ""])
    for s in e["sources"]:
        title = md(s["who"])
        if s["kind"] != "local":
            title = f"[{title}](<{s['url']}>)"
        date_text = md(s["date"] + " " + s["event"]) if s.get("date") else "日期待核"
        lines.append(f"- **{s['id']}** {title}（{KINDS[s['kind']]}，{date_text}，{md(s['origin'])}）　{md(s['at'])}。{md(s['note'])}")
    lines.extend(["", "## 查过哪里", ""])
    for r in e["search"]:
        lines.append(f"- {md(r['where'])}（{CHANNELS[r['how']]}）　{md(r['query'])}。{md(r['note'])}")
    lines.extend(["", "## 本轮核验", "", md(res["environment"]), "", md(res["comparison"]), ""])
    if not stats["pairs"] and stats.get("verdict", {}).get("ties"):
        lines.append("两边文件内容和判分相同时只记录持平，不计增益。")
    elif not stats["pairs"]:
        lines.append("本轮无成对的独立执行记录。不能据此认定技能优于裸模型或旧版。")
    else:
        lines.append("按执行者确认同条件且有不同产物的独立记录逐项比较。文件摘要不能证明独立性，小样本不代表总体效果。")
        for v in stats["pairs"]:
            lines.append(f"- {v['id']} 共 {v['checks']} 项，新增通过 {v['gain']} 项，退步 {v['loss']} 项。")
    for c, r in checked:
        label = {"normal":"常规任务", "edge":"边界情形", "negative":"相邻请求", "transfer":"迁移试用"}[c["kind"]]
        title = md(c["title"][:90]) if string(c.get("title")) else label
        lines.extend(["", "### " + c["id"] + "　" + title, ""])
        for rel in c.get("files", []):
            lines.append(f"- [测试输入]({quote('../../' + rel)})　{md(rel)} · {inputs['materials'][rel][:12]}")
        for k, x in [("候选", r), ("对照", r.get("baseline"))]:
            if x:
                value = x["actual"]
                observed = "[查看试用产物](" + quote(value[1:]) + ")" if value.startswith("@") else md(value)
                lines.append(f"- {k}（{MODE[x['mode']]}）　{observed}")
                for i, v in enumerate(x["passed"]):
                    lines.append(f"  - {'通过' if v else '失败'}　{md(c['checks'][i])}")
        lines.append("- " + md(r["note"]))
        if c["id"] in stats["selection"]:
            outcome = "选中" if r["selection"] == "auto" else "未选中"
            lines.append(f"- 客户端{outcome}，见[选择记录]({quote(r['trace'][1:])})。")
        elif r.get("selection") == "explicit":
            lines.append("- 显式点名调用，仅核验执行。")
    lines.extend(["", "## 未解决项与范围", ""])
    lines.extend("- " + md(w) for w in counts["warnings"] + e["gaps"] + stats["failures"])
    if stats["skipped"]:
        lines.append("- 未测 " + ", ".join(stats["skipped"]))
    lines.extend("- 未做成对统计 " + md(w) for w in stats["unpaired"])
    if stats["unverified"]:
        lines.append("- 仅静态判断或缺文件产物 " + ", ".join(stats["unverified"]))
    if stats["uncovered"]:
        lines.append("- 暂无执行记录支持的取舍表行号 " + ", ".join(map(str, stats["uncovered"])))
    if not stats["practiced"]:
        lines.append("- 常规、边界、相邻请求尚未都执行并保存产物。")
    if not stats["selection"]:
        lines.append("- 没有客户端自动选择记录，未测隐式触发。")
    lines.extend(["", "程序检查文件、关联与记录完整性。原文理解、同源判断和测试判定由本次执行者负责。静态判断无法证明客户端的实际触发率。", ""])
    if archive:
        lines.extend([f"[本地压缩包]({archive['file']})（仅包含技能）", "", f"SHA-256  {archive['sha256']}", ""])
    return "\n".join(lines)


def pack(files, name):
    data = io.BytesIO()
    with ZipFile(data, "w") as z:
        for key in sorted(files):
            entry = ZipInfo(name + "/" + key, (2025, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(entry, files[key], compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(data) as z:
        need(z.testzip() is None and {p: z.read(name + "/" + p) for p in files} == files, "archive readback mismatch")
    return data.getvalue()


def panel_hold(directory, result):
    journal = inside(directory, "rounds/journal.json")
    record = load(journal)
    return dict(result, action="inspect", panel_state=record["state"],
                calls=len(record["calls"]), journal=str(journal))


def round_plan(t, inputs, stats, state):
    """Guide the host agent. A retry needs a reproducible defect and new work to do."""
    limit = inputs["brief"].get("round_limit", 3)
    need(type(limit) is int and 1 <= limit <= 5, "invalid round limit")
    n = int(t.name[1:])
    previous = inside(t.parent, f"t{n-1:04d}/receipt.json") if n > 1 else None
    reason = "target_met" if state == "tested" else "needs_evidence" if state == "draft" else "repair"
    if reason == "repair":
        if any(SCORE_CONFLICT in msg for msg in stats["failures"]):
            reason = "check_grades"
        elif any(c["kind"] == "transfer" and msg.startswith(c["id"] + " / ")
                 for c in inputs["cases"] for msg in stats["failures"]):
            reason = "transfer_failed"
        elif n >= limit:
            reason = "round_limit"
        elif previous and previous.is_file():
            prior = load(previous)["result"]
            if prior["state"] == "tested" or set(stats["failures"]) - set(prior["failures"]):
                reason = "regression"
            elif set(stats["failures"]) == set(prior["failures"]):
                reason = "no_progress"
    return dict(round=n, limit=limit, proceed=reason == "repair", reason=reason)


def finish(p, panel=None):
    inputs, files, counts = data(p)
    t = current(p)
    need(t, "freeze before running trials")
    verify(t, inputs)
    if inside(t, "receipt.json").exists():
        return status(p)
    if panel is None:
        need(not inside(t, "rounds/journal.json").exists() and
             (t.name != "t0001" or not inside(p, "rounds/journal.json").exists()),
             "panel review in progress or stopped; inspect the journal and explicitly retest")
    res = load(inside(t, "results.json"))
    stats, digests, checked = evaluate(t, inputs, res)
    incomplete = (stats["skipped"] or stats["unverified"] or stats["uncovered"]
                  or not counts["anchored"] or not stats["practiced"])
    state = "revise" if stats["failures"] else "draft" if incomplete else "tested"
    history = load(inside(t, "lock.json")).get("history", {})
    stats["iteration"] = round_plan(t, inputs, stats, state)
    if panel is not None:
        summary = panel["summary"]
        if summary["mode"] == "automatic":
            stats["iteration"] = dict(round=summary["rounds"], limit=summary["limit"],
                                      proceed=False, reason=summary["stop"])
        log = inside(t, "panel.json")
        write(log, panel)
        digests["panel.json"] = file_hash(log)
        stats["panel"] = summary
    verdict = compare_versions(t, inputs, checked, stats, state, history, digests)
    if verdict:
        stats["verdict"] = verdict
    name = inputs["brief"]["name"]
    result = dict(state=state, action="repair" if state == "revise" else "inspect" if state == "draft" else "deliver",
                  report=str(t / "REPORT.md"), **stats)
    archive = None
    if state != "revise":
        path = name + ("-draft" if state == "draft" else "") + ".zip"
        blob = pack(files, name)
        write(inside(t, path), blob)
        digests[path] = sha(blob)
        archive = dict(file=path, sha256=sha(blob))
        result.update(zip=str(t / path), sha256=sha(blob))
    write(inside(t, "REPORT.md"), describe(inputs, res, counts, stats, checked, state, archive))
    for name in ("lock.json", "results.json", "REPORT.md"):
        digests[name] = sha((t / name).read_bytes())
    write(inside(t, "receipt.json"), dict(completed=now(), digests=digests, result=result))
    return status(p)


def cli(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    cmds = parser.add_subparsers(dest="command", required=True)
    init = cmds.add_parser("start", help="create or resume a local workspace")
    init.add_argument("--name", required=True)
    group = init.add_mutually_exclusive_group(required=True)
    group.add_argument("--topic")
    group.add_argument("--topic-file")
    init.add_argument("--keywords", default="", help="public terms only, optionally English | 中文. Never defaults to the topic")
    init.add_argument("--root", help="custom workspace for this skill")
    init.add_argument("--days", type=int, default=14, help="recent local calendar days including today")
    init.add_argument("--rounds", type=int, default=3, help="total attempts for this run, including the first (1 to 5)")
    init.add_argument("--baseline", help="save a validated local skill as a separate comparison copy")
    init.add_argument("--target", help="confirmed target environment or model label, if known")
    init.add_argument("--refresh", action="store_true", help="start a fresh sibling revision, retaining old evidence")
    listing = cmds.add_parser("projects", help="list local projects without selecting or modifying one")
    listing.add_argument("--root", help="scan one custom parent instead of the default runs folders")
    check = cmds.add_parser("check", help="read-only packaging check, does not run the skill")
    check.add_argument("--skill", required=True, help="unique local name, skill directory or SKILL.md path")
    locate = cmds.add_parser("locate", help="resolve distinct skill paths or unique installed names")
    locate.add_argument("--skill", required=True, nargs="+", help="one or more local skill names or paths")
    cmds.add_parser("status", help="read a saved project or list choices").add_argument("--project")
    snapshot = cmds.add_parser("freeze", help="reuse unchanged trials by default")
    snapshot.add_argument("--project", required=True)
    snapshot.add_argument("--retest", action="store_true", help="start a separate trial even on unchanged inputs")
    cmds.add_parser("finish").add_argument("--project", required=True)
    export = cmds.add_parser("packet", help="create a local ZIP of a frozen task without checks or answers")
    export.add_argument("--project", required=True)
    export.add_argument("--case", required=True)
    opts = parser.parse_args(argv)
    if opts.command == "start":
        return start(opts)
    if opts.command == "projects":
        return projects(opts.root)
    if opts.command == "check":
        return check_skill(opts.skill)
    if opts.command == "locate":
        return locate_skills(opts.skill)
    if opts.command == "status":
        return project_status(opts.project)
    project = Path(opts.project).resolve()
    if opts.command == "freeze":
        return freeze(project, retest=opts.retest)
    if opts.command == "packet":
        return packet(project, opts.case)
    return finish(project)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    try:
        result = cli()
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as exc:
        print(json.dumps(dict(action="correct", error=type(exc).__name__, detail=str(exc)[:900]), ensure_ascii=False),
              file=sys.stderr)
        sys.exit(2)
