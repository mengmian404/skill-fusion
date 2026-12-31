"""Install the bundled Skill RSI files locally. No network calls or extra packages."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import sys
import tempfile

NAME = "skill-rsi"
FORMER_NAME = "skill-fusion"
VERSION = "1.7.0"
SOURCE = Path(__file__).resolve().parent / "skills" / NAME
# Hashes of the files in the tested skill, for detecting bad copies and partial downloads.
FILES = {
    "agents/openai.yaml": "a9528c59d55ff9a29eea48d93185638e9b0d6da4bf458f62900d373b3645aaf5",
    "references/fit.md": "7f9de156e762fbf9f29e57c6a9eddac1d0c454647c6b989527250a43e4b4cfba",
    "references/rounds.md": "6f9adf30ccfcd96bfd8a4fe333b55b84631bbd30ff556c8a2d872b1d20cce350",
    "references/run.md": "ae37120cb93fb95e1796d0ab5aa17d605a45559fbbfd822d278a5ad5ab75370c",
    "references/search.md": "0209c80624642b2ef4991defbf811fc87769beff651b57d3b1ff4c40b638fe90",
    "scripts/fusion.py": "5ebd65815971d5d51ea996270c4f1e03f3d76fa4c31d8accc07beeb1340c5803",
    "scripts/iterate.py": "d5f137787de159a242e1a9a2adb34502baeb77f2dfcc1dd46b862f1b2f8d1d22",
    "scripts/local_models.py": "d837e476ece2fccc61cbe29128137c2ee9021728f2337194a1ee0326eddb45e8",
    "scripts/scout.py": "9a62b5894126c3eeaaf60377b92496726db791f2ba575494f0a0be070630ce7d",
    "SKILL.md": "ecf369482f204cbf103fabb4197a0484124cece6464f2452682ead23f1a86e4d"
}
V160 = {
    "agents/openai.yaml": "553f4a3711435179d16b82f28b7c34acb8abf3e1ca0a29f0eb187827ed3a8f2f",
    "references/fit.md": "01d70832749f6dcb813c037c13ac8fd8f249f28286005fee784f4003405fd655",
    "references/run.md": "434695d8d82e50cfa822f09e83248912c41402b867bb88a16d875e58a6e1bf6f",
    "references/search.md": "0209c80624642b2ef4991defbf811fc87769beff651b57d3b1ff4c40b638fe90",
    "scripts/fusion.py": "463f847ac17bd74a425217bc961e9bbb1ff567b8144e95d3f7bc1301ce8b7819",
    "scripts/scout.py": "9a62b5894126c3eeaaf60377b92496726db791f2ba575494f0a0be070630ce7d",
    "SKILL.md": "09c288105fd519d566f2e1164c13fcef071d0a1655cb84c2273da87c1fb3f093"
}
V150 = {
    "agents/openai.yaml": "553f4a3711435179d16b82f28b7c34acb8abf3e1ca0a29f0eb187827ed3a8f2f",
    "references/fit.md": "f35a01747a2c269a3c7f83cb41ca482e5f1409658aef714ccf42a42e479959fb",
    "references/run.md": "9f689bf28e2b2143f3a7d3fd148d6bd540943ba4f4446946a3d9e27d2f8ed205",
    "references/search.md": "0209c80624642b2ef4991defbf811fc87769beff651b57d3b1ff4c40b638fe90",
    "scripts/fusion.py": "211a253ed2a60415309e1c71c155db61b17ae07b2c909b1db8e9cf7458cb1495",
    "scripts/scout.py": "9a62b5894126c3eeaaf60377b92496726db791f2ba575494f0a0be070630ce7d",
    "SKILL.md": "d153e0260a504a4439150d792c2b2f24c6f5784b02b8b86478d22ff9d0450a64"
}
# Known Skill Fusion releases. Always compare the complete file set before migration.
V140 = {
    "agents/openai.yaml": "57c37294adaa4c2276bc5e13db2d9c8a3ada62c4ba94d9ee493b27bd0eea4ff7",
    "references/fit.md": "f35a01747a2c269a3c7f83cb41ca482e5f1409658aef714ccf42a42e479959fb",
    "references/run.md": "643ff4e0dea5d2c2b42727148800901caa77e23f78bd78f6aee494e58652ca78",
    "references/search.md": "0209c80624642b2ef4991defbf811fc87769beff651b57d3b1ff4c40b638fe90",
    "scripts/fusion.py": "20db797b7cdaf3f01b52c07d700f51e05146b9556e9f64977b703d964e4929ac",
    "scripts/scout.py": "3f4480500b56bfafc65238088d46102919e377b9806188079885aee94e3d1c97",
    "SKILL.md": "a4291a37851d455d7ddae1cf1011ac93394e6eeaa23fd4b09ed513fb79196ed1"
}
V131 = {
    "agents/openai.yaml": "7a985ff9cc7bda24eb0dbd17b4802d3f52dea572ef0f77bf67740a94fa6a24cd",
    "references/fit.md": "f35a01747a2c269a3c7f83cb41ca482e5f1409658aef714ccf42a42e479959fb",
    "references/run.md": "58de0119d70252ed93561ff07b0ead7e31d771009c7694e29da3ec12ec4f41c7",
    "references/search.md": "0209c80624642b2ef4991defbf811fc87769beff651b57d3b1ff4c40b638fe90",
    "scripts/fusion.py": "06d183c173b78e500667c23635b559b797e13dda4576bb69c932be3a3a46aab0",
    "scripts/scout.py": "3f4480500b56bfafc65238088d46102919e377b9806188079885aee94e3d1c97",
    "SKILL.md": "9c6c808cfbfb6cf6237bd39ee801bdaf2cc9c7a48753aad6908173aa23c8b155"
}
V130 = {
    "agents/openai.yaml": "7a985ff9cc7bda24eb0dbd17b4802d3f52dea572ef0f77bf67740a94fa6a24cd",
    "references/fit.md": "f35a01747a2c269a3c7f83cb41ca482e5f1409658aef714ccf42a42e479959fb",
    "references/run.md": "015682d206a47c93bb96a43fbe1f713ebc26d1293e0a1bd6e9004db1289eaef1",
    "references/search.md": "0209c80624642b2ef4991defbf811fc87769beff651b57d3b1ff4c40b638fe90",
    "scripts/fusion.py": "51a2a718cf4580dd28900b191de1f8a4b5b661aa6349a0bc45f21acf0f025356",
    "scripts/scout.py": "3f4480500b56bfafc65238088d46102919e377b9806188079885aee94e3d1c97",
    "SKILL.md": "e17a1113931834ee0569c97e2950e7e77b59261ec9dd883d70bc9e18363c3893"
}
V120 = {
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
        if not base.is_absolute() or base.name.casefold() in (NAME, FORMER_NAME, *OLD_ENTRIES, "rsi-new", "rsi-upgrade"):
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
    return {"1.6.0": V160, "1.5.0": V150, "1.4.0": V140, "1.3.1": V131, "1.3.0": V130, "1.2.0": V120, "1.1.0": PREVIOUS, "1.0.0": LEGACY}


def installed(target, alternate):
    candidates = [target]
    if target.resolve() != alternate.resolve():
        candidates.append(alternate)
    candidates += [d.with_name(FORMER_NAME) for d in candidates]
    present = [d for d in candidates if exists(d)]
    if len(present) > 1:
        raise InstallError("Two existing installations found. Keep one active copy. No files changed.")
    if not present:
        return None, None
    folder = present[0]
    try:
        validate(folder, existing=True)
        if folder.name == FORMER_NAME:
            raise InstallError("Unexpected directory name for the current version")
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


def activate(staged, dest, current, prior):
    """Keep the original directory as a recoverable backup outside the discovery root."""
    backup = None
    if exists(dest.parent) and linked(dest.parent):
        raise InstallError("Linked skills folder. No files changed.")
    if prior:
        validate(current, existing=True, expected=known_releases()[prior])
        parent = Path(tempfile.mkdtemp(prefix=f"skill-rsi-backup-{prior}-", dir=dest.parent.parent))
        backup = parent / current.name
        current.rename(backup)
    try:
        if backup:
            validate(backup, existing=True, expected=known_releases()[prior])
        if exists(dest):
            raise InstallError("A second copy appeared. Existing files were not replaced.")
        staged.rename(dest)
    except (OSError, InstallError) as problem:
        if backup:
            if not exists(current):
                try:
                    backup.rename(current)
                except OSError as restore_error:
                    raise InstallError(f"Restore the previous copy from {backup}") from restore_error
                raise InstallError("Update stopped. Previous copy restored.") from problem
            raise InstallError(f"Destination occupied. Previous copy kept at {backup}") from problem
        raise
    if backup:
        print("Backup: " + str(backup))
    validate(dest)


# Generate two self-contained skills from the same tested source as the portable package.
SHORTCUTS = {
    "new": ("新建", "Create a standalone Agent Skill from a goal or reference skills.",
            "从需求或参考材料新建技能，自动试做和修订，可选多模型评审"),
    "upgrade": ("升级", "Upgrade an existing Agent Skill and compare it with the original.",
                "保留原件，自动修订和同题对照，可选多模型评审"),
}

# Exact SKILL.md hashes from the v1.3.0 and v1.3.1 shortcut installers.
OLD_ENTRIES = {
    "sf-new": "efe0e800de9b41b4b217fbe1447571ae96eff93c9cafa8946c308b8b6b7e7acc",
    "sf-research": "7f45f03af07a0aff9223b4b6ebf9311add0877eb2ad783a5f4f1a81df76019fe",
    "sf-merge": "58e4ee2f320b8d32a79fa80e9615fd752fb45db94aaa103e3f989d28afb6bf81",
    "sf-upgrade": "1cfd7dd35247523012edb825e5ad2352f46dfcb9646a85a72693f2d64dcf9aaa",
    "sf-test": "b1f7bb2a92b4da246f75ac274893c6e62c586f98e92d20d216d4ffe8da9967af",
    "sf-resume": "498976fb31fc1e3143563ad2eaab73f7748b558b65588e35e9ac56f3e607b6b6"
}


# v1.4.0 bundled each command with the portable scripts and its own metadata.
V140_COMMANDS = {
    "sf-new": {**V140,
        "agents/openai.yaml": "6f5d3ff213fdd8763c460fc9126aace0ba54468c92b3961eed70c50dc7e4ae12",
        "SKILL.md": "8061c54d8005a462e22f3862b9bcd619cb789d4491acadab24905784ebbe52f1",
    },
    "sf-upgrade": {**V140,
        "agents/openai.yaml": "fae690cd37d93cff4a33e67dd9e656c7dc9a58ab2980cd49559729c8dfe89894",
        "SKILL.md": "de55ab0e280b4943a57635be1d875ad1b4ebb9f0ce729912cef1e576af068c26",
    },
}


# v1.5.0 used the current command names with earlier headers and scripts.
V150_COMMANDS = {
    "rsi-new": {**V150,
        "agents/openai.yaml": "8cf638948c26376bac2b611a9ea42b2180dbe8d3ab621283697b61900c93aca9",
        "SKILL.md": "502135cb56f101be6f36853874a882ca4a9e3d7654224fa80c6913c96be43d2c",
    },
    "rsi-upgrade": {**V150,
        "agents/openai.yaml": "7251a3d12d889c7e7f180a63b9f5d481278b45f7a32b1390519feb6325881b3b",
        "SKILL.md": "2ba8857fab6bf38248c4585f2b6fd69e7c5c92c6271efda3d0eb7c246db76bfe",
    },
}


V160_COMMANDS = {
    "rsi-new": {**V160,
        "agents/openai.yaml": "8cf638948c26376bac2b611a9ea42b2180dbe8d3ab621283697b61900c93aca9",
        "SKILL.md": "502135cb56f101be6f36853874a882ca4a9e3d7654224fa80c6913c96be43d2c",
    },
    "rsi-upgrade": {**V160,
        "agents/openai.yaml": "7251a3d12d889c7e7f180a63b9f5d481278b45f7a32b1390519feb6325881b3b",
        "SKILL.md": "091c4673439b16a24e38d39d3a5865c4ca0c60c61b2d098271ab1c27e660dce0",
    },
}


def shortcut_files(verb):
    label, action, summary = SHORTCUTS[verb]
    files = {rel: (SOURCE / rel).read_bytes() for rel in FILES}
    if digest_files(files) != FILES:
        raise InstallError("Source changed during install.")
    document = files["SKILL.md"].decode("utf-8")
    before, sep, common = document.partition("\n## 执行流程\n")
    section = before.partition("\n## " + label + "\n")[2].partition("\n## ")[0].strip()
    if not (sep and section and common.strip()):
        raise InstallError("Incomplete workflow in SKILL.md")
    files["SKILL.md"] = f"""---
