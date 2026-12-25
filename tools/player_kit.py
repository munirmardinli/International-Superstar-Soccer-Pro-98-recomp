#!/usr/bin/env python3
"""Pack the Steam Deck or macOS player kit. GitHub builds this without a disc.

The kit contains the translator, the compiler pack, and the sources needed
to build the game. The player's own cue stays on their computer.

  python3 tools/player_kit.py package
  python3 tools/player_kit.py smoke dist/ISSPro98Recomp-v$(python3 tools/version.py)-steamdeck-x86_64.AppImage
  python3 tools/player_kit.py smoke dist/ISSPro98Recomp-v$(python3 tools/version.py)-macos-arm64.zip
"""
from __future__ import annotations

import argparse
import hashlib
import os
import platform
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from version import version
EXE = "ISSPro98Recomp"
PACKAGE = "ISSPro98Recomp"
TOOLCHAIN_TAG = "v1.0.14"
LINUX_TOOLCHAIN_ZIP = "cmake-clang-v1-linux-x64.zip"
LINUX_TOOLCHAIN_SIZE = 833435449
MACOS_TOOLCHAIN_ZIP = "cmake-clang-v1-macos-universal.zip"
MACOS_TOOLCHAIN_SIZE = 95921806
COPY_NAMES = (
    "CMakeLists.txt",
    "VERSION",
    "README.md",
    "CHANGELOG.md",
    "recomplauncher.json",
    "title.toml",
    "game.toml",
    "assets",
    "seeds",
    "mods",
    "docs",
    "packaging",
    "patches",
    "tools",
    "psxrecomp",
    "recomp-ui",
)
SKIP_DIR_NAMES = {".git", "build", "dist", "disc", "__pycache__", ".cache"}


def fail(message: str) -> None:
    raise SystemExit(message)


def ignore_copy(directory: str, names: list[str]) -> set[str]:
    skipped = set()
    for name in names:
        path = Path(directory) / name
        if name in SKIP_DIR_NAMES or name == "CMakeFiles" or name.endswith(".pyc"):
            skipped.add(name)
        elif path.is_dir() and name.startswith("build"):
            skipped.add(name)
        if name.endswith("_dispatch.c") or name.endswith("_full.c") or "_full_" in name and name.endswith(".c"):
            skipped.add(name)
    return skipped


def copy_item(src: Path, dst: Path) -> None:
    if src.is_dir():
        shutil.copytree(src, dst, ignore=ignore_copy, symlinks=True, dirs_exist_ok=True)
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def strip_disc(game_toml: Path) -> None:
    lines = []
    for line in game_toml.read_text(encoding="utf-8").splitlines():
        if line.startswith("disc = "):
            continue
        lines.append(line)
    game_toml.write_text("\n".join(lines) + "\n", encoding="utf-8")


def host_kind() -> str:
    system = platform.system()
    machine = platform.machine().lower()
    if system == "Linux" and machine in {"x86_64", "amd64"}:
        return "linux"
    if system == "Darwin":
        return "macos"
    fail("package the player kit on Linux x86-64 or on macOS")
    return ""


def macos_arch() -> str:
    machine = platform.machine().lower()
    if machine in {"arm64", "aarch64"}:
        return "arm64"
    if machine in {"x86_64", "amd64"}:
        return "x86_64"
    fail(f"unsupported macOS architecture: {machine}")
    return machine


def toolchain_zip() -> str:
    return MACOS_TOOLCHAIN_ZIP if host_kind() == "macos" else LINUX_TOOLCHAIN_ZIP


def toolchain_size() -> int:
    return MACOS_TOOLCHAIN_SIZE if host_kind() == "macos" else LINUX_TOOLCHAIN_SIZE


def emitter(name: str) -> Path:
    candidates = []
    if host_kind() == "macos":
        candidates.append(ROOT / "psxrecomp" / "recompiler" / "build-macos" / name)
    candidates.append(ROOT / "psxrecomp" / "recompiler" / "build" / name)
    path = next((item for item in candidates if item.is_file()), None)
    if path is None:
        fail(f"missing emitter: {name}")
    kind = subprocess.check_output(["file", "-b", str(path)], text=True)
    if host_kind() == "linux":
        if "ELF" not in kind or "x86-64" not in kind:
            fail(f"{name} is not a Linux x86-64 program: {kind.strip()}")
    elif "Mach-O" not in kind:
        fail(f"{name} is not a macOS program: {kind.strip()}")
    return path


