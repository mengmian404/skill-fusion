"""Offline tests for the public installer. Only temporary user profiles are written."""
import hashlib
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
        app = ".codex" if os.name == "nt" else ".agents"
        self.assertEqual(files(self.src), files(self.home / app / "skills" / NAME))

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
