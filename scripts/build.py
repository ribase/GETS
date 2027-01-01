#!/usr/bin/env python3
"""Build the GETS NewGRF using the version from VERSION."""

from pathlib import Path
import hashlib
import importlib.metadata
import json
import os
import re
import shutil
import subprocess
import sys
import time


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
)


def build_fingerprint(previous_files: dict) -> tuple[str, dict]:
    digest = hashlib.sha256()
    for value in (sys.version, importlib.metadata.version("nml")):
        encoded = value.encode("utf-8")
        digest.update(len(encoded).to_bytes(8, "big"))
        digest.update(encoded)

    input_files = [ROOT / name for name in BUILD_INPUTS]
    input_files.extend((ROOT / "src").rglob("*.pnml"))
    input_files.extend(path for path in (ROOT / "gfx").rglob("*") if path.is_file())
    input_files.extend(path for path in (ROOT / "lang").rglob("*") if path.is_file())

    file_states = {}
    for path in sorted(set(input_files)):
        relative_path = path.relative_to(ROOT).as_posix()
        stat = path.stat()
        old_state = previous_files.get(relative_path, {})
        if not isinstance(old_state, dict):
            old_state = {}
        old_hash = old_state.get("sha256")
        try:
            old_hash_bytes = bytes.fromhex(old_hash) if isinstance(old_hash, str) else b""
        except ValueError:
            old_hash_bytes = b""
        if (
            old_state.get("size") == stat.st_size
            and old_state.get("mtime_ns") == stat.st_mtime_ns
            and len(old_hash_bytes) == 32
        ):
            file_hash = old_hash
            file_hash_bytes = old_hash_bytes
        else:
            file_digest = hashlib.sha256()
            with path.open("rb") as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    file_digest.update(chunk)
            file_hash = file_digest.hexdigest()
            file_hash_bytes = file_digest.digest()

        file_states[relative_path] = {
            "size": stat.st_size,
            "mtime_ns": stat.st_mtime_ns,
            "sha256": file_hash,
        }
        encoded_path = relative_path.encode("utf-8")
        digest.update(len(encoded_path).to_bytes(8, "big"))
        digest.update(encoded_path)
        digest.update(file_hash_bytes)

    return digest.hexdigest(), file_states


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
    compiled_grf = build_dir / "GETS2.grf"
    output = build_dir / f"gets{version}.grf"
    state_file = build_dir / "GETS2.build.json"

    if (
        os.environ.get("GETS_BUILD_CACHE_HIT") == "true"
        and nml_file.is_file()
        and compiled_grf.is_file()
        and state_file.is_file()
    ):
        shutil.copyfile(compiled_grf, output)
        print(f"Reused cached GRF: {output.relative_to(ROOT)}")
        return 0

    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
        if not isinstance(state, dict):
            state = {}
    except (OSError, json.JSONDecodeError):
        state = {}
    previous_files = state.get("files", {})
    if not isinstance(previous_files, dict):
        previous_files = {}

    fingerprint_started = time.perf_counter()
    fingerprint, file_states = build_fingerprint(previous_files)
    print(f"Checked build inputs in {time.perf_counter() - fingerprint_started:.2f} s", flush=True)

    if nml_file.is_file() and compiled_grf.is_file() and state_file.is_file():
        if state.get("fingerprint") == fingerprint:
            shutil.copyfile(compiled_grf, output)
            print(f"Build is up to date; skipping: {output.relative_to(ROOT)}")
            return 0

    stages = (
        (
            "NML patcher",
            [sys.executable, "nml_patcher.py", "-f", "GETS2.pnml", "-o", str(nml_file)],
        ),
        (
            "NML compiler",
            [sys.executable, "nmlc", "--verbosity=4", str(nml_file), "-o", str(compiled_grf)],
        ),
    )
    for name, command in stages:
        started = time.perf_counter()
        print(f"Starting {name}...", flush=True)
        try:
            subprocess.run(command, cwd=ROOT, check=True)
        finally:
            print(f"{name} finished in {time.perf_counter() - started:.2f} s", flush=True)

    temporary_state = state_file.with_suffix(state_file.suffix + ".tmp")
    temporary_state.write_text(
        json.dumps({"fingerprint": fingerprint, "files": file_states}, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    temporary_state.replace(state_file)
    shutil.copyfile(compiled_grf, output)
    print(f"Built {output.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Build failed: {error}", file=sys.stderr)
        raise SystemExit(1)
