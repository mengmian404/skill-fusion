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
NAME = "skill-rsi"


def files(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


class Installer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="rsi-")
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
        backups = list(target.parent.parent.glob("skill-rsi-backup-1.0.0-*"))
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
            if path.parent.name.startswith(".rsi-stage-"):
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
        backup = next(target.parent.parent.glob("skill-rsi-backup-1.0.0-*"))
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
        self.assertEqual(list(self.dst.parent.parent.glob(".rsi-stage-*")), [])
        self.assertEqual(files(self.home), {".codex/skills/skill-rsi/" + k: v for k, v in files(self.src).items()})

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
        for name in (NAME, "rsi-new", "rsi-upgrade", "skill-fusion", "sf-new", "sf-upgrade"):
            self.launch("--skills-dir", str(self.dst.parent / name), ok=False)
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
        backup, = target.parent.parent.glob("skill-rsi-backup-1.1.0-*")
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

    def prior_entries(self, alternate=False):
        app, target = self.make_legacy(alternate)
        app.V131, app.LEGACY = app.LEGACY, {}
        for name in app.OLD_ENTRIES:
            folder = target.parent / name
            folder.mkdir()
            data = ("old " + name).encode("utf-8")
            (folder / "SKILL.md").write_bytes(data)
            app.OLD_ENTRIES[name] = hashlib.sha256(data).hexdigest()
        return app, target

    def assert_pair(self, parent):
        self.assertEqual({p.name for p in parent.iterdir()}, {"rsi-new", "rsi-upgrade"})
        for folder in parent.iterdir():
            self.assertEqual(set(files(folder)), set(files(self.src)))
            body = (folder / "SKILL.md").read_text("utf-8")
            self.assertIn("name: " + folder.name + "\n", body)
            self.assertNotIn("../skill-rsi", body)
            self.assertIn("## 执行流程", body)
            self.assertIn('"$' + folder.name + '"', (folder / "agents/openai.yaml").read_text("utf-8"))
            self.assertEqual("多份技能" in body, folder.name == "rsi-new")
            self.assertEqual("记录旧版表现" in body, folder.name == "rsi-upgrade")

    def test_migrate_seven_to_two(self):
        app, target = self.prior_entries(alternate=True)
        before = files(target.parent)
        self.assertEqual(len(app.OLD_ENTRIES), 6)
        self.assertEqual(set(app.SHORTCUTS), {"new", "upgrade"})
        self.assertIn("would upgrade 1.3.1", self.upgrade(app, True))
        self.assertEqual(files(target.parent), before)
        self.assertIn("Upgraded 1.3.1", self.upgrade(app))
        backup, = target.parent.parent.glob("skill-rsi-backup-1.3.1-*")
        self.assertEqual(files(backup), before)
        self.assert_pair(target.parent)
        self.assertIn("Already installed", self.launch())
        self.assertFalse(self.dst.parent.exists())

    def test_migration_preserves_custom_entry(self):
        app, target = self.prior_entries()
        custom = target.parent / "sf-test"
        (custom / "personal.md").write_bytes(b"my notes")
        before = files(custom)
        self.assertIn("kept unchanged", self.upgrade(app))
        self.assertEqual(files(custom), before)
        self.assertEqual({p.name for p in target.parent.iterdir()}, {"sf-test", "rsi-new", "rsi-upgrade"})

    def test_modified_legacy_command_stops_migration(self):
        app, target = self.prior_entries()
        (target.parent / "sf-upgrade" / "SKILL.md").write_bytes(b"edited")
        before = files(self.home)
        with self.assertRaisesRegex(app.InstallError, "conflict"):
            self.upgrade(app)
        self.assertEqual(before, files(self.home))

    def v150_pair(self, alternate=False):
        app, previous = self.make_legacy(alternate)
        parent = previous.parent
        previous.rename(self.base / "fixture")
        app.V150_COMMANDS = {}
        for name in ("rsi-new", "rsi-upgrade"):
            folder = parent / name
            shutil.copytree(self.src, folder)
            (folder / "SKILL.md").write_bytes(("previous " + name).encode())
            app.V150_COMMANDS[name] = files(folder)
        return app, parent

    def test_v150_stays_in_command_mode_with_backup(self):
        app, parent = self.v150_pair(alternate=True)
        before = files(parent)
        self.assertIn("would upgrade 1.5.0", self.upgrade(app, True))
        self.assertEqual(files(parent), before)
        self.assertIn("Upgraded 1.5.0", self.upgrade(app))
        self.assertEqual({f.name for f in parent.iterdir()}, set(app.V150_COMMANDS))
        for verb in app.SHORTCUTS:
            self.assertEqual(files(parent/("rsi-"+verb)), app.digest_files(app.shortcut_files(verb)))
        backup, = parent.parent.glob("skill-rsi-backup-1.5.0-*")
        self.assertEqual(files(backup), before)
        self.assertIn("Already installed", self.upgrade(app))
        self.assertFalse(self.dst.exists())

    def test_v150_modified_support_file_prevents_either_change(self):
        app, parent = self.v150_pair()
        (parent/"rsi-upgrade/references/fit.md").write_text("my changes")
        before = files(self.home)
        for check in (True, False):
            with self.assertRaisesRegex(app.InstallError, "conflict"):
                self.upgrade(app, check)
            self.assertEqual(files(self.home), before)

    def test_v150_both_commands_restored_on_second_failure(self):
        app, parent = self.v150_pair()
        before = files(self.home)
        original = Path.rename
        def fail(p, dest):
            if dest == parent/"rsi-upgrade" and p.parent.name.startswith(".rsi-stage-"):
                raise PermissionError("busy")
            return original(p, dest)
        with patch.object(Path, "rename", fail), self.assertRaises(PermissionError):
            self.upgrade(app)
        self.assertEqual(before, files(self.home))

    def test_v150_portable_keeps_mode(self):
        app, target = self.make_legacy()
        app.V150, app.LEGACY = app.LEGACY, {}
        self.assertIn("Upgraded 1.5.0", self.upgrade(app))
        self.assertEqual(files(target), files(self.src))
        backup, = target.parent.parent.glob("skill-rsi-backup-1.5.0-*")
        self.assertEqual(files(backup/NAME), app.V150)
        self.assertEqual(list(target.parent.iterdir()), [target])

    def test_v150_mixed_versions_only_move_the_old_one(self):
        app, parent = self.v150_pair()
        (parent/"rsi-new").rename(self.base/"old-new")
        app.write_stage(parent/"rsi-new", app.shortcut_files("new"))
        before = files(parent/"rsi-new")
        self.assertIn("1 unchanged", self.upgrade(app))
        self.assertEqual(files(parent/"rsi-new"), before)
        backup, = parent.parent.glob("skill-rsi-backup-1.5.0-*")
        self.assertEqual({p.name for p in backup.iterdir()}, {"rsi-upgrade"})

    def test_v150_collision_in_other_skill_root_stops(self):
        app, parent = self.v150_pair()
        shutil.copytree(parent/"rsi-upgrade", self.home/".agents/skills/rsi-upgrade")
        before = files(self.home)
        with self.assertRaisesRegex(app.InstallError, "another skills folder"):
            self.upgrade(app)
        self.assertEqual(files(self.home), before)

    def v160_pair(self, alternate=False):
        app, previous = self.make_legacy(alternate)
        parent = previous.parent
        previous.rename(self.base / "fixture")
        app.V160_COMMANDS = {}
        for name in ("rsi-new", "rsi-upgrade"):
            folder = parent / name
            shutil.copytree(self.src, folder, ignore=shutil.ignore_patterns(
                "local_models.py", "iterate.py", "rounds.md"))
            (folder / "SKILL.md").write_bytes(("previous " + name).encode())
            app.V160_COMMANDS[name] = files(folder)
            self.assertEqual(set(app.V160_COMMANDS[name]), set(app.V160))
        return app, parent

    def test_v160_stays_in_command_mode_with_backup(self):
        app, parent = self.v160_pair(alternate=True)
        before = files(parent)
        self.assertIn("would upgrade 1.6.0", self.upgrade(app, True))
        self.assertEqual(files(parent), before)
        self.assertIn("Upgraded 1.6.0", self.upgrade(app))
        self.assertEqual({f.name for f in parent.iterdir()}, set(app.V160_COMMANDS))
        for verb in app.SHORTCUTS:
            self.assertEqual(files(parent/("rsi-"+verb)), app.digest_files(app.shortcut_files(verb)))
        backup, = parent.parent.glob("skill-rsi-backup-1.6.0-*")
        self.assertEqual(files(backup), before)
        self.assertIn("Already installed", self.upgrade(app))
        self.assertFalse(self.dst.exists())

    def test_v160_modified_support_file_prevents_either_change(self):
        app, parent = self.v160_pair()
        (parent/"rsi-upgrade/references/fit.md").write_text("my changes")
        before = files(self.home)
        for check in (True, False):
            with self.assertRaisesRegex(app.InstallError, "conflict"):
                self.upgrade(app, check)
            self.assertEqual(files(self.home), before)

    def test_v160_both_commands_restored_on_second_failure(self):
        app, parent = self.v160_pair()
        before = files(self.home)
        original = Path.rename
        def fail(p, dest):
            if dest == parent/"rsi-upgrade" and p.parent.name.startswith(".rsi-stage-"):
                raise PermissionError("busy")
            return original(p, dest)
        with patch.object(Path, "rename", fail), self.assertRaises(PermissionError):
            self.upgrade(app)
        self.assertEqual(before, files(self.home))

    def test_v160_portable_keeps_mode(self):
        app, target = self.make_legacy()
        app.V160, app.LEGACY = app.LEGACY, {}
        self.assertIn("Upgraded 1.6.0", self.upgrade(app))
        self.assertEqual(files(target), files(self.src))
        backup, = target.parent.parent.glob("skill-rsi-backup-1.6.0-*")
        self.assertEqual(files(backup/NAME), app.V160)
        self.assertEqual(list(target.parent.iterdir()), [target])

    def test_v160_mixed_versions_only_move_the_old_one(self):
        app, parent = self.v160_pair()
        (parent/"rsi-new").rename(self.base/"old-new")
        app.write_stage(parent/"rsi-new", app.shortcut_files("new"))
        before = files(parent/"rsi-new")
        self.assertIn("1 unchanged", self.upgrade(app))
        self.assertEqual(files(parent/"rsi-new"), before)
        backup, = parent.parent.glob("skill-rsi-backup-1.6.0-*")
        self.assertEqual({p.name for p in backup.iterdir()}, {"rsi-upgrade"})

    def test_v160_collision_in_other_skill_root_stops(self):
        app, parent = self.v160_pair()
        shutil.copytree(parent/"rsi-upgrade", self.home/".agents/skills/rsi-upgrade")
        before = files(self.home)
        with self.assertRaisesRegex(app.InstallError, "another skills folder"):
            self.upgrade(app)
        self.assertEqual(files(self.home), before)

    def old_pair(self):
        # Simulate a stock v1.4.0 installation using offline fixtures.
        app, previous = self.make_legacy()
        previous.rename(self.base / "fixture")
        app.V140_COMMANDS = {}
        for name in ("sf-new", "sf-upgrade"):
            folder = previous.parent / name
            shutil.copytree(self.src, folder)
            (folder / "SKILL.md").write_bytes(name.encode())
            app.V140_COMMANDS[name] = files(folder)
        return app, previous.parent

    def test_old_pair_migration_and_repeat(self):
        app, parent = self.old_pair()
        before = files(parent)
        self.env.pop("CODEX_HOME")
        self.assertIn("would upgrade 1.4.0", self.upgrade(app, True))
        self.assertEqual(files(parent), before)
        self.assertIn("Upgraded 1.4.0", self.upgrade(app))
        self.assert_pair(parent)
        backup, = parent.parent.glob("skill-rsi-backup-1.4.0-*")
        self.assertEqual(files(backup), before)
        self.assertIn("Already installed", self.launch())
        self.assertFalse((self.home / ".agents").exists())

    def test_old_pair_custom_script_is_kept(self):
        app, parent = self.old_pair()
        (parent / "sf-new/scripts/fusion.py").write_bytes(b"custom")
        before = files(self.home)
        with self.assertRaisesRegex(app.InstallError, "conflict"):
            self.upgrade(app)
        self.assertEqual(before, files(self.home))

    def test_old_pair_conflicting_name_does_not_move_either(self):
        app, parent = self.old_pair()
        dest = parent / "rsi-upgrade"
        dest.mkdir()
        (dest / "SKILL.md").write_bytes(b"unrelated")
        before = files(self.home)
        with self.assertRaisesRegex(app.InstallError, "conflict"):
            self.upgrade(app)
        self.assertEqual(before, files(self.home))

    def test_portable_migration_renames_folder_and_keeps_backup_name(self):
        app, target = self.make_legacy()
        previous = target.with_name("skill-fusion")
        target.rename(previous)
        app.V140, app.LEGACY = app.LEGACY, {}
        before = files(previous)
        self.assertIn("Upgraded 1.4.0", self.upgrade(app))
        self.assertEqual(files(target), files(self.src))
        self.assertFalse(previous.exists())
        backup, = target.parent.parent.glob("skill-rsi-backup-1.4.0-*")
        self.assertEqual(files(backup / "skill-fusion"), before)

    def test_portable_migration_rollback_restores_old_name(self):
        app, target = self.make_legacy()
        target.rename(target.with_name("skill-fusion"))
        before = files(self.home)
        original = Path.rename

        def locked(p, dest):
            if dest == target:
                raise PermissionError("busy")
            return original(p, dest)

        with patch.object(Path, "rename", locked), self.assertRaisesRegex(app.InstallError, "restored"):
            self.upgrade(app)
        self.assertEqual(before, files(self.home))

    def test_portable_homonym_aborts_before_any_writes(self):
        app, target = self.make_legacy()
        target.rename(target.with_name("skill-fusion"))
        target.mkdir()
        (target / "SKILL.md").write_bytes(b"another project called skill-rsi")
        before = files(self.home)
        with self.assertRaisesRegex(app.InstallError, "Two existing"):
            self.upgrade(app)
        self.assertEqual(before, files(self.home))

    def test_stock_120_upgrade_keeps_backup(self):
        app, target = self.make_legacy()
        app.V120, app.LEGACY = app.LEGACY, {}
        before = files(target)
        self.assertIn("would upgrade 1.2.0", self.upgrade(app, True))
        self.assertIn("Upgraded 1.2.0", self.upgrade(app))
        backup, = target.parent.parent.glob("skill-rsi-backup-1.2.0-*")
        self.assertEqual(files(backup / NAME), before)
        self.assertEqual(files(target), files(self.src))

    def test_convert_portable_to_pair(self):
        self.launch()
        self.assertEqual(list(self.dst.parent.iterdir()), [self.dst])
        self.assertIn("2 to add", self.launch("--check", "--shortcuts"))
        self.assertEqual(list(self.dst.parent.iterdir()), [self.dst])
        self.launch("--shortcuts")
        self.assert_pair(self.dst.parent)
        before = files(self.home)
        self.assertIn("2 unchanged", self.launch("--shortcuts"))
        self.assertIn("Already installed", self.launch())
        self.assertEqual(files(self.home), before)
        backup, = self.dst.parent.parent.glob("skill-rsi-backup-*")
        self.assertEqual(files(backup / NAME), files(self.src))

    def test_each_command_works_alone(self):
        self.launch("--agent", "claude-code", "--shortcuts")
        base = self.home / ".claude" / "skills"
        self.assert_pair(base)
        for folder in base.iterdir():
            single = self.base / "solo" / folder.name
            shutil.copytree(folder, single)
            out = subprocess.check_output(
                [sys.executable, "-I", "-B", "-S", single / "scripts/fusion.py",
                 "check", "--skill", single], cwd=self.base, env=self.env, timeout=20)
            self.assertIn(folder.name, out.decode("utf8"))

    def test_restore_missing_command(self):
        self.launch("--shortcuts")
        (self.dst.parent / "rsi-new").rename(self.base / "new-backup")
        self.assertIn("1 to add", self.launch())
        self.assert_pair(self.dst.parent)

    def test_collision_stops_before_any_writes(self):
        folder = self.dst.parent / "rsi-upgrade"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text("my own skill", encoding="utf-8")
        before = files(self.home)
        for flags in [("--check",), ()]:
            self.assertIn("Shortcut conflict", self.launch("--shortcuts", *flags, ok=False))
            self.assertEqual(before, files(self.home))

    def test_shortcuts_detect_shadow_in_other_home(self):
        (self.home / ".agents" / "skills" / "rsi-new").mkdir(parents=True)
        self.assertIn("another skills folder", self.launch("--shortcuts", ok=False))
        self.assertFalse(self.dst.exists())

    def test_shortcut_user_edits_untouched(self):
        self.launch("--shortcuts")
        (self.dst.parent / "rsi-new" / "custom.txt").write_text("keep", encoding="utf-8")
        before = files(self.home)
        self.assertIn("Shortcut conflict", self.launch("--shortcuts", ok=False))
        self.assertIn("Shortcut conflict", self.launch(ok=False))
        self.assertEqual(files(self.home), before)

    def test_shortcut_rollback_on_second_failure(self):
        app, target = self.prior_entries(alternate=True)
        before = files(self.home)
        original = Path.rename

        def fail_second(p, dest):
            if dest == target.parent / "rsi-upgrade" and p.parent.name.startswith(".rsi-stage-"):
                raise PermissionError("busy")
            return original(p, dest)

        with patch.object(Path, "rename", fail_second), self.assertRaises(PermissionError):
            self.upgrade(app)
        self.assertEqual(before, files(self.home))
        self.assertEqual(len(list(target.parent.iterdir())), 7)

    def test_shortcut_preserves_racing_file(self):
        app, target = self.make_legacy()
        folder = target.parent / "rsi-upgrade"
        original = Path.rename

        def collision(p, dest):
            if dest == folder:
                dest.mkdir()
                (dest / "mine.txt").write_bytes(b"local")
            return original(p, dest)

        with patch.dict(os.environ, self.env, clear=True), contextlib.redirect_stdout(io.StringIO()):
            with patch.object(Path, "rename", collision), self.assertRaises(OSError):
                app.install(shortcuts=True)
        self.assertEqual(files(target), app.LEGACY)
        self.assertEqual((folder / "mine.txt").read_bytes(), b"local")
        self.assertEqual(set(target.parent.iterdir()), {target, folder})

    @unittest.skipUnless(os.name == "nt", "Windows launcher")
    def test_windows_shortcuts(self):
        self.assertIn("CHECK OK", self.launch("--shortcuts", "--check", windows=True))
        self.assertFalse(self.dst.exists())
        self.assertIn("rsi-upgrade", self.launch("--shortcuts", windows=True))
        self.assert_pair(self.dst.parent)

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
        self.assert_pair(self.dst.parent)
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
