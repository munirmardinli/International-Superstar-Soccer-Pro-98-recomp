#!/usr/bin/env python3
"""Checks that can run without the game disc.

Fails if the repository tracks a dump, a retail BIOS, generated game C, or
player state. Also checks the version file, the release manifest, and, when
asked, that a tag matches VERSION.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?$")
FORBIDDEN_SUFFIXES = {".cue", ".bin", ".iso", ".chd", ".img", ".mcd", ".mcr", ".exe"}
REQUIRED = (
    "VERSION",
    "README.md",
    "CHANGELOG.md",
    "recomplauncher.json",
    "title.toml",
    "game.toml",
    "assets/psxrecomp.png",
    "assets/psxrecomp.ico",
    "packaging/package_release.py",
    "tools/player_kit.py",
    "tools/version.py",
    "packaging/player/launch.py",
    "packaging/linux/ISSPro98Recomp",
    "packaging/macos/ISSPro98Recomp",
    "install.sh",
    "setup.sh",
    "jogar.sh",
    "installer/make_package.py",
    "modulo/construir_modulo.py",
    "docs/README.md",
    ".github/workflows/steamdeck.yml",
    ".github/workflows/linux-arm64.yml",
    ".github/workflows/macos.yml",
    ".github/workflows/release.yml",
    "psxrecomp/psxrecomp_cli.py",
    "psxrecomp/recompiler/CMakeLists.txt",
    "recomp-ui/recomp_ui.cmake",
)


def fail(message: str) -> None:
    raise SystemExit(message)


def tracked_files() -> list[str]:
    out = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    return [item.decode("utf-8") for item in out.split(b"\0") if item]


def check_tracked(paths: list[str]) -> None:
    for relative in paths:
        path = Path(relative)
        name = path.name
        suffix = path.suffix.lower()
        if relative.startswith((
            "disc/",
            "game/",
            "build/",
            "dist/",
            "saves/",
            "recompdata/",
            "International Superstar Soccer Pro 98/",
        )):
            fail(f"tracked player or build path: {relative}")
        if suffix in FORBIDDEN_SUFFIXES or name.upper().startswith("SCPH"):
            fail(f"tracked dump or retail BIOS: {relative}")
        if name.startswith("SLES_012.18") and (
            name.endswith("_dispatch.c") or name.endswith("_full.c") or "_full_" in name
        ):
            fail(f"tracked generated game C: {relative}")


def check_version(tag: str | None) -> str:
    sys.path.insert(0, str(ROOT / "tools"))
    from version import version as read_version
    version = read_version()
    if not VERSION_RE.fullmatch(version):
        fail(f"VERSION is not a release version: {version}")
    if tag:
        expected = f"v{version}"
        if tag != expected:
            fail(f"tag {tag} does not match VERSION {version}; expected {expected}")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    if f"## {version}" not in changelog:
        fail(f"CHANGELOG.md has no section for {version}")
    if (ROOT / ".env").is_file():
        fail("the release version belongs in VERSION")
    pinned = re.compile(
        r"ISSPro98Recomp-v([0-9]+\.[0-9]+\.[0-9]+(?:-(?!linux|macos|steamdeck|windows)[0-9A-Za-z.-]+)?)"
    )
    for relative in tracked_files():
        if relative in ("psxrecomp", "recomp-ui") or relative == "CHANGELOG.md" or relative.startswith(("psxrecomp/", "recomp-ui/")):
            continue
        text = (ROOT / relative).read_text(encoding="utf-8", errors="replace")
        for found in pinned.findall(text):
            if found != version:
                fail(f"{relative} names version {found}, VERSION is {version}")
    return version


def check_submodules() -> None:
    pins = {}
    for line in (ROOT / "framework_pins.txt").read_text(encoding="utf-8").splitlines():
        name, commit = line.split()
        pins[name] = commit
    recorded = {}
    for line in subprocess.check_output(["git", "ls-files", "-s", "psxrecomp", "recomp-ui"], cwd=ROOT, text=True).splitlines():
        mode, commit, _stage, name = line.split()
        if mode != "160000":
            fail(f"{name} is not recorded as a submodule")
        recorded[name] = commit
    for name in ("psxrecomp", "recomp-ui"):
        if name not in recorded:
            fail(f"{name} is missing from the repository")
        if recorded[name] != pins.get(name):
            fail(f"{name} is {recorded[name]}, framework_pins.txt is {pins.get(name)}")
        head = subprocess.check_output(["git", "-C", str(ROOT / name), "rev-parse", "HEAD"], text=True).strip()
        if head != recorded[name]:
            fail(f"{name} checkout is {head}, the repository records {recorded[name]}")


def check_manifest() -> None:
    manifest = json.loads((ROOT / "recomplauncher.json").read_text(encoding="utf-8"))
    if manifest.get("format") != 1:
        fail("recomplauncher.json format must be 1")
    prepare = manifest.get("prepare", {}).get("program", [])
    programs = manifest.get("start", {}).get("program", [])
    for needed in ("ISSPro98Recomp.app", "setup.sh", "ISSPro98Recomp"):
        if needed not in prepare:
            fail(f"recomplauncher.json prepare.program is missing {needed}")
    for needed in ("ISSPro98Recomp.app", "jogar.sh", "ISSPro98Recomp"):
        if needed not in programs:
            fail(f"recomplauncher.json start.program is missing {needed}")
    if os.environ.get("CHECK_SCHEMA") != "1":
        return
    try:
        import jsonschema
    except ImportError as exc:
        fail("CHECK_SCHEMA=1 needs the jsonschema package")
    schema_url = manifest["$schema"]
    with urllib.request.urlopen(schema_url, timeout=30) as response:
        schema = json.loads(response.read().decode("utf-8"))
    jsonschema.validate(manifest, schema)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", default="")
    args = parser.parse_args()
    for relative in REQUIRED:
        if not (ROOT / relative).is_file():
            fail(f"missing {relative}")
    check_tracked(tracked_files())
    check_submodules()
    version = check_version(args.tag or None)
    check_manifest()
    print(f"repository checks passed for {version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
