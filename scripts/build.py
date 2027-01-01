#!/usr/bin/env python3
"""Build the GETS NewGRF using the version from VERSION."""

from pathlib import Path
import hashlib
import importlib.metadata
import json
import os
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
VERSION_FILE = ROOT / "VERSION"
VERSION_PATTERN = re.compile(r"\d+\.\d+(?:\.\d+)?(?:-[0-9A-Za-z.-]+)?\Z")
BUILD_INPUTS = (
    "GETS2.pnml",
    "custom_tags.txt",
    "nmlc",
    "nml_patcher.py",
    "requirements.txt",
    "scripts/build.py",
    "VERSION",
)


def build_fingerprint(version: str) -> str:
    digest = hashlib.sha256()
    digest.update(version.encode("utf-8"))
    digest.update(sys.version.encode("utf-8"))
    digest.update(importlib.metadata.version("nml").encode("utf-8"))

    input_files = [ROOT / name for name in BUILD_INPUTS]
    input_files.extend((ROOT / "src").rglob("*.pnml"))
    input_files.extend(path for path in (ROOT / "gfx").rglob("*") if path.is_file())
    input_files.extend(path for path in (ROOT / "lang").rglob("*") if path.is_file())

    for path in sorted(input_files):
        relative_path = path.relative_to(ROOT).as_posix()
        digest.update(relative_path.encode("utf-8"))
        with path.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)

    return digest.hexdigest()


def read_version() -> str:
    version = os.environ.get("GETS_BUILD_VERSION")
    if version is None:
        version = VERSION_FILE.read_text(encoding="utf-8").strip()
    if not VERSION_PATTERN.fullmatch(version):
        raise ValueError(f"Invalid version in {VERSION_FILE}: {version!r}")
    return version


def main() -> int:
    version = read_version()
    build_dir = ROOT / "build"
    build_dir.mkdir(exist_ok=True)
    nml_file = build_dir / "GETS2.nml"
    output = build_dir / f"gets{version}.grf"
    state_file = build_dir / f"gets{version}.build.json"
    fingerprint = build_fingerprint(version)

    if nml_file.is_file() and output.is_file() and state_file.is_file():
        try:
            state = json.loads(state_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            state = {}
        if state.get("fingerprint") == fingerprint:
            print(f"Build is up to date; skipping: {output.relative_to(ROOT)}")
            return 0

    subprocess.run(
        [sys.executable, "nml_patcher.py", "-f", "GETS2.pnml", "-o", str(nml_file)],
        cwd=ROOT,
        check=True,
    )
    subprocess.run(
        [sys.executable, "nmlc", str(nml_file), "-o", str(output)],
        cwd=ROOT,
        check=True,
    )
    state_file.write_text(
        json.dumps({"fingerprint": fingerprint}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Built {output.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Build failed: {error}", file=sys.stderr)
        raise SystemExit(1)
