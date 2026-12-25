"""Track the same release assets and compatibility holds as the app."""
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / ".updater/Scripts/cores"))
import prebuilt_cores
from bump_core_pins import HELD, newest_release, release_revision, rewrite_manifest


def git(*args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def update():
    prebuilt_cores.ROOT = root
    path = root / "Package.swift"
    engine = prebuilt_cores.parse_manifest(path)
    if engine is None:
        raise ValueError("Unknown engine manifest format")
    if engine.package in HELD:
        print(HELD[engine.package])
        return ""
    current = tuple(map(int, engine.version.split(".")))
    release = newest_release(engine.package, current)
    if not release or release[1] <= current:
        return ""
    tag, version = release
    revision = release_revision(engine.package, tag)
    path.write_text(rewrite_manifest(path.read_text(), version, revision))
    updated = prebuilt_cores.parse_manifest(path)
    if not updated or updated.revision != revision or updated.version != tag.removeprefix("v"):
        raise ValueError("Manifest pin did not advance")
    git("add", "Package.swift")
    sub = str(engine.submodule)
    if git("ls-files", "-s", "--", sub).startswith("160000"):
        git("update-index", "--cacheinfo", f"160000,{revision},{sub}")
    return f"{engine.package} {engine.version} -> {tag} ({revision[:7]})"


if __name__ == "__main__":
    summary = update()
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print(f"changed={str(bool(summary)).lower()}", file=output)
        print(f"summary={summary}", file=output)
        print(f"details={summary}", file=output)
