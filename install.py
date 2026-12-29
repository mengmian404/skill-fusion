"""Install the bundled Skill Fusion files locally. No network calls or extra packages."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import sys
import tempfile

NAME = "skill-fusion"
VERSION = "1.2.0"
SOURCE = Path(__file__).resolve().parent / "skills" / NAME
# Hashes of the 7 files in the tested skill, for detecting bad copies and partial downloads.
FILES = {
    "agents/openai.yaml": "fd26417d233f5675b30a02be08c023c09cfa6ec9f414ae69c443fedb312d2ad6",
    "references/fit.md": "f35a01747a2c269a3c7f83cb41ca482e5f1409658aef714ccf42a42e479959fb",
    "references/run.md": "48a27119ee58035b2aabff4bab79718ee111f4001e219e9ab17dee1630ddab0f",
    "references/search.md": "0209c80624642b2ef4991defbf811fc87769beff651b57d3b1ff4c40b638fe90",
    "scripts/fusion.py": "a49af350ed0c6957456373331001c92c689373fa7a5de00aa3a765cb17d0020f",
    "scripts/scout.py": "3f4480500b56bfafc65238088d46102919e377b9806188079885aee94e3d1c97",
    "SKILL.md": "62949ae4e3e7695bf875ed034e7445b14bad55339230de1c642b78d927dc2507"
}
PREVIOUS = {
    "agents/openai.yaml": "fd26417d233f5675b30a02be08c023c09cfa6ec9f414ae69c443fedb312d2ad6",
    "references/fit.md": "bf739ba11a41a66eac74a7502c74048ff335266f5833052dc42df295cddfc82c",
    "references/run.md": "2b75ef5d23c191370d90661d272a269ff23ddd664af2082e616776903a356f18",
    "references/search.md": "6186ef92b583e91f8f11be192bdabb48893b3f1ba9b4c73ca5baeef2fe3ef1aa",
    "scripts/fusion.py": "da04e625fb6063ee913c69c86ef4c20de52830b877890d78fc9d3acc8acc3fa6",
    "scripts/scout.py": "3f4480500b56bfafc65238088d46102919e377b9806188079885aee94e3d1c97",
    "SKILL.md": "d12afdde7aa21688179549b4d410325517c0f0a11ae686f5db208639173c65a6"
}
# Upgrade only an exact match to a known public payload. Never infer from a version string.
LEGACY = {
    "agents/openai.yaml": "13956ae4ae09180082288da42f0faee39e49a5b1d3d54ec3e1dfb01fa832bc34",
    "references/fit.md": "4c97816ae6b57cab5c27228dc1882932e36270d49a8dcf43dd1e9c0d05930a55",
    "references/run.md": "dd34ecf8988d3f202c7d25d082e46e2fc9545d6e95a6d649ebf76ae85a903fff",
    "references/search.md": "15c864408aefb2513f9706c4505df4483182c214141447e3553fda52e0fa323b",
    "scripts/fusion.py": "bda3cec03e13b3d69b2dea451ccc670b3ba5d652ecaca11b0f3db5cf5fdc3194",
    "scripts/scout.py": "d545089a96fd8e736c0e02d001288563aa70d301386e1ff10f63d5bcac614e59",
    "SKILL.md": "26c19201d2451ca9ea33b219eec80dac9afd489cca48a9b3fd80cd472543d0d0"
}


class InstallError(Exception):
    pass


def exists(path):
    return os.path.lexists(path)


def linked(path):
    return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0)
                                     & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def validate(root, existing=False, expected=None):
    expected = FILES if expected is None else expected
    if not root.is_dir() or linked(root):
        raise InstallError(f"Not a plain skill directory: {root}")
    actual = set()
    for node in root.rglob("*"):
        if linked(node):
            raise InstallError(f"Unexpected link: {node}")
        if node.is_dir():
            continue
        relative = node.relative_to(root)
        if existing and "__pycache__" in relative.parts and node.suffix == ".pyc":
            continue
        key = relative.as_posix()
        if not node.is_file() or key not in expected:
            raise InstallError(f"Unexpected file: {key}")
        if hashlib.sha256(node.read_bytes()).hexdigest() != expected[key]:
            raise InstallError(f"Content differs: {key}")
        actual.add(key)
    missing = set(expected) - actual
    if missing:
        raise InstallError("Missing files: " + ", ".join(sorted(missing)))


# Native user directories for clients with their own skill discovery paths.
# An explicit --skills-dir can also point to a project or a different client.
TARGETS = {
    "shared": ".agents/skills",
    "claude-code": ".claude/skills",
    "cursor": ".cursor/skills",
    "gemini-cli": ".gemini/skills",
    "github-copilot": ".copilot/skills",
    "opencode": ".config/opencode/skills",
    "openclaw": ".openclaw/skills",
}


def locations(agent="auto", skills_dir=None):
    home = Path.home()
    if skills_dir is not None:
        base = Path(skills_dir).expanduser()
        if not base.is_absolute() or base.name.casefold() == NAME:
            raise InstallError("--skills-dir must be an absolute parent directory, not the skill itself.")
        target = base / NAME
        return target, target
    if agent in TARGETS:
        target = home / TARGETS[agent] / NAME
        return target, target

    # Preserve explicit user configuration and upgrade previous releases in place.
    custom = os.environ.get("CODEX_HOME", "").strip()
    app = Path(custom).expanduser() if custom else home / ".codex"
    if not app.is_absolute():
        raise InstallError("CODEX_HOME must be an absolute path.")
    desktop = app / "skills" / NAME
    standard = home / TARGETS["shared"] / NAME
    return (desktop, standard) if custom else (standard, desktop)


def known_releases():
    return {"1.1.0": PREVIOUS, "1.0.0": LEGACY}


def installed(target, alternate):
    candidates = [target]
    if target.resolve() != alternate.resolve():
        candidates.append(alternate)
    present = [d for d in candidates if exists(d)]
    if len(present) > 1:
        raise InstallError("Two existing installations found. Keep one active copy. No files changed.")
    if not present:
        return None, None
    folder = present[0]
    try:
        validate(folder, existing=True)
        return folder, VERSION
    except (OSError, InstallError) as problem:
        for version, manifest in known_releases().items():
            try:
                validate(folder, existing=True, expected=manifest)
                return folder, version
            except (OSError, InstallError):
                continue
        raise InstallError(f"Existing skill kept unchanged: {folder}\n{problem}\n"
                           "Compare it with the release before replacing it. See README.md.") from problem


def activate(staged, dest, prior):
    """Keep the original directory as a recoverable backup outside the discovery root."""
    backup = None
    if exists(dest.parent) and linked(dest.parent):
        raise InstallError("Linked skills folder. No files changed.")
    if prior:
        validate(dest, existing=True, expected=known_releases()[prior])
        parent = Path(tempfile.mkdtemp(prefix=f"skill-fusion-backup-{prior}-", dir=dest.parent.parent))
        backup = parent / NAME
        dest.rename(backup)
    try:
        if backup:
            validate(backup, existing=True, expected=known_releases()[prior])
        if exists(dest):
            raise InstallError("A second copy appeared. Existing files were not replaced.")
        staged.rename(dest)
    except (OSError, InstallError) as problem:
        if backup:
            if not exists(dest):
                try:
                    backup.rename(dest)
                except OSError as restore_error:
                    raise InstallError(f"Restore the previous copy from {backup}") from restore_error
                raise InstallError("Update stopped. Previous copy restored.") from problem
            raise InstallError(f"Destination occupied. Previous copy kept at {backup}") from problem
        raise
    if backup:
        print("Backup: " + str(backup))
    validate(dest)


def install(check=False, agent="auto", skills_dir=None):
    if sys.version_info < (3, 10):
        raise InstallError("Python 3.10 or newer is required.")
    validate(SOURCE)
    target, alternate = locations(agent, skills_dir)
    current, version = installed(target, alternate)
    print(f"Skill Fusion {VERSION} | {len(FILES)} files verified")
    if check:
        action = "already installed" if version == VERSION else f"would upgrade {version}" if current else "would install"
        print("CHECK OK | " + action + ": " + str(current or target))
        return
    if version == VERSION:
        print("Already installed: " + str(current))
    else:
        dest = current or target
        dest.parent.mkdir(parents=True, exist_ok=True)
        # Prepare and verify every file on the same volume before moving the prior version.
        with tempfile.TemporaryDirectory(prefix=".fusion-stage-", dir=dest.parent.parent) as tmp:
            staged = Path(tmp) / NAME
            for rel in FILES:
                to = staged / rel
                to.parent.mkdir(parents=True, exist_ok=True)
                to.write_bytes((SOURCE / rel).read_bytes())
            validate(staged)
            if installed(target, alternate) != (current, version):
                raise InstallError("The destination changed during install. Run the check again.")
            activate(staged, dest, version)
        print((f"Upgraded {version}: " if current else "Installed: ") + str(dest))
    print("READY | Open your agent in a new session and ask it to use skill-fusion.")
    print("If discovery is unavailable, point the agent to the installed SKILL.md. See Start.html.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the package and check for conflicts without writing files")
    targets = parser.add_mutually_exclusive_group()
    targets.add_argument("--agent", choices=["auto", "codex", *TARGETS], default="auto",
                         help="User-level destination. Default: shared directory or existing installation.")
    targets.add_argument("--skills-dir", help="Absolute parent skills directory. Adds skill-fusion beneath it.")
    opts = parser.parse_args()
    try:
        install(opts.check, opts.agent, opts.skills_dir)
    except (InstallError, OSError, RuntimeError) as exc:
        print(f"STOPPED | {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
