"""Install the bundled Skill Fusion files locally. No network calls or extra packages."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import sys
import tempfile

NAME = "skill-fusion"
VERSION = "1.0.0"
SOURCE = Path(__file__).resolve().parent / "skills" / NAME
# Hashes of the 7 files in the tested skill, for detecting bad copies and partial downloads.
FILES = {
    "SKILL.md": "26c19201d2451ca9ea33b219eec80dac9afd489cca48a9b3fd80cd472543d0d0",
    "agents/openai.yaml": "13956ae4ae09180082288da42f0faee39e49a5b1d3d54ec3e1dfb01fa832bc34",
    "references/fit.md": "4c97816ae6b57cab5c27228dc1882932e36270d49a8dcf43dd1e9c0d05930a55",
    "references/run.md": "dd34ecf8988d3f202c7d25d082e46e2fc9545d6e95a6d649ebf76ae85a903fff",
    "references/search.md": "15c864408aefb2513f9706c4505df4483182c214141447e3553fda52e0fa323b",
    "scripts/fusion.py": "bda3cec03e13b3d69b2dea451ccc670b3ba5d652ecaca11b0f3db5cf5fdc3194",
    "scripts/scout.py": "d545089a96fd8e736c0e02d001288563aa70d301386e1ff10f63d5bcac614e59"
}


class InstallError(Exception):
    pass


def exists(path):
    return os.path.lexists(path)


def linked(path):
    return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0)
                                     & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def validate(root, existing=False):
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
        if not node.is_file() or key not in FILES:
            raise InstallError(f"Unexpected file: {key}")
        if hashlib.sha256(node.read_bytes()).hexdigest() != FILES[key]:
            raise InstallError(f"Content differs: {key}")
        actual.add(key)
    missing = set(FILES) - actual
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
        return None
    folder = present[0]
    try:
        validate(folder, existing=True)
    except (OSError, InstallError) as problem:
        raise InstallError(f"Existing skill kept unchanged: {folder}\n{problem}\n"
                           "Compare it with the release before replacing it. See README.md.") from problem
    return folder


def install(check=False):
    if sys.version_info < (3, 10):
        raise InstallError("Python 3.10 or newer is required.")
    validate(SOURCE)
    target, alternate = locations()
    same = installed(target, alternate)
    print(f"Skill Fusion {VERSION} | {len(FILES)} files verified")
    if check:
        print("CHECK OK | " + ("already installed: " + str(same) if same else "would install: " + str(target)))
        return
    if same:
        print("Already installed: " + str(same))
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        # Stage outside the skills folder so Codex never discovers an incomplete copy.
        with tempfile.TemporaryDirectory(prefix=".fusion-stage-", dir=target.parent.parent) as tmp:
            staged = Path(tmp) / NAME
            for rel in FILES:
                dest = staged / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes((SOURCE / rel).read_bytes())
            validate(staged)
            if installed(target, alternate) is not None:
                raise InstallError("The destination changed during install. Run the check again.")
            staged.rename(target)
        validate(target)
        print("Installed: " + str(target))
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
