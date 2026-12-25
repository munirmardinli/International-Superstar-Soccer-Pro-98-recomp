#!/usr/bin/env python3
"""Start or prepare ISS Pro '98 from the Steam Deck or macOS player kit.

The kit has no disc and no compiled game. Prepare reads the player's own
cue, generates the game on this computer, and writes the program under the
data folder. Play then starts that program.
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

KIT = Path(os.environ["ISSPRO98_KIT"]).resolve()
EXE = "ISSPro98Recomp"


def fail(message: str, code: int = 1) -> None:
    print(message, file=sys.stderr, flush=True)
    if launched_from_app() and "--prepare" not in sys.argv[1:]:
        show_mac_message(message.replace("wrong-input\n", ""))
    raise SystemExit(code)


def progress(value: float) -> None:
    print(f"{value:.2f}", flush=True)


def version() -> str:
    return (KIT / "VERSION").read_text(encoding="utf-8").strip()


def data_dir() -> Path:
    env = os.environ.get("RECOMPLAUNCHER_DATA", "").strip()
    if env:
        return Path(env).expanduser().resolve()
    appimage = os.environ.get("APPIMAGE", "").strip()
    if appimage:
        return Path(appimage).resolve().parent / "recompdata"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "iss-pro-98-recomp"
    return Path.home() / ".local" / "share" / "iss-pro-98-recomp"


def launched_from_app() -> bool:
    return sys.platform == "darwin" and os.environ.get("ISSPRO98_GUI") == "1"


def show_mac_message(message: str) -> None:
    if sys.platform != "darwin":
        return
    subprocess.run(
        [
            "osascript",
            "-e",
            'display dialog ' + json_string(message) + ' buttons {"OK"} default button 1 with title "ISS Pro \'98"',
        ],
        check=False,
    )


def json_string(message: str) -> str:
    return '"' + message.replace("\\", "\\\\").replace('"', '\\"') + '"'


def choose_disc() -> str:
    if sys.platform != "darwin":
        return ""
    result = subprocess.run(
        [
            "osascript",
            "-e",
            'POSIX path of (choose file with prompt "Choose your International Superstar Soccer Pro \'98 cue, CHD, or ISO")',
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def disc_from_args(args: list[str]) -> str:
    disc = ""
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--disc" and index + 1 < len(args):
            disc = args[index + 1]
            index += 2
            continue
        if arg.startswith("--game="):
            disc = arg.split("=", 1)[1]
        elif arg.startswith("--disc="):
            disc = arg.split("=", 1)[1]
        index += 1
    return disc


def prepared_binary(data: Path) -> Path:
    return data / "kit" / "build" / "release" / EXE


def is_prepared(data: Path) -> bool:
    marker = data / "prepared.txt"
    binary = prepared_binary(data)
    if not marker.is_file() or not binary.is_file():
        return False
    return marker.read_text(encoding="utf-8").strip() == version()


def ignore_kit_copy(directory: str, names: list[str]) -> set[str]:
    skipped = {
        name
        for name in names
        if name in {".git", "__pycache__"} or name.endswith(".pyc")
    }
    if Path(directory).resolve() == KIT:
        skipped.update(name for name in names if name in {"build", "dist", "disc"})
    return skipped


def copy_kit(destination: Path) -> None:
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(
        KIT,
        destination,
        ignore=ignore_kit_copy,
        symlinks=True,
    )
    emitters = destination / "psxrecomp" / "recompiler" / "build"
    for name in ("psxrecomp-game", "psxrecomp-bios"):
        binary = emitters / name
        if binary.is_file():
            binary.chmod(binary.stat().st_mode | 0o755)


def toolchain_archive() -> Path:
    packs = sorted((KIT / "toolchain").glob("cmake-clang-v1-*.zip"))
    if not packs:
        fail(f"missing compiler pack under {KIT / 'toolchain'}")
    return packs[0]


def cmake_root(root: Path) -> Path | None:
    if (root / "bin" / "cmake").is_file():
        return root
    nested = [
        path
        for path in root.iterdir()
        if path.is_dir() and (path / "bin" / "cmake").is_file()
    ]
    if len(nested) == 1:
        return nested[0]
    return None


def restore_zip_modes(archive: Path, root: Path) -> None:
    with zipfile.ZipFile(archive) as zipped:
        for info in zipped.infolist():
            if info.is_dir():
                continue
            mode = (info.external_attr >> 16) & 0o777
            if not mode & 0o111:
                continue
            path = root / info.filename
            if path.is_file():
                path.chmod(path.stat().st_mode | 0o755)


def compiler_paths(toolchain: Path) -> tuple[Path, Path]:
    packed = toolchain / "bin" / "clang"
    packed_xx = toolchain / "bin" / "clang++"
    if packed.is_file():
        return packed, packed_xx if packed_xx.is_file() else packed
    if sys.platform == "darwin":
        apple = Path("/usr/bin/clang")
        apple_xx = Path("/usr/bin/clang++")
        if apple.is_file() and os.access(apple, os.X_OK):
            return apple, apple_xx if apple_xx.is_file() else apple
        fail(
            "This Mac needs Xcode Command Line Tools.\n"
            "Run xcode-select --install, then open the app again."
        )
    fail("compiler pack has no clang")
    return packed, packed_xx


def unpack_toolchain(data: Path) -> Path:
    root = data / "toolchain"
    archive = toolchain_archive()
    found = cmake_root(root) if root.is_dir() else None
    if found is not None and os.access(found / "bin" / "cmake", os.X_OK):
        compiler_paths(found)
        return found
    if not archive.is_file():
        fail(f"missing compiler pack: {archive}")
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    with zipfile.ZipFile(archive) as zipped:
        zipped.extractall(root)
    restore_zip_modes(archive, root)
    found = cmake_root(root)
    if found is None:
        fail("compiler pack has no cmake")
    found.joinpath("bin", "cmake").chmod(
        found.joinpath("bin", "cmake").stat().st_mode | 0o755
    )
    compiler_paths(found)
    return found


def pack_python(toolchain: Path) -> Path:
    candidates = [
        toolchain / "python" / "bin" / "python3",
        toolchain / "python" / "bin" / "python",
    ]
    if sys.platform == "darwin":
        machine = platform.machine().lower()
        arch = "aarch64-apple-darwin" if machine in {"arm64", "aarch64"} else "x86_64-apple-darwin"
        candidates.extend(
            [
                toolchain / "python" / arch / "bin" / "python3",
                toolchain / "python" / arch / "bin" / "python",
            ]
        )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    fail("compiler pack has no Python")
    return toolchain


def prepare(disc: str) -> Path:
    if not disc:
        fail("wrong-input\nChoose your own .cue, with every track beside it.")
    disc_path = Path(disc).expanduser()
    if not disc_path.is_file():
        fail(f"wrong-input\nDisc not found: {disc}")
    data = data_dir()
    data.mkdir(parents=True, exist_ok=True)
    progress(0.05)
    kit = data / "kit"
    copy_kit(kit)
    progress(0.15)
    toolchain = unpack_toolchain(data)
    progress(0.25)
    python = pack_python(toolchain)
    cc, cxx = compiler_paths(toolchain)
    env = os.environ.copy()
    bindir = str(toolchain / "bin")
    env["PATH"] = bindir + os.pathsep + str(python.parent) + os.pathsep + env.get("PATH", "")
    env["CC"] = str(cc)
    env["CXX"] = str(cxx)
    env["RETCOMM_TOOLCHAIN_DIR"] = str(toolchain)
    env["PSXRECOMP_TOOLCHAIN_DIR"] = str(toolchain)
    # Steam Deck cannot install packages. The kit already carries the compiler,
    # CMake, Ninja, Python, SDL3, and the libwebp archive.
    env["PSX_DEPS_OFFLINE"] = "1"
    env["CMAKE_GENERATOR"] = "Ninja"
    print("Building the game from your disc. This runs once.", flush=True)
    command = [
        str(python),
        str(kit / "psxrecomp" / "tools" / "title.py"),
        "build",
        "--project-root",
        str(kit),
        "--mode",
        "release",
        "--disc",
        str(disc_path.resolve()),
        "--cmake-arg=-DCMAKE_C_COMPILER=" + str(cc),
        "--cmake-arg=-DCMAKE_CXX_COMPILER=" + str(cxx),
        "--cmake-arg=-DCMAKE_MAKE_PROGRAM=" + str(toolchain / "bin" / "ninja"),
    ]
    result = subprocess.run(command, cwd=kit, env=env)
    if result.returncode != 0:
        fail("The game could not be built from that disc.")
    binary = prepared_binary(data)
    if not binary.is_file():
        fail(f"missing built program: {binary}")
    binary.chmod(0o755)
    (data / "prepared.txt").write_text(version() + "\n", encoding="utf-8")
    progress(1.0)
    return binary


def play_args(args: list[str]) -> list[str]:
    kept: list[str] = []
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--prepare":
            index += 1
            continue
        if arg.startswith("--game="):
            kept.extend(["--disc", arg.split("=", 1)[1]])
            index += 1
            continue
        kept.append(arg)
        index += 1
    return kept


def main() -> int:
    args = sys.argv[1:]
    prepare_only = "--prepare" in args
    disc = disc_from_args(args)
    data = data_dir()
    if not disc and not prepare_only and not is_prepared(data) and launched_from_app():
        disc = choose_disc()
        if not disc:
            fail("No disc chosen.")
    if prepare_only or not is_prepared(data):
        prepare(disc)
    if prepare_only:
        return 0
    binary = prepared_binary(data)
    if not binary.is_file():
        fail("The game is not built yet. Choose your disc and set the game up first.")
    os.execv(str(binary), [str(binary), *play_args(args)])
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
