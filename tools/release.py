#!/usr/bin/env python3
"""Build, package, and optionally publish a release for this machine.

No disc is read. The package is the player kit: translator, compiler
pack, and sources. The player's own cue stays on their computer.

  python3 tools/release.py
  python3 tools/release.py --publish
  python3 tools/release.py --publish-only
"""
from __future__ import annotations

import argparse
import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(argv: list[str]) -> None:
    print("+ " + " ".join(argv), flush=True)
    subprocess.run(argv, cwd=ROOT, check=True)


def version() -> str:
    return (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def host_package_names() -> list[str]:
    ver = version()
    if platform.system() == "Darwin":
        machine = platform.machine().lower()
        arch = "arm64" if machine in {"arm64", "aarch64"} else "x86_64"
        return [
            f"ISSPro98Recomp-v{ver}-macos-{arch}.dmg",
            f"ISSPro98Recomp-v{ver}-macos-{arch}.zip",
        ]
    return [
        f"ISSPro98Recomp-v{ver}-steamdeck-x86_64.AppImage",
        f"ISSPro98Recomp-v{ver}-steamdeck-x86_64.tar.xz",
    ]


def release_packages() -> list[Path]:
    dist = ROOT / "dist"
    found = [dist / name for name in host_package_names() if (dist / name).is_file()]
    if not found:
        raise SystemExit("missing release package")
    return found


def release_notes() -> str:
    version_heading = f"## {version()}"
    lines = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").splitlines()
    collected: list[str] = []
    printing = False
    for line in lines:
        if line == version_heading:
            printing = True
            continue
        if printing and line.startswith("## "):
            break
        if printing:
            collected.append(line)
    text = "\n".join(collected).strip()
    return text + "\n" if text else (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")


def publish() -> None:
    tag = f"v{version()}"
    remote = subprocess.run(
        ["git", "remote"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()
    if not remote:
        raise SystemExit("no git remote; add one before publishing")
    notes = ROOT / "dist" / "release-notes.md"
    notes.parent.mkdir(parents=True, exist_ok=True)
    notes.write_text(release_notes(), encoding="utf-8")
    existing = subprocess.run(
        ["gh", "release", "view", tag], cwd=ROOT, capture_output=True, text=True
    )
    assets: list[str] = []
    for archive in release_packages():
        assets.append(str(archive))
        assets.append(str(archive.with_name(archive.name + ".sha256")))
    prerelease = "true" if "-" in version() else "false"
    if existing.returncode == 0:
        run([
            "gh", "release", "edit", tag,
            "--title", tag,
            "--notes-file", str(notes),
            f"--prerelease={prerelease}",
        ])
        run(["gh", "release", "upload", tag, *assets, "--clobber"])
    else:
        run([
            "gh", "release", "create", tag,
            "--title", tag,
            "--notes-file", str(notes),
            f"--prerelease={prerelease}",
            *assets,
        ])
    print(f"published {tag}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-build", action="store_true")
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--publish-only", action="store_true")
    args = parser.parse_args()
    if args.publish_only:
        built = release_packages()
        check = [sys.executable, "tools/check_package.py", *[str(path) for path in built]]
        run(check)
        publish()
        return 0
    tag = os.environ.get("GITHUB_REF_NAME", "") if os.environ.get("GITHUB_REF_TYPE") == "tag" else ""
    check = [sys.executable, "tools/check_repo.py"]
    if tag:
        check += ["--tag", tag]
    run(check)
    if not args.skip_build:
        if platform.system() == "Darwin":
            build = ROOT / "psxrecomp" / "recompiler" / "build-macos"
            run([
                "cmake", "-S", "psxrecomp/recompiler", "-B", str(build),
                "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release",
            ])
            run(["cmake", "--build", str(build), "--parallel", "--target", "psxrecomp-game", "--target", "psxrecomp-bios"])
        else:
            run([sys.executable, "psxrecomp/psxrecomp_cli.py", "ensure-emitters", "--project-root", "."])
        run([sys.executable, "tools/player_kit.py", "package"])
    built = release_packages()
    smoke_targets = [
        path for path in built
        if path.name.endswith((".AppImage", ".zip", ".dmg"))
    ]
    for package in smoke_targets:
        run([sys.executable, "tools/player_kit.py", "smoke", str(package)])
    run([sys.executable, "tools/check_package.py", *[str(path) for path in built]])
    if args.publish:
        release_packages()
        publish()
    return 0


if __name__ == "__main__":
    sys.exit(main())
