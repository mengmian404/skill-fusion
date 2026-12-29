"""Offline tests for the public installer. Only temporary user profiles are written."""
import hashlib
import importlib.util
import contextlib
import io
from unittest.mock import patch
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
NAME = "skill-fusion"


def files(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


class Installer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="sf-")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.home = self.base / "新用户 & (demo)!"
        self.pkg = self.base / "安装 包 (v1) & demo!"
        self.home.mkdir()
        self.pkg.mkdir()
        self.env = {k: v for k, v in os.environ.items() if k.upper() in
                    {"WINDIR", "SYSTEMROOT", "COMSPEC", "LANG", "LC_ALL", "PATHEXT"}}
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home),
                        APPDATA=str(self.home / "roaming"), LOCALAPPDATA=str(self.home / "local"),
                        CODEX_HOME=str(self.home / ".codex"), TEMP=str(self.base),
                        TMP=str(self.base), TMPDIR=str(self.base), PATH=str(Path(sys.executable).parent))
        if os.name == "nt":
            self.env["PATH"] += os.pathsep + str(Path(os.environ["SystemRoot"]) / "System32")
        self.src = self.pkg / "skills" / NAME
        self.dst = self.home / ".codex" / "skills" / NAME
        shutil.copytree(ROOT / "skills" / NAME, self.src, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(ROOT / "install.py", self.pkg)
        shutil.copy2(ROOT / "Install-Windows.cmd", self.pkg)

    def launch(self, *args, windows=False, ok=True):
        cmd = [sys.executable, "-I", "-B", "-S", "-X", "utf8", "install.py", *args]
        if windows:
            cmd = [os.environ["ComSpec"], "/d", "/c", "Install-Windows.cmd", "--no-pause", *args]
        result = subprocess.run(cmd, env=self.env, cwd=self.pkg, capture_output=True,
                                timeout=30, stdin=subprocess.DEVNULL)
        log = (result.stdout + result.stderr).decode("utf8", errors="replace")
        self.assertEqual(result.returncode == 0, ok, log)
        self.assertNotIn("Traceback", log)
        if not ok:
            self.assertNotIn("READY", log)
        return log

    def make_legacy(self, alternate=False):
        # A stand-in for a known release, so the suite is fully offline.
        spec = importlib.util.spec_from_file_location("installer", self.pkg / "install.py")
        installer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(installer)
        target = self.home / ".agents" / "skills" / NAME if alternate else self.dst
        shutil.copytree(self.src, target)
        (target / "SKILL.md").write_text("offline legacy example", encoding="utf-8")
        installer.LEGACY = files(target)
        return installer, target

    def upgrade(self, module, check=False):
        log = io.StringIO()
        with patch.dict(os.environ, self.env, clear=True), contextlib.redirect_stdout(log):
            module.install(check)
        return log.getvalue()

    def test_upgrade_backup_and_repeat(self):
        app, target = self.make_legacy()
        before = files(self.home)
        self.assertIn("would upgrade", self.upgrade(app, True))
        self.assertEqual(files(self.home), before)
        self.assertIn("Upgraded", self.upgrade(app))
        self.assertEqual(files(target), files(self.src))
        self.assertIn("Already installed", self.upgrade(app))
        backups = list(target.parent.parent.glob("skill-fusion-backup-1.0.0-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(files(backups[0] / NAME), app.LEGACY)
        self.assertEqual(list(target.parent.iterdir()), [target])

    def test_alternate_upgraded_in_place(self):
        app, target = self.make_legacy(alternate=True)
        self.assertIn("Upgraded", self.upgrade(app))
        self.assertEqual(files(target), files(self.src))
        self.assertFalse(self.dst.exists())

    def test_do_not_upgrade_customized_legacy(self):
        app, target = self.make_legacy()
        (target / "SKILL.md").write_bytes(b"user notes")
        before = files(self.home)
        with self.assertRaises(app.InstallError):
            self.upgrade(app)
        self.assertEqual(before, files(self.home))

    def test_upgrade_refuses_two_active_copies(self):
        app, target = self.make_legacy()
        shutil.copytree(target, self.home / ".agents" / "skills" / NAME)
        before = files(self.home)
        with self.assertRaisesRegex(app.InstallError, "Two existing"):
            self.upgrade(app)
        self.assertEqual(before, files(self.home))

    def test_rollback_failed_rename(self):
        app, target = self.make_legacy()
        old_rename = Path.rename
        before = files(self.home)

        def simulate_lock(path, dest):
            if path.parent.name.startswith(".fusion-stage-"):
                raise PermissionError("busy")
            return old_rename(path, dest)

        with patch.object(Path, "rename", simulate_lock), self.assertRaisesRegex(app.InstallError, "restored"):
            self.upgrade(app)
        self.assertEqual(before, files(self.home))
        self.assertEqual(files(target), app.LEGACY)

    def test_upgrade_preserves_new_copy_on_race(self):
        app, target = self.make_legacy()
        old_rename = Path.rename

        def another_writer(path, dest):
            result = old_rename(path, dest)
            if path == target:
                target.mkdir()
                (target / "SKILL.md").write_bytes(b"new copy")
            return result

        with patch.object(Path, "rename", another_writer), self.assertRaisesRegex(app.InstallError, "Previous copy kept"):
            self.upgrade(app)
        self.assertEqual((target / "SKILL.md").read_bytes(), b"new copy")
        backup = next(target.parent.parent.glob("skill-fusion-backup-1.0.0-*"))
        self.assertEqual(files(backup / NAME), app.LEGACY)

    def test_damaged_new_payload_does_not_move_legacy(self):
        app, _ = self.make_legacy()
        before = files(self.home)
        (self.src / "SKILL.md").write_bytes(b"incomplete")
        with self.assertRaises(app.InstallError):
            self.upgrade(app)
        self.assertEqual(before, files(self.home))

    def test_check_only(self):
        self.assertIn("CHECK OK", self.launch("--check"))
        self.assertFalse(self.dst.parent.exists())

    def test_install_and_repeat(self):
        self.assertIn("READY", self.launch())
        self.assertEqual(files(self.src), files(self.dst))
        before = (self.dst / "SKILL.md").stat().st_mtime_ns
        self.assertIn("Already installed", self.launch())
        self.assertEqual(before, (self.dst / "SKILL.md").stat().st_mtime_ns)
        self.assertEqual(list(self.dst.parent.parent.glob(".fusion-stage-*")), [])
        self.assertEqual(files(self.home), {".codex/skills/skill-fusion/" + k: v for k, v in files(self.src).items()})

    def test_default_location(self):
        self.env.pop("CODEX_HOME")
        self.assertIn("READY", self.launch())
        app = ".agents"
        self.assertEqual(files(self.src), files(self.home / app / "skills" / NAME))

    def test_user_targets_and_repeated_check(self):
        for name, relative in {
            "shared": ".agents/skills", "claude-code": ".claude/skills",
            "cursor": ".cursor/skills", "gemini-cli": ".gemini/skills",
            "github-copilot": ".copilot/skills", "opencode": ".config/opencode/skills",
            "openclaw": ".openclaw/skills",
        }.items():
            with self.subTest(name=name):
                dest = self.home / relative / NAME
                opts = ("--agent", name)
                self.assertIn("would install", self.launch(*opts, "--check"))
                self.assertFalse(dest.exists())
                self.assertIn("READY", self.launch(*opts))
                self.assertEqual(files(dest), files(self.src))
                self.assertIn("already installed", self.launch(*opts, "--check"))
        self.assertFalse(self.dst.exists())

    def test_client_target_independent_of_other_homes(self):
        self.env["CODEX_HOME"] = "relative"
        self.launch("--agent", "claude-code")
        self.assertEqual(files(self.home / ".claude/skills" / NAME), files(self.src))
        self.assertFalse(self.dst.exists())

    def test_custom_skills_root(self):
        parent = self.base / "示例 project" / ".my-agent" / "skills"
        opts = ("--skills-dir", str(parent))
        self.assertIn("would install", self.launch(*opts, "--check"))
        self.assertFalse(parent.exists())
        self.launch(*opts)
        self.assertEqual(files(parent / NAME), files(self.src))
        self.assertEqual(files(self.home), {})
        (parent / NAME / "SKILL.md").write_bytes(b"changed locally")
        before = files(parent)
        self.launch(*opts, ok=False)
        self.assertEqual(files(parent), before)

    def test_reject_invalid_destinations(self):
        self.launch("--skills-dir", "relative", ok=False)
        self.launch("--skills-dir", str(self.dst), ok=False)
        self.launch("--skills-dir", str(self.home), "--agent", "shared", ok=False)
        self.launch("--agent", "unknown", ok=False)
        self.assertEqual(files(self.home), {})

    def test_upgrade_previous_manifest_and_backup(self):
        app, target = self.make_legacy()
        before = files(target)
        app.PREVIOUS = before
        app.LEGACY = {}
        self.assertIn("would upgrade 1.1.0", self.upgrade(app, True))
        self.assertIn("Upgraded 1.1.0", self.upgrade(app))
        backup, = target.parent.parent.glob("skill-fusion-backup-1.1.0-*")
        self.assertEqual(files(backup / NAME), before)
        self.assertEqual(files(target), files(self.src))

    def test_auto_preserves_old_location(self):
        app, target = self.make_legacy()
        self.env.pop("CODEX_HOME")
        self.assertIn("Upgraded", self.upgrade(app))
        self.assertEqual(files(target), files(self.src))
        self.assertFalse((self.home / ".agents").exists())

    def test_custom_codex_home(self):
        self.env["CODEX_HOME"] = str(self.home / "不同位置")
        self.launch()
        self.assertEqual(files(self.src), files(self.home / "不同位置" / "skills" / NAME))
        self.assertFalse(self.dst.exists())

    def test_conflict(self):
        self.dst.mkdir(parents=True)
        (self.dst / "SKILL.md").write_text("My own skill", encoding="utf8")
        before = files(self.home)
        self.assertIn("kept unchanged", self.launch(ok=False))
        self.assertEqual(before, files(self.home))

    def test_alternate_detected(self):
        alt = self.home / ".agents" / "skills" / NAME
        shutil.copytree(self.src, alt)
        self.assertIn("Already installed", self.launch())
        self.assertFalse(self.dst.exists())
        shutil.copytree(self.src, self.dst)
        self.assertIn("Two existing", self.launch(ok=False))

    def test_damaged_payload(self):
        (self.src / "scripts" / "fusion.py").write_bytes(b"damaged")
        self.assertIn("Content differs", self.launch(ok=False))
        self.assertFalse(self.dst.exists())

    def test_missing_payload(self):
        (self.src / "references" / "fit.md").unlink()
        self.assertIn("Missing files", self.launch(ok=False))
        self.assertFalse(self.dst.exists())

    def test_unknown_file(self):
        (self.src / "extra.txt").write_bytes(b"unexpected")
        self.assertIn("Unexpected file", self.launch(ok=False))
        self.assertFalse(self.dst.exists())

    def test_generated_cache_in_destination(self):
        self.launch()
        cache = self.dst / "scripts" / "__pycache__"
        cache.mkdir()
        (cache / "sample.pyc").write_bytes(b"not loaded")
        self.assertIn("Already installed", self.launch())

    def test_local_additions(self):
        self.launch()
        (self.dst / "mine.md").write_bytes(b"personal")
        self.launch(ok=False)
        self.assertEqual((self.dst / "mine.md").read_bytes(), b"personal")

    def test_relative_home_rejected(self):
        self.env["CODEX_HOME"] = "relative"
        self.launch(ok=False)
        self.assertFalse((self.pkg / "relative").exists())

    def test_stock_130_upgrade_keeps_shortcuts(self):
        app, target = self.make_legacy()
        app.V130, app.LEGACY = app.LEGACY, {}
        before = files(target)
        for verb in app.SHORTCUTS:
            folder = target.parent / ("sf-" + verb)
            folder.mkdir()
            (folder / "SKILL.md").write_bytes(app.shortcut_file(verb))
        entries = {p: p.stat().st_mtime_ns for p in target.parent.glob("sf-*/SKILL.md")}
        self.assertIn("would upgrade 1.3.0", self.upgrade(app, True))
        with patch.dict(os.environ, self.env, clear=True), contextlib.redirect_stdout(io.StringIO()):
            app.install(shortcuts=True)
        backup, = target.parent.parent.glob("skill-fusion-backup-1.3.0-*")
        self.assertEqual(files(backup / NAME), before)
        self.assertEqual(files(target), files(self.src))
        self.assertEqual(entries, {p: p.stat().st_mtime_ns for p in target.parent.glob("sf-*/SKILL.md")})

    def test_stock_120_upgrade_keeps_backup(self):
        app, target = self.make_legacy()
        app.V120, app.LEGACY = app.LEGACY, {}
        before = files(target)
        self.assertIn("would upgrade 1.2.0", self.upgrade(app, True))
        self.assertIn("Upgraded 1.2.0", self.upgrade(app))
        backup, = target.parent.parent.glob("skill-fusion-backup-1.2.0-*")
        self.assertEqual(files(backup / NAME), before)
        self.assertEqual(files(target), files(self.src))

    def test_shortcuts_are_opt_in(self):
        self.launch()
        self.assertEqual(list(self.dst.parent.iterdir()), [self.dst])
        self.assertIn("6 to add", self.launch("--check", "--shortcuts"))
        self.assertEqual(list(self.dst.parent.iterdir()), [self.dst])
        self.launch("--shortcuts")
        before = files(self.home)
        self.assertIn("6 unchanged", self.launch("--shortcuts"))
        self.assertEqual(files(self.home), before)
        self.assertEqual(files(self.src), files(self.dst))

    def test_shortcuts_resolve_main_skill_and_correct_command(self):
        self.launch("--agent", "claude-code", "--shortcuts")
        base = self.home / ".claude" / "skills"
        main = (base / NAME / "SKILL.md").read_text("utf-8")
        verbs = {"new", "research", "merge", "upgrade", "test", "resume"}
        self.assertEqual(set(p.name for p in base.iterdir()), {NAME} | {"sf-" + v for v in verbs})
        for v in verbs:
            folder = base / ("sf-" + v)
            text = (folder / "SKILL.md").read_text("utf-8")
            self.assertIn("name: sf-" + v + "\n", text)
            self.assertIn("`../skill-fusion/SKILL.md`", text)
            self.assertIn(f"`{v}` command", text)
            self.assertIn(f"| `{v}` ", main)
            self.assertTrue((folder / "../skill-fusion/SKILL.md").samefile(base / NAME / "SKILL.md"))

    def test_collision_stops_before_any_writes(self):
        folder = self.dst.parent / "sf-resume"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text("my own skill", encoding="utf-8")
        before = files(self.home)
        for flags in [("--check",), ()]:
            self.assertIn("Shortcut conflict", self.launch("--shortcuts", *flags, ok=False))
            self.assertEqual(before, files(self.home))
            self.assertFalse(self.dst.exists())

    def test_shortcuts_detect_shadow_in_other_home(self):
        (self.home / ".agents" / "skills" / "sf-new").mkdir(parents=True)
        self.assertIn("another skills folder", self.launch("--shortcuts", ok=False))
        self.assertFalse(self.dst.exists())

    def test_shortcut_user_edits_untouched(self):
        self.launch("--shortcuts")
        (self.dst.parent / "sf-test" / "custom.txt").write_text("keep", encoding="utf-8")
        before = files(self.home)
        self.assertIn("Shortcut conflict", self.launch("--shortcuts", ok=False))
        self.assertEqual(files(self.home), before)
        self.assertIn("Already installed", self.launch())

    def test_shortcut_rollback_on_upgrade_error(self):
        app, target = self.make_legacy(alternate=True)
        before = files(self.home)
        with patch.dict(os.environ, self.env, clear=True), contextlib.redirect_stdout(io.StringIO()):
            with patch.object(app, "activate", side_effect=PermissionError("busy")):
                with self.assertRaises(PermissionError):
                    app.install(shortcuts=True)
        self.assertEqual(before, files(self.home))
        self.assertEqual(list(target.parent.iterdir()), [target])

    def test_shortcut_preserves_racing_file(self):
        app, target = self.make_legacy()
        folder = target.parent / "sf-merge"
        original = Path.mkdir

        def collision(p, *args, **kwargs):
            if p == folder:
                original(p)
                (p / "mine.txt").write_bytes(b"local")
            return original(p, *args, **kwargs)

        with patch.dict(os.environ, self.env, clear=True), contextlib.redirect_stdout(io.StringIO()):
            with patch.object(Path, "mkdir", collision), self.assertRaises(FileExistsError):
                app.install(shortcuts=True)
        self.assertEqual(files(target), app.LEGACY)
        self.assertEqual((folder / "mine.txt").read_bytes(), b"local")
        self.assertEqual(set(target.parent.iterdir()), {target, folder})

    @unittest.skipUnless(os.name == "nt", "Windows launcher")
    def test_windows_shortcuts(self):
        self.assertIn("CHECK OK", self.launch("--shortcuts", "--check", windows=True))
        self.assertFalse(self.dst.exists())
        self.assertIn("sf-research", self.launch("--shortcuts", windows=True))
        self.assertEqual(len(list(self.dst.parent.glob("sf-*/SKILL.md"))), 6)

    def test_installed_scout_runs_offline(self):
        self.launch()
        path = self.base / "示例.json"
        text = "A local example"
        data = dict(url="https://github.com/example/example/blob/" + "b"*40 + "/SKILL.md",
                    revision="b"*40, bytes=len(text), sha256=hashlib.sha256(text.encode()).hexdigest(),
                    truncated=False, text=text)
        path.write_text(json.dumps(data), encoding="utf8")
        out = subprocess.check_output(
            [sys.executable, "-I", "-B", "-S", self.dst / "scripts/scout.py", "--index", path],
            cwd=self.base, env=self.env, encoding="utf8", timeout=20)
        self.assertEqual(json.loads(out)["distinct_bodies"], 1)

    def test_installed_cli(self):
        self.launch()
        cli = self.dst / "scripts" / "fusion.py"

        def call(*args):
            return json.loads(subprocess.check_output(
                [sys.executable, "-X", "utf8", "-I", "-B", "-S", cli, *args], cwd=self.base,
                env=self.env, encoding="utf8", timeout=20))

        created = call("start", "--name", "write-notes", "--topic", "新任务")
        self.assertEqual(created["action"], "research")
        self.assertEqual(call("status", "--project", created["project"]), created)
        self.assertTrue(Path(created["project"]).is_relative_to(self.base))

    @unittest.skipUnless(os.name == "nt", "Windows launcher")
    def test_windows_double_click(self):
        self.assertIn("CHECK OK", self.launch("--check", windows=True))
        self.assertFalse(self.dst.exists())
        self.assertIn("READY", self.launch(windows=True))
        self.assertEqual(files(self.src), files(self.dst))
        self.assertIn("Already installed", self.launch(windows=True))

    @unittest.skipUnless(os.name == "nt", "Windows launcher")
    def test_windows_missing_script(self):
        (self.pkg / "install.py").unlink()
        self.assertIn("extract", self.launch(windows=True, ok=False))
        self.assertFalse(self.dst.exists())

    @unittest.skipUnless(os.name == "nt", "Windows launcher")
    def test_windows_no_interpreter(self):
        self.env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
        self.assertIn("Could not find Python", self.launch(windows=True, ok=False))
        self.assertFalse(self.dst.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
