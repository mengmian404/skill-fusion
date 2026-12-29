"""Install the bundled Skill Fusion files locally. No network calls or extra packages."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import sys
import tempfile

NAME = "skill-fusion"
VERSION = "1.1.0"
SOURCE = Path(__file__).resolve().parent / "skills" / NAME
# Hashes of the 7 files in the tested skill, for detecting bad copies and partial downloads.
FILES = {
    "agents/openai.yaml": "fd26417d233f5675b30a02be08c023c09cfa6ec9f414ae69c443fedb312d2ad6",
    "references/fit.md": "bf739ba11a41a66eac74a7502c74048ff335266f5833052dc42df295cddfc82c",
    "references/run.md": "2b75ef5d23c191370d90661d272a269ff23ddd664af2082e616776903a356f18",
    "references/search.md": "6186ef92b583e91f8f11be192bdabb48893b3f1ba9b4c73ca5baeef2fe3ef1aa",
    "scripts/fusion.py": "da04e625fb6063ee913c69c86ef4c20de52830b877890d78fc9d3acc8acc3fa6",
    "scripts/scout.py": "3f4480500b56bfafc65238088d46102919e377b9806188079885aee94e3d1c97",
    "SKILL.md": "d12afdde7aa21688179549b4d410325517c0f0a11ae686f5db208639173c65a6"
}
# Upgrade only an exact match to the previous public payload. Never infer from a version string.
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


def locations():
    home = Path.home()
    custom = os.environ.get("CODEX_HOME", "").strip()
    if custom:
        app = Path(custom).expanduser()
        if not app.is_absolute():
            raise InstallError("CODEX_HOME must be an absolute path.")
    else:
        app = home / ".codex"
    desktop = app / "skills" / NAME
    standard = home / ".agents" / "skills" / NAME
    if os.name == "nt" or custom:
        return desktop, standard
    return standard, desktop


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
        try:
            validate(folder, existing=True, expected=LEGACY)
            return folder, "1.0.0"
        except (OSError, InstallError):
            raise InstallError(f"Existing skill kept unchanged: {folder}\n{problem}\n"
                               "Compare it with the release before replacing it. See README.md.") from problem


def activate(staged, dest, prior):
    """Keep the original directory as a recoverable backup outside the discovery root."""
    backup = None
    if exists(dest.parent) and linked(dest.parent):
        raise InstallError("Linked skills folder. No files changed.")
    if prior:
        validate(dest, existing=True, expected=LEGACY)
        parent = Path(tempfile.mkdtemp(prefix="skill-fusion-backup-1.0.0-", dir=dest.parent.parent))
        backup = parent / NAME
        dest.rename(backup)
    try:
        if backup:
            validate(backup, existing=True, expected=LEGACY)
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


def install(check=False):
    if sys.version_info < (3, 10):
        raise InstallError("Python 3.10 or newer is required.")
    validate(SOURCE)
    target, alternate = locations()
    current, version = installed(target, alternate)
    print(f"Skill Fusion {VERSION} | {len(FILES)} files verified")
    if check:
        action = "already installed" if version == VERSION else "would upgrade 1.0.0" if current else "would install"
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
            activate(staged, dest, current is not None)
        print(("Upgraded 1.0.0: " if current else "Installed: ") + str(dest))
    print("READY | In a new Codex chat, type $skill-fusion followed by your topic.")
    print("If the skill is missing, restart Codex. Open Start.html for example prompts.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the package and check for conflicts without writing files")
    opts = parser.parse_args()
    try:
        install(opts.check)
    except (InstallError, OSError, RuntimeError) as exc:
        print(f"STOPPED | {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