def download_toolchain(cache: Path) -> Path:
    cache.mkdir(parents=True, exist_ok=True)
    archive_name = toolchain_zip()
    expected = toolchain_size()
    archive = cache / archive_name
    if archive.is_file() and archive.stat().st_size == expected:
        return archive
    print(f"Downloading {archive_name}", file=sys.stderr, flush=True)
    tmp = archive.with_suffix(".part")
    url = (
        "https://github.com/RetroPortingToolKit/RetroPorting-Toolchains/"
        f"releases/download/{TOOLCHAIN_TAG}/{archive_name}"
    )
    urllib.request.urlretrieve(url, tmp)
    if tmp.stat().st_size != expected:
        fail(f"unexpected compiler pack size: {tmp.stat().st_size}")
    tmp.replace(archive)
    return archive


def write_sha256(archive: Path) -> Path:
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    sidecar = archive.with_name(archive.name + ".sha256")
    sidecar.write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
    return sidecar


LIBWEBP_ARCHIVE = "libwebp-4fa21912338357f89e4fd51cf2368325b59e9bd9.tar.gz"
LIBWEBP_SHA256 = "923f3382a47a2af185c3240c954cf004428b237bd7317413a95146d01eb4b94b"
LIBWEBP_URL = (
    "https://codeload.github.com/webmproject/libwebp/tar.gz/"
    "4fa21912338357f89e4fd51cf2368325b59e9bd9"
)


def vendor_libwebp(kit: Path) -> None:
    """Keep the Deck build offline. SteamOS cannot install libwebp headers."""
    destination = kit / "psxrecomp" / "third_party" / LIBWEBP_ARCHIVE
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_file() and hashlib.sha256(destination.read_bytes()).hexdigest() == LIBWEBP_SHA256:
        return
    cache = ROOT / "build" / "player-kit" / LIBWEBP_ARCHIVE
    cache.parent.mkdir(parents=True, exist_ok=True)
    if not cache.is_file() or hashlib.sha256(cache.read_bytes()).hexdigest() != LIBWEBP_SHA256:
        print(f"Downloading {LIBWEBP_ARCHIVE}", file=sys.stderr, flush=True)
        partial = cache.with_suffix(".part")
        urllib.request.urlretrieve(LIBWEBP_URL, partial)
        digest = hashlib.sha256(partial.read_bytes()).hexdigest()
        if digest != LIBWEBP_SHA256:
            partial.unlink(missing_ok=True)
            fail(f"libwebp archive hash mismatch: {digest}")
        partial.replace(cache)
    shutil.copy2(cache, destination)


def apply_data_patch(kit: Path) -> None:
    subprocess.check_call(
        [
            sys.executable,
            str(ROOT / "tools" / "apply_data_patch.py"),
            "--engine",
            str(kit / "psxrecomp"),
        ]
    )
    main = (kit / "psxrecomp" / "runtime" / "src" / "main.cpp").read_text(encoding="utf-8")
    binds = (kit / "psxrecomp" / "runtime" / "src" / "psx_keybinds.c").read_text(encoding="utf-8")
    if "recomp_launcher_data_dir" not in main or "RECOMPLAUNCHER_DATA" not in binds:
        fail("player kit is missing the RecompLauncher data paths")


def stage_kit(stage: Path, toolchain: Path) -> Path:
    kit = stage / "usr" / "kit"
    if stage.exists():
        shutil.rmtree(stage)
    kit.mkdir(parents=True)
    for name in COPY_NAMES:
        src = ROOT / name
        if src.exists():
            copy_item(src, kit / name)
    strip_disc(kit / "game.toml")
    apply_data_patch(kit)
    vendor_libwebp(kit)
    emitters = kit / "psxrecomp" / "recompiler" / "build"
    emitters.mkdir(parents=True, exist_ok=True)
    for name in ("psxrecomp-game", "psxrecomp-bios"):
        shutil.copy2(emitter(name), emitters / name)
        (emitters / name).chmod(0o755)
    toolchain_dir = kit / "toolchain"
    toolchain_dir.mkdir()
    shutil.copy2(toolchain, toolchain_dir / toolchain.name)
    launcher = stage / "usr" / "bin" / EXE
    launcher.parent.mkdir(parents=True)
    shutil.copy2(ROOT / "packaging" / "linux" / EXE, launcher)
    launcher.chmod(0o755)
    shutil.copy2(ROOT / "recomplauncher.json", stage / "recomplauncher.json")
    shutil.copy2(ROOT / "packaging" / "linux" / "AppRun", stage / "AppRun")
    (stage / "AppRun").chmod(0o755)
    shutil.copy2(
        ROOT / "packaging" / "linux" / "ISSPro98Recomp.desktop",
        stage / "ISSPro98Recomp.desktop",
    )
    icon = ROOT / "assets" / "psxrecomp.png"
    shutil.copy2(icon, stage / "ISSPro98Recomp.png")
    start = ROOT / "packaging" / "release" / "START_HERE.txt"
    text = start.read_text(encoding="utf-8").replace("@VERSION@", version())
    (kit / "START_HERE.txt").write_text(text, encoding="utf-8")
    for path in kit.rglob("*"):
        if not path.is_file():
            continue
        name = path.name
        if name.endswith("_dispatch.c") or ("_full_" in name and name.endswith(".c")):
            fail(f"kit contains generated game C: {path}")
        if path.suffix.lower() in {".cue", ".iso", ".chd", ".img"} or name == "SLES_012.18":
            fail(f"kit contains a disc file: {path}")
    return kit