name: rsi-{verb}
description: "{action} {summary}。仅需完成一次领域任务时跳过。"
---

# Skill RSI · {label}技能

{action} Answer in the user's language.
按用户的语言回答。本入口只负责{label}。指令后的内容是任务及材料。

{section}
{sep}{common}""".encode("utf-8")
    files["agents/openai.yaml"] = f"""interface:
  display_name: "Skill RSI · {label}"
  short_description: "{summary}"
  default_prompt: "$rsi-{verb}"
""".encode("utf-8")
    return files


def digest_files(files):
    return {rel: hashlib.sha256(data).hexdigest() for rel, data in files.items()}


def entry_digest(folder):
    if not folder.is_dir() or linked(folder):
        return None
    entry = folder / "SKILL.md"
    if not entry.is_file() or linked(entry) or entry.stat().st_size > 1024 * 1024:
        return None
    return hashlib.sha256(entry.read_bytes()).hexdigest()


def v13_entry(folder):
    return (folder.name in OLD_ENTRIES and entry_digest(folder) == OLD_ENTRIES[folder.name]
            and {p.name for p in folder.iterdir()} == {"SKILL.md"})


def native_plan(parent, current, version, payload):
    """Keep unrelated skills, back up stock legacy entries, and refuse name conflicts."""
    if exists(parent) and linked(parent):
        raise InstallError("Linked skills folder. No files changed.")
    previous, add = {}, {}
    if current:
        previous[current] = FILES if version == VERSION else known_releases()[version]
    for name, digest in OLD_ENTRIES.items():
        folder = parent / name
        if v13_entry(folder):
            previous[folder] = {"SKILL.md": digest}
        elif exists(folder) and name in V140_COMMANDS:
            try:
                validate(folder, existing=True, expected=V140_COMMANDS[name])
            except (InstallError, OSError) as exc:
                raise InstallError(f"Legacy shortcut conflict, kept unchanged: {folder}") from exc
            previous[folder] = V140_COMMANDS[name]
        elif exists(folder):
            print("Unrecognized entry kept unchanged: " + str(folder))
    for name, files in payload.items():
        folder = parent / name
        if not exists(folder):
            add[folder] = files
            continue
        try:
            validate(folder, existing=True, expected=digest_files(files))
        except (InstallError, OSError):
            # An entry hash selects a mode, but only an exact full bundle may move.
            for version_files in (V160_COMMANDS, V150_COMMANDS):
                try:
                    validate(folder, existing=True, expected=version_files[name])
                except (InstallError, OSError):
                    continue
                previous[folder] = version_files[name]
                add[folder] = files
                break
            else:
                raise InstallError(f"Shortcut conflict, kept unchanged: {folder}")
    return previous, add


def write_stage(staged, files):
    for rel, data in files.items():
        to = staged / rel
        to.parent.mkdir(parents=True, exist_ok=True)
        to.write_bytes(data)
    validate(staged, expected=digest_files(files))


def activate_native(parent, previous, add, version):
    """Keep obsolete entries outside discovery and restore them if activation fails."""
    parent.mkdir(parents=True, exist_ok=True)
    moved, created = {}, []
    backup = None
    with tempfile.TemporaryDirectory(prefix=".rsi-stage-", dir=parent.parent) as tmp:
        for folder, files in add.items():
            write_stage(Path(tmp) / folder.name, files)
        try:
            for folder, expected in previous.items():
                validate(folder, existing=True, expected=expected)
                if folder.name in OLD_ENTRIES and len(expected) == 1 and not v13_entry(folder):
                    raise InstallError("Shortcut changed during upgrade.")
                if backup is None:
                    prefix = f"skill-rsi-backup-{version or 'shortcuts'}-"
                    backup = Path(tempfile.mkdtemp(prefix=prefix, dir=parent.parent))
                target = backup / folder.name
                folder.rename(target)
                moved[folder] = target
                validate(target, existing=True, expected=expected)
            for folder in add:
                if exists(folder):
                    raise InstallError(f"Destination appeared during install: {folder}")
                (Path(tmp) / folder.name).rename(folder)
                created.append(folder)
                validate(folder, expected=digest_files(add[folder]))
        except (OSError, InstallError) as exc:
            blocked = []
            for folder in reversed(created):
                try:
                    validate(folder, expected=digest_files(add[folder]))
                    folder.rename(Path(tmp) / folder.name)
                except (OSError, InstallError):
                    blocked.append(str(folder))
            for folder, old in reversed(list(moved.items())):
                try:
                    if exists(folder):
                        raise InstallError("Destination occupied")
                    old.rename(folder)
                except (OSError, InstallError):
                    blocked.append(str(old))
            if blocked:
                raise InstallError("Inspect preserved files at " + ", ".join(blocked)) from exc
            raise
    if backup:
        print("Backup: " + str(backup))


def install(check=False, agent="auto", skills_dir=None, shortcuts=False):
    if sys.version_info < (3, 10):
        raise InstallError("Python 3.10 or newer is required.")
    validate(SOURCE)
    target, alternate = locations(agent, skills_dir)
    current, version = installed(target, alternate)
    parent = (current or target).parent
    payload = {"rsi-" + verb: shortcut_files(verb) for verb in SHORTCUTS}
    parents = list(dict.fromkeys([target.parent, alternate.parent]))
    # A repeat installation should stay in the same location and mode after a rename.
    entries = {key: {digest_files(files)["SKILL.md"]} for key, files in payload.items()}
    for group in (V140_COMMANDS, V150_COMMANDS, V160_COMMANDS):
        for key, manifest in group.items():
            entries.setdefault(key, set()).add(manifest["SKILL.md"])
    native = [base for base in parents if any(
        entry_digest(base / name) in hashes for name, hashes in entries.items())
        or any(v13_entry(base / name) for name in OLD_ENTRIES)]
    if native and not current:
        parent = native[0]
    dest = parent / NAME
    shortcuts = shortcuts or bool(native)
    print(f"Skill RSI {VERSION} | {len(FILES)} files verified")
    if shortcuts:
        for other in parents:
            if other.resolve() != parent.resolve() and any(exists(other / name) for name in entries):
                raise InstallError("Shortcut already exists in another skills folder: " + str(other))
        previous, add = native_plan(parent, current, version, payload)
        prior = version
        if not prior:
            if any(m == V160_COMMANDS.get(p.name) for p, m in previous.items()):
                prior = "1.6.0"
            elif any(m == V150_COMMANDS.get(p.name) for p, m in previous.items()):
                prior = "1.5.0"
            elif any(p.name in V140_COMMANDS and len(m) > 1 for p, m in previous.items()):
                prior = "1.4.0"
        print(f"Commands: {len(add)} to add, {len(payload) - len(add)} unchanged, {len(previous)} to back up")
        if check:
            action = f"would upgrade {prior}" if prior else "would install" if add else "already installed"
            print("CHECK OK | " + action + ": " + str(parent))
            return
        if previous or add:
            if installed(target, alternate) != (current, version):
                raise InstallError("The destination changed during install. Run the check again.")
            activate_native(parent, previous, add, prior)
        for name, files in payload.items():
            validate(parent / name, existing=True, expected=digest_files(files))
        action = f"Upgraded {prior}" if prior else "Installed" if add else "Already installed"
        print(f"{action}: {parent}")
        print("READY | Open a new session. Use rsi-new or rsi-upgrade.")
        return

    if check:
        action = "already installed" if version == VERSION else f"would upgrade {version}" if current else "would install"
        print("CHECK OK | " + action + ": " + str(dest))
        return
    if version != VERSION:
        parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".rsi-stage-", dir=parent.parent) as tmp:
            staged = Path(tmp) / NAME
            write_stage(staged, {rel: (SOURCE / rel).read_bytes() for rel in FILES})
            validate(staged)
            if installed(target, alternate) != (current, version):
                raise InstallError("The destination changed during install. Run the check again.")
            activate(staged, dest, current, version)
    action = "Already installed" if version == VERSION else f"Upgraded {version}" if current else "Installed"
    print(f"{action}: {dest}")
    print("READY | Use skill-rsi new or skill-rsi upgrade. See Start.html.")



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the package and check for conflicts without writing files")
    parser.add_argument("--shortcuts", action="store_true",
                        help="Install just rsi-new and rsi-upgrade as standalone skills, backing up stock legacy entries")
    targets = parser.add_mutually_exclusive_group()
    targets.add_argument("--agent", choices=["auto", "codex", *TARGETS], default="auto",
                         help="User-level destination. Default: shared directory or existing installation.")
    targets.add_argument("--skills-dir", help="Absolute parent for the selected skills.")
    opts = parser.parse_args()
    try:
        install(opts.check, opts.agent, opts.skills_dir, opts.shortcuts)
    except (InstallError, OSError, RuntimeError) as exc:
        print(f"STOPPED | {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
