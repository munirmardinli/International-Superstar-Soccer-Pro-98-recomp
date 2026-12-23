#!/usr/bin/env python3
"""Verify a packaged release archive and its SHA-256 sidecar.

  python3 tools/check_package.py dist/ISSPro98Recomp-v0.1.0-linux-x86_64.AppImage
"""
from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

FORBIDDEN_SUFFIXES = {".cue", ".iso", ".chd", ".img", ".mcd", ".mcr"}
FORBIDDEN_NAMES = {"settings.toml", "state.toml", "disc.cfg", "bios.cfg", "SLES_012.18"}


def fail(message: str) -> None:
    raise SystemExit(message)


def extract_appimage(archive: Path, tmp: str) -> None:
    archive.chmod(archive.stat().st_mode | 0o111)
    env = os.environ.copy()
    env["APPIMAGE_EXTRACT_AND_RUN"] = "1"
    try:
        subprocess.run(
            [str(archive.resolve()), "--appimage-extract"],
            cwd=tmp,
            env=env,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        return
    except OSError:
        pass
    # Check the AppImage in the Linux builder when this machine cannot run it.
    image = "iss-pro-98-linux-builder"
    subprocess.run(
        [
            "docker", "run", "--rm", "--platform", "linux/amd64",
            "-v", f"{archive.parent.resolve()}:/dist:ro",
            "-v", f"{Path(tmp).resolve()}:/out",
            "-w", "/out",
            "-e", "APPIMAGE_EXTRACT_AND_RUN=1",
            image,
            "bash", "-lc",
            f"cp '/dist/{archive.name}' /tmp/app.AppImage && chmod +x /tmp/app.AppImage && /tmp/app.AppImage --appimage-extract",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
    )


def appimage_members(archive: Path) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        extract_appimage(archive, tmp)
        root = Path(tmp) / "squashfs-root"
        if not root.is_dir():
            fail(f"AppImage did not extract: {archive}")
        return [path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()]


def dmg_members(archive: Path) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        mount = Path(tmp) / "mnt"
        mount.mkdir()
        subprocess.run(
            [
                "hdiutil", "attach", str(archive.resolve()),
                "-nobrowse", "-readonly", "-mountpoint", str(mount),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        try:
            return [path.relative_to(mount).as_posix() for path in mount.rglob("*") if path.is_file()]
        finally:
            subprocess.run(["hdiutil", "detach", str(mount), "-quiet"], check=False)


def members(archive: Path) -> list[str]:
    if archive.name.endswith(".AppImage"):
        return appimage_members(archive)
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as zf:
            return zf.namelist()
    if archive.suffix == ".dmg":
        return dmg_members(archive)
    if archive.name.endswith(".tar.xz"):
        with tarfile.open(archive, "r:xz") as tf:
            return tf.getnames()
    fail(f"unsupported archive: {archive}")
    return []


def check_names(names: list[str]) -> None:
    lowered = [name.replace("\\", "/") for name in names]
    if not any(name.endswith("recomplauncher.json") for name in lowered):
        fail("archive is missing recomplauncher.json")
    if not any(name.endswith("ISSPro98Recomp") for name in lowered):
        fail("archive is missing the game program")
    for name in lowered:
        base = Path(name).name
        suffix = Path(name).suffix.lower()
        if base == "openbios.bin" or "/toolchain/" in name.replace("\\", "/"):
            continue
        engine_fixture = (
            "kit/psxrecomp/" in name.replace("\\", "/")
            or "kit/recomp-ui/" in name.replace("\\", "/")
        ) and suffix in {".mcd", ".mcr"}
        if (suffix in FORBIDDEN_SUFFIXES and not engine_fixture) or suffix == ".bin":
            fail(f"archive contains a dump or retail BIOS: {name}")
        if base.upper().startswith("SCPH") and suffix != ".toml":
            fail(f"archive contains a dump or retail BIOS: {name}")
        if base in FORBIDDEN_NAMES:
            fail(f"archive contains player state or the boot executable: {name}")
        if base.endswith("_dispatch.c") or ("_full_" in base and base.endswith(".c")):
            fail(f"archive contains generated game C: {name}")
    if not any(name.endswith("psxrecomp-game") for name in lowered):
        fail("archive is missing the translator")
    if not any(
        name.endswith("cmake-clang-v1-linux-x64.zip")
        or name.endswith("cmake-clang-v1-macos-universal.zip")
        for name in lowered
    ):
        fail("archive is missing the compiler pack")


def check_sidecar(archive: Path) -> None:
    sidecar = archive.with_name(archive.name + ".sha256")
    if not sidecar.is_file():
        fail(f"missing checksum: {sidecar}")
    expected = sidecar.read_text(encoding="utf-8").split()[0]
    actual = hashlib.sha256(archive.read_bytes()).hexdigest()
    if expected != actual:
        fail(f"checksum mismatch for {archive.name}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("archives", nargs="+", type=Path)
    args = parser.parse_args()
    for archive in args.archives:
        if not archive.is_file():
            fail(f"missing archive: {archive}")
        check_sidecar(archive)
        check_names(members(archive))
        print(f"package checks passed: {archive.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