def write_info_plist(app: Path) -> None:
    plist = app / "Contents" / "Info.plist"
    plist.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleDevelopmentRegion</key>
  <string>en</string>
  <key>CFBundleDisplayName</key>
  <string>International Superstar Soccer Pro '98</string>
  <key>CFBundleExecutable</key>
  <string>ISSPro98Recomp</string>
  <key>CFBundleIconFile</key>
  <string>ISSPro98Recomp</string>
  <key>CFBundleIdentifier</key>
  <string>com.munirmardinli.isspro98recomp</string>
  <key>CFBundleInfoDictionaryVersion</key>
  <string>6.0</string>
  <key>CFBundleName</key>
  <string>ISSPro98Recomp</string>
  <key>CFBundlePackageType</key>
  <string>APPL</string>
  <key>CFBundleShortVersionString</key>
  <string>VERSION_PLACEHOLDER</string>
  <key>CFBundleVersion</key>
  <string>VERSION_PLACEHOLDER</string>
  <key>NSHighResolutionCapable</key>
  <true/>
</dict>
</plist>
""".replace("VERSION_PLACEHOLDER", version()),
        encoding="utf-8",
    )


def stage_macos_app(stage: Path, toolchain: Path) -> Path:
    if stage.exists():
        shutil.rmtree(stage)
    app = stage / f"{EXE}.app"
    macos_dir = app / "Contents" / "MacOS"
    resources = app / "Contents" / "Resources"
    macos_dir.mkdir(parents=True)
    resources.mkdir(parents=True)
    kit = resources / "kit"
    kit.mkdir()
    for name in COPY_NAMES:
        src = ROOT / name
        if src.exists():
            copy_item(src, kit / name)
    strip_disc(kit / "game.toml")
    apply_data_patch(kit)
    vendor_libwebp(kit)
    emitters = kit / "psxrecomp" / "recompiler" / "build"
    emitters.mkdir(parents=True, exist_ok=True)
    for name in ("psxrecomp-game", "psxrecomp-bios"):
        shutil.copy2(emitter(name), emitters / name)
        (emitters / name).chmod(0o755)
    toolchain_dir = kit / "toolchain"
    toolchain_dir.mkdir()
    shutil.copy2(toolchain, toolchain_dir / toolchain.name)
    launcher = macos_dir / EXE
    shutil.copy2(ROOT / "packaging" / "macos" / EXE, launcher)
    launcher.chmod(0o755)
    write_info_plist(app)
    icon = ROOT / "assets" / "psxrecomp.png"
    shutil.copy2(icon, resources / "ISSPro98Recomp.png")
    start = ROOT / "packaging" / "release" / "START_HERE.txt"
    text = start.read_text(encoding="utf-8").replace("@VERSION@", version())
    (kit / "START_HERE.txt").write_text(text, encoding="utf-8")
    shutil.copy2(ROOT / "recomplauncher.json", stage / "recomplauncher.json")
    for path in kit.rglob("*"):
        if not path.is_file():
            continue
        name = path.name
        if name.endswith("_dispatch.c") or ("_full_" in name and name.endswith(".c")):
            fail(f"kit contains generated game C: {path}")
        if path.suffix.lower() in {".cue", ".iso", ".chd", ".img"} or name == "SLES_012.18":
            fail(f"kit contains a disc file: {path}")
    return app


def package_linux(toolchain: Path) -> None:
    appimagetool = shutil.which("appimagetool")
    if not appimagetool:
        fail("appimagetool not found")
    out = ROOT / "dist"
    out.mkdir(parents=True, exist_ok=True)
    ver = version()
    with tempfile.TemporaryDirectory(prefix="iss98-kit-") as tmp:
        stage = Path(tmp) / f"{EXE}.AppDir"
        stage_kit(stage, toolchain)
        folder = out / f"{PACKAGE}-v{ver}-steamdeck"
        if folder.exists():
            shutil.rmtree(folder)
        shutil.copytree(stage, folder, symlinks=True)
        tarball = out / f"{PACKAGE}-v{ver}-steamdeck-x86_64.tar.xz"
        if tarball.exists():
            tarball.unlink()
        with tarfile.open(tarball, "w:xz") as tar:
            tar.add(folder, arcname=folder.name)
        write_sha256(tarball)
        image = out / f"{PACKAGE}-v{ver}-steamdeck-x86_64.AppImage"
        if image.exists():
            image.unlink()
        env = os.environ.copy()
        env["ARCH"] = "x86_64"
        subprocess.check_call([appimagetool, str(stage), str(image)], env=env)
        image.chmod(image.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        write_sha256(image)
        print(image)
        print(image.with_name(image.name + ".sha256"))


def package_macos(toolchain: Path) -> None:
    out = ROOT / "dist"
    out.mkdir(parents=True, exist_ok=True)
    ver = version()
    arch = macos_arch()
    with tempfile.TemporaryDirectory(prefix="iss98-mac-") as tmp:
        stage = Path(tmp) / f"{PACKAGE}-v{ver}-macos-{arch}"
        app = stage_macos_app(stage, toolchain)
        subprocess.check_call(["codesign", "-s", "-", "--force", "--deep", str(app)])
        archive = out / f"{PACKAGE}-v{ver}-macos-{arch}.zip"
        if archive.exists():
            archive.unlink()
        subprocess.check_call(["ditto", "-c", "-k", "--keepParent", str(stage), str(archive)])
        write_sha256(archive)
        image = out / f"{PACKAGE}-v{ver}-macos-{arch}.dmg"
        if image.exists():
            image.unlink()
        created = False
        for attempt in range(1, 6):
            result = subprocess.run([
                "hdiutil", "create",
                "-volname", "ISS Pro 98",
                "-srcfolder", str(stage),
                "-ov",
                "-format", "UDZO",
                str(image),
            ])
            if result.returncode == 0:
                created = True
                break
            print(f"hdiutil create failed ({attempt}/5)", file=sys.stderr, flush=True)
            subprocess.run(["sleep", "2"], check=False)
        if not created:
            fail(f"could not create {image.name}")
        write_sha256(image)
        print(archive)
        print(archive.with_name(archive.name + ".sha256"))
        print(image)
        print(image.with_name(image.name + ".sha256"))


def package() -> None:
    kind = host_kind()
    toolchain = download_toolchain(ROOT / "build" / "player-kit")
    if kind == "linux":
        package_linux(toolchain)
        return
    package_macos(toolchain)


def smoke(archive: Path) -> None:
    if not archive.is_file():
        fail(f"missing package: {archive}")
    mount = None
    with tempfile.TemporaryDirectory(prefix="iss98-smoke-") as tmp:
        root = Path(tmp)
        try:
            smoke_tree(archive, root)
        finally:
            attached = root / "mnt"
            if attached.is_dir():
                subprocess.run(["hdiutil", "detach", str(attached), "-quiet"], check=False)


def smoke_tree(archive: Path, root: Path) -> None:
        if archive.name.endswith(".AppImage"):
            archive.chmod(archive.stat().st_mode | 0o111)
            try:
                subprocess.check_call(
                    [str(archive.resolve()), "--appimage-extract"],
                    cwd=root,
                    env={**os.environ, "APPIMAGE_EXTRACT_AND_RUN": "1"},
                    stdout=subprocess.DEVNULL,
                )
            except OSError as exc:
                fail(f"smoke this AppImage on Linux: {archive.name}: {exc}")
            tree = root / "squashfs-root"
        elif archive.suffix == ".zip":
            subprocess.check_call(["ditto", "-x", "-k", str(archive), str(root)])
            tree = root
            nested = root / f"{PACKAGE}-v{version()}-macos-{macos_arch()}"
            if nested.is_dir():
                tree = nested
        elif archive.suffix == ".dmg":
            mount = root / "mnt"
            mount.mkdir()
            subprocess.check_call([
                "hdiutil", "attach", str(archive),
                "-nobrowse", "-readonly", "-mountpoint", str(mount),
            ])
            tree = mount
        else:
            with tarfile.open(archive, "r:xz") as tar:
                tar.extractall(root)
            tree = next(path for path in root.iterdir() if path.is_dir())
        if archive.suffix in {".zip", ".dmg"}:
            launcher = tree / f"{EXE}.app" / "Contents" / "MacOS" / EXE
            kit = tree / f"{EXE}.app" / "Contents" / "Resources" / "kit"
        else:
            launcher = tree / "usr" / "bin" / EXE
            kit = tree / "usr" / "kit"
        if not launcher.is_file() or not (kit / "recomplauncher.json").is_file():
            fail("package is missing the player kit")
        packs = list((kit / "toolchain").glob("cmake-clang-v1-*.zip"))
        if not packs:
            fail("package is missing the compiler pack")
        for needed in (
            kit / "psxrecomp" / "runtime" / "include" / "build_manifest.h",
            kit / "psxrecomp" / "tools" / "build_provenance.py",
            kit / "tools" / "apply_data_patch.py",
            kit / "psxrecomp" / "third_party" / LIBWEBP_ARCHIVE,
        ):
            if not needed.is_file():
                fail(f"package is missing {needed.relative_to(kit)}")
        main = (kit / "psxrecomp" / "runtime" / "src" / "main.cpp").read_text(encoding="utf-8")
        binds = (kit / "psxrecomp" / "runtime" / "src" / "psx_keybinds.c").read_text(encoding="utf-8")
        if "recomp_launcher_data_dir" not in main or "RECOMPLAUNCHER_DATA" not in binds:
            fail("package sources are missing the RecompLauncher data paths")
        emitter_path = kit / "psxrecomp" / "recompiler" / "build" / "psxrecomp-game"
        kind = subprocess.check_output(["file", "-b", str(emitter_path)], text=True)
        if archive.name.endswith(".AppImage") and "ELF" not in kind:
            fail(f"translator is not a Linux program: {kind.strip()}")
        if archive.suffix in {".zip", ".dmg"} and "Mach-O" not in kind:
            fail(f"translator is not a macOS program: {kind.strip()}")
        env = os.environ.copy()
        env["ISSPRO98_KIT"] = str(kit)
        env["RECOMPLAUNCHER_DATA"] = str(root / "data")
        result = subprocess.run(
            ["python3", str(kit / "packaging" / "player" / "launch.py"), "--prepare"],
            env=env,
            capture_output=True,
            text=True,
        )
        if result.returncode == 0 or "wrong-input" not in (result.stderr + result.stdout):
            fail("prepare without a disc did not ask for the player's cue")
        check_toolchain(kit, root / "toolchain-data")
        print(f"player kit smoke passed: {archive.name}")


def check_toolchain(kit: Path, data: Path) -> None:
    env = os.environ.copy()
    env["ISSPRO98_KIT"] = str(kit)
    env["RECOMPLAUNCHER_DATA"] = str(data)
    result = subprocess.run(
        [
            "python3",
            "-c",
            "import os, sys\n"
            "from pathlib import Path\n"
            "sys.path.insert(0, str(Path(os.environ['ISSPRO98_KIT']) / 'packaging' / 'player'))\n"
            "import launch\n"
            "data = launch.data_dir()\n"
            "data.mkdir(parents=True, exist_ok=True)\n"
            "toolchain = launch.unpack_toolchain(data)\n"
            "cc, cxx = launch.compiler_paths(toolchain)\n"
            "cmake = toolchain / 'bin' / 'cmake'\n"
            "python = launch.pack_python(toolchain)\n"
            "if not os.access(cmake, os.X_OK) or not os.access(python, os.X_OK):\n"
            "    raise SystemExit('compiler pack tools are not executable')\n"
            "if not cc.is_file() or not cxx.is_file():\n"
            "    raise SystemExit('compiler pack has no clang')\n",
        ],
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        fail((result.stderr or result.stdout or "compiler pack check failed").strip())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("package", "smoke"))
    parser.add_argument("archive", nargs="?", type=Path)
    args = parser.parse_args()
    if args.command == "package":
        package()
        return 0
    if args.archive is None:
        fail("smoke needs the package path")
    smoke(args.archive)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
