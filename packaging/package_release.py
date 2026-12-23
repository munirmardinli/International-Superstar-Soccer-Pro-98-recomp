#!/usr/bin/env python3
"""Pack the Linux player release for RecompLauncher.

Copies the built program, OpenBIOS, assets, and recomplauncher.json.
Never copies a disc image, a retail BIOS, saves, or generated C.

  python3 packaging/package_release.py --build-dir build/release
"""
from __future__ import annotations

import argparse
import hashlib
import os
import platform
import shutil
import stat
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXE = "ISSPro98Recomp"
FORBIDDEN_SUFFIXES = {".cue", ".bin", ".iso", ".chd", ".img", ".mcd", ".mcr"}


def version() -> str:
    return (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def copy_tree(src: Path, dst: Path) -> None:
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)


def stage_payload(build_dir: Path, payload: Path) -> None:
    if payload.exists():
        shutil.rmtree(payload)
    payload.mkdir(parents=True)
    built = build_dir / EXE
    if not built.is_file():
        raise SystemExit(f"missing built program: {built}")
    shutil.copy2(built, payload / EXE)
    for name in ("game.toml", "assets", "bios"):
        src = build_dir / name
        if src.exists():
            dest = payload / name
            if src.is_dir():
                copy_tree(src, dest)
            else:
                shutil.copy2(src, dest)
    bundled = build_dir / "mods" / "bundled"
    if bundled.is_dir():
        copy_tree(bundled, payload / "mods" / "bundled")
    # Player packages must not remember a developer disc path.
    game_toml = payload / "game.toml"
    if game_toml.is_file():
        lines = []
        for line in game_toml.read_text(encoding="utf-8").splitlines():
            if line.startswith("disc = "):
                continue
            lines.append(line)
        game_toml.write_text("\n".join(lines) + "\n", encoding="utf-8")
    shutil.copy2(ROOT / "recomplauncher.json", payload / "recomplauncher.json")
    shutil.copy2(ROOT / "README.md", payload / "README.md")
    shutil.copy2(ROOT / "CHANGELOG.md", payload / "CHANGELOG.md")
    start_here = ROOT / "packaging" / "release" / "START_HERE.txt"
    if start_here.is_file():
        text = start_here.read_text(encoding="utf-8").replace("@VERSION@", version())
        (payload / "START_HERE.txt").write_text(text, encoding="utf-8")
    docs = ROOT / "docs"
    if docs.is_dir():
        copy_tree(docs, payload / "docs")
    icon = ROOT / "assets" / "psxrecomp.png"
    if icon.is_file():
        (payload / "assets").mkdir(exist_ok=True)
        shutil.copy2(icon, payload / "assets" / "psxrecomp.png")
        shutil.copy2(icon, payload / "ISSPro98Recomp.png")
    preview = ROOT / "assets" / "icon.png"
    if preview.is_file():
        (payload / "assets").mkdir(exist_ok=True)
        shutil.copy2(preview, payload / "assets" / "icon.png")
    for path in payload.rglob("*"):
        if path.name == "openbios.bin":
            continue
        if path.suffix.lower() in FORBIDDEN_SUFFIXES or path.name.upper().startswith("SCPH"):
            raise SystemExit(f"refusing to package game or BIOS dump: {path}")
        if path.name in {"settings.toml", "state.toml", "disc.cfg", "bios.cfg"}:
            raise SystemExit(f"refusing to package player state: {path}")


def write_tar(folder: Path, archive: Path) -> None:
    if archive.exists():
        archive.unlink()
    with tarfile.open(archive, "w:xz") as tf:
        tf.add(folder, arcname=folder.name)


def write_sha256(archive: Path) -> Path:
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    sidecar = archive.with_name(archive.name + ".sha256")
    sidecar.write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
    return sidecar


def package_linux(payload: Path, out_dir: Path, ver: str) -> list[Path]:
    folder = out_dir / f"{EXE}-v{ver}-linux"
    if folder.exists():
        shutil.rmtree(folder)
    copy_tree(payload, folder)
    tarball = out_dir / f"{EXE}-v{ver}-linux-x86_64.tar.xz"
    write_tar(folder, tarball)
    write_sha256(tarball)
    made = [tarball]
    appimagetool = shutil.which("appimagetool")
    if not appimagetool:
        raise SystemExit("appimagetool not found; the Linux release is the AppImage")
    appdir = out_dir / f"{EXE}.AppDir"
    if appdir.exists():
        shutil.rmtree(appdir)
    (appdir / "usr" / "bin").mkdir(parents=True)
    for item in payload.iterdir():
        dest = appdir / "usr" / "bin" / item.name
        if item.is_dir():
            copy_tree(item, dest)
        else:
            shutil.copy2(item, dest)
    shutil.copy2(ROOT / "recomplauncher.json", appdir / "recomplauncher.json")
    shutil.copy2(ROOT / "packaging" / "linux" / "AppRun", appdir / "AppRun")
    os.chmod(appdir / "AppRun", os.stat(appdir / "AppRun").st_mode | stat.S_IEXEC)
    shutil.copy2(ROOT / "packaging" / "linux" / "ISSPro98Recomp.desktop",
                 appdir / "ISSPro98Recomp.desktop")
    icon = ROOT / "assets" / "psxrecomp.png"
    if not icon.is_file():
        icon = payload / "assets" / "psxrecomp.png"
    if icon.is_file():
        shutil.copy2(icon, appdir / "ISSPro98Recomp.png")
        shutil.copy2(icon, folder / "ISSPro98Recomp.png")
    image = out_dir / f"{EXE}-v{ver}-linux-x86_64.AppImage"
    env = os.environ.copy()
    env["ARCH"] = "x86_64"
    subprocess.check_call([appimagetool, str(appdir), str(image)], env=env)
    write_sha256(image)
    made.append(image)
    return made


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-dir", default="build/release")
    parser.add_argument("--out-dir", default="dist")
    args = parser.parse_args()
    if platform.system() != "Linux" or platform.machine().lower() not in {"x86_64", "amd64"}:
        raise SystemExit("package the Linux release with ./build-docker.sh")
    build_dir = (ROOT / args.build_dir).resolve()
    out_dir = (ROOT / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = out_dir / "payload"
    stage_payload(build_dir, payload)
    archives = package_linux(payload, out_dir, version())
    for path in archives:
        print(path)
        print(path.with_name(path.name + ".sha256"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
