#!/usr/bin/env python3
"""Verify a packaged release archive.

  python3 tools/check_package.py dist/ISSPro98Recomp-v$(python3 tools/version.py)-steamdeck-x86_64.AppImage
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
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
    except OSError as exc:
        fail(f"check this AppImage on Linux: {archive.name}: {exc}")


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
    if archive.suffix == ".dmg":
        return dmg_members(archive)
    fail(f"unsupported archive: {archive}")
    return []


def check_names(names: list[str]) -> None:
    lowered = [name.replace("\\", "/") for name in names]
    linux_package = any(name.endswith("install.sh") for name in lowered) and any(
        name.endswith("setup.sh") for name in lowered
    ) and any(name.endswith("jogar.sh") for name in lowered)
    if not any(name.endswith("recomplauncher.json") for name in lowered):
        fail("archive is missing recomplauncher.json")
    if linux_package:
        for needed in ("install.sh", "setup.sh", "jogar.sh", "build-release/ISSPro98Recomp", "build-release/bios/openbios.bin", "overlay_toolchain/tcc/tcc"):
            if not any(name.endswith(needed) for name in lowered):
                fail(f"archive is missing {needed}")
        if not any(name.endswith("overlay_toolchain/python/bin/python3") for name in lowered):
            fail("archive is missing the bundled Python")
    elif not any(name.endswith("ISSPro98Recomp") or name.endswith("ISSPro98Recomp.app/Contents/MacOS/ISSPro98Recomp") for name in lowered):
        fail("archive is missing the game program")
    for name in lowered:
        base = Path(name).name
        suffix = Path(name).suffix.lower()
        if base == "openbios.bin" or "/toolchain/" in name.replace("\\", "/"):
            continue
        engine_fixture = (
            "kit/psxrecomp/" in name.replace("\\", "/")
            or "kit/recomp-ui/" in name.replace("\\", "/")
            or "/psxrecomp/" in name
            or name.startswith("psxrecomp/")
            or name.startswith("iss-pro-98/psxrecomp/")
            or "/recomp-ui/" in name
            or name.startswith("recomp-ui/")
        ) and suffix in {".mcd", ".mcr", ".bin"}
        if (suffix in FORBIDDEN_SUFFIXES and not engine_fixture) or (suffix == ".bin" and not engine_fixture):
            fail(f"archive contains a dump or retail BIOS: {name}")
        if base.upper().startswith("SCPH") and suffix != ".toml":
            fail(f"archive contains a dump or retail BIOS: {name}")
        if base in FORBIDDEN_NAMES:
            fail(f"archive contains player state or the boot executable: {name}")
        if base.startswith("SLES_012.18") and (
            base.endswith("_dispatch.c") or base.endswith("_full.c") or ("_full_" in base and base.endswith(".c"))
        ):
            fail(f"archive contains generated game C: {name}")
        if base.startswith("isspro_jogo."):
            fail(f"archive contains a compiled game module: {name}")
    if not any(name.endswith("psxrecomp-game") for name in lowered):
        fail("archive is missing the translator")
    if any(name.endswith("cmake-clang-v1-linux-x64.zip") for name in lowered):
        fail("archive contains the Linux compiler pack")
    if not linux_package and not any(
        name.endswith("cmake-clang-v1-macos-universal.zip")
        for name in lowered
    ):
        fail("archive is missing the compiler pack")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("archives", nargs="+", type=Path)
    args = parser.parse_args()
    for archive in args.archives:
        if not archive.is_file():
            fail(f"missing archive: {archive}")
        if archive.name.endswith(".AppImage") and archive.stat().st_size > 150 * 1024 * 1024:
            fail(f"Linux package is too large: {archive.stat().st_size} bytes")
        check_names(members(archive))
        print(f"package checks passed: {archive.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
