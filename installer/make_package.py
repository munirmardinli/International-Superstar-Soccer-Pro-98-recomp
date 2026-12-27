#!/usr/bin/env python3
"""Build the Linux and Steam Deck AppImage. It contains no disc and no game code.

  python3 installer/make_package.py dist/ISSPro98Recomp-v0.1.1-steamdeck-x86_64.AppImage --executavel linux

The AppImage holds the sources, the prebuilt executable without game code, the
translator, and the bundled Python and tcc. The compiler pack stays out. The
first start copies the files to `~/iss-pro-98` and opens the installer.
"""
from __future__ import annotations

import fnmatch
import os
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = "build-release"
EMITTERS = "psxrecomp/recompiler/build"
NEVER_EXT = (".cue", ".iso", ".img", ".chd", ".ecm", ".pbp")
SKIP_DIRS = {
    ".git",
    ".github",
    ".cache",
    ".ferramentas",
    "build",
    "build-release",
    "dist",
    "disc",
    "saves",
    "recompdata",
    "__pycache__",
    "generated",
}
# Player sources only. Docs and tests are not needed to translate the disc
# or compile the game module, and they add tens of megabytes.
SKIP_PREFIXES = (
    "psxrecomp/docs/",
    "psxrecomp/recompiler/tests/",
    "recomp-ui/docs/",
    "recomp-ui/tests/",
)
MAX_BYTES = 150 * 1024 * 1024
BUILD_FILES = (
    "ISSPro98Recomp",
    "game.toml",
    "game_options.toml",
    "psx_game_version.txt",
)
BUILD_DIRS = ("assets", "bios", "mods", "modulo", "overlay_toolchain")
SKIP_EXTRA = (
    "*/__pycache__/*",
    "*.pyc",
    f"{BUILD}/modulo/obj/*",
    f"{BUILD}/modulo/autoteste*",
    f"{BUILD}/mods/state.toml",
    "*/isspro_jogo.*",
    "*/cache/*",
    "*.mcd",
    "*.log",
)


def die(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def blocked_source(relative: str) -> bool:
    low = relative.lower()
    if low.endswith(NEVER_EXT):
        return True
    name = Path(relative).name
    if name.startswith("SLES_012.18") and (
        name.endswith("_dispatch.c") or name.endswith("_full.c") or ("_full_" in name and name.endswith(".c"))
    ):
        return True
    if name == "SLES_012.18" or name.upper().startswith("SCPH") and name.lower().endswith(".bin"):
        return True
    if low.endswith(".bin") and not relative.startswith("psxrecomp/") and name != "openbios.bin":
        return True
    return False


def source_files() -> list[str]:
    files: list[str] = []
    for directory, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [name for name in dirnames if name not in SKIP_DIRS and not name.startswith("build")]
        for name in filenames:
            path = Path(directory) / name
            relative = path.relative_to(ROOT).as_posix()
            if blocked_source(relative):
                die(f"refusing to package game data or generated C: {relative}")
            if name == ".DS_Store" or relative.startswith(SKIP_PREFIXES):
                continue
            if path.is_file() or path.is_symlink():
                files.append(relative)
    return sorted(files)


def walk(relative: str) -> list[str]:
    base = ROOT / relative
    if base.is_file() or base.is_symlink():
        return [relative]
    found: list[str] = []
    for directory, dirnames, filenames in os.walk(base):
        rel = Path(directory).relative_to(ROOT).as_posix()
        for name in list(dirnames):
            if (Path(directory) / name).is_symlink():
                found.append(f"{rel}/{name}")
                dirnames.remove(name)
        found.extend(f"{rel}/{name}" for name in filenames)
    return found


def extra_files() -> list[str]:
    need = [
        f"{BUILD}/ISSPro98Recomp",
        f"{BUILD}/bios/openbios.bin",
        f"{BUILD}/modulo/abi.txt",
        f"{BUILD}/modulo/defines.txt",
        f"{BUILD}/modulo/construir_modulo.py",
        f"{BUILD}/overlay_toolchain/tcc/tcc",
        f"{BUILD}/overlay_toolchain/python/bin/python3",
        f"{EMITTERS}/psxrecomp-game",
        f"{EMITTERS}/psxrecomp-bios",
    ]
    missing = [item for item in need if not (ROOT / item).exists()]
    if missing:
        die("build the executable before packaging:\n  " + "\n  ".join(missing))
    files: list[str] = []
    build = ROOT / BUILD
    for name in sorted(os.listdir(build)):
        full = build / name
        if full.is_dir():
            if name in BUILD_DIRS:
                files += walk(f"{BUILD}/{name}")
        elif name in BUILD_FILES or fnmatch.fnmatch(name, "psx_mod_catalog_*.txt"):
            files.append(f"{BUILD}/{name}")
    for name in ("psxrecomp-game", "psxrecomp-bios"):
        files.append(f"{EMITTERS}/{name}")
    files = [item for item in files if not any(fnmatch.fnmatch(item, pattern) for pattern in SKIP_EXTRA)]
    bad = [
        item
        for item in files
        if item.lower().endswith(NEVER_EXT)
        or (item.lower().endswith(".bin") and not item.endswith("/bios/openbios.bin") and Path(item).name != "openbios.bin")
        or "/generated/" in item
        or item.endswith("isspro_jogo.so")
    ]
    if bad:
        die("these files cannot go in the package:\n  " + "\n  ".join(bad))
    return sorted(set(files))


def linux_appimage_arch() -> str:
    machine = platform.machine().lower()
    if machine in {"x86_64", "amd64"}:
        return "x86_64"
    if machine in {"aarch64", "arm64"}:
        return "aarch64"
    die(f"unsupported Linux architecture for the AppImage: {machine}")
    return machine


def appimagetool() -> Path:
    found = shutil.which("appimagetool")
    if found:
        return Path(found)
    arch = linux_appimage_arch()
    local = ROOT / "build" / f"appimagetool-{arch}.AppImage"
    if not local.is_file():
        local.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-{arch}.AppImage"
        partial = local.with_suffix(".part")
        subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", str(partial), url], check=True)
        partial.replace(local)
    local.chmod(local.stat().st_mode | 0o111)
    return local


def stage_appdir(files: list[str], appdir: Path) -> None:
    for relative in files:
        src = ROOT / relative
        dst = appdir / relative
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_symlink():
            dst.symlink_to(os.readlink(src))
            continue
        shutil.copy2(src, dst)
        if src.stat().st_mode & stat.S_IXUSR or relative.endswith(".sh"):
            dst.chmod(0o755)
    shutil.copy2(ROOT / "packaging" / "linux" / "AppRun", appdir / "AppRun")
    (appdir / "AppRun").chmod(0o755)
    shutil.copy2(ROOT / "packaging" / "linux" / "ISSPro98Recomp.desktop", appdir / "ISSPro98Recomp.desktop")
    icon = ROOT / "assets" / "ISSPro98Recomp.png"
    shutil.copy2(icon, appdir / "ISSPro98Recomp.png")
    shutil.copy2(icon, appdir / ".DirIcon")


def main() -> None:
    args = sys.argv[1:]
    system = None
    if "--executavel" in args:
        index = args.index("--executavel")
        system = args[index + 1] if index + 1 < len(args) else ""
        del args[index : index + 2]
    if system != "linux":
        die("usage: python3 installer/make_package.py <output.AppImage> --executavel linux")
    if len(args) != 1 or not args[0].endswith(".AppImage"):
        die("the Linux package is an .AppImage")
    subprocess.run(
        [sys.executable, str(ROOT / "tools" / "apply_emitter_reuse.py"), "--engine", str(ROOT / "psxrecomp")],
        check=True,
    )
    out = Path(args[0]).resolve()
    for sub in ("psxrecomp/psxrecomp_cli.py", "recomp-ui/recomp_ui.cmake"):
        if not (ROOT / sub).is_file():
            die(f"missing {sub}. Run: git submodule update --init --recursive")

    files = sorted(set(source_files()) | set(extra_files()))
    packed = [item for item in files if "cmake-clang-" in item or item.endswith(".zip") and "/toolchain/" in item]
    if packed:
        die("the Linux package does not include the compiler pack:\n  " + "\n  ".join(packed))
    arch = linux_appimage_arch()
    program = ROOT / BUILD / "ISSPro98Recomp"
    kind = subprocess.check_output(["file", "-b", str(program)], text=True)
    expected = "x86-64" if arch == "x86_64" else "ARM aarch64"
    if "ELF" not in kind or expected not in kind:
        die(f"{program} is not a Linux {arch} program: {kind.strip()}")
    out.parent.mkdir(parents=True, exist_ok=True)
    tool = appimagetool()
    with tempfile.TemporaryDirectory(prefix="iss98-appdir-") as tmp:
        appdir = Path(tmp) / "ISSPro98Recomp.AppDir"
        appdir.mkdir()
        stage_appdir(files, appdir)
        env = os.environ.copy()
        env["ARCH"] = arch
        env["APPIMAGE_EXTRACT_AND_RUN"] = "1"
        subprocess.run([str(tool), str(appdir), str(out)], check=True, env=env)
    out.chmod(out.stat().st_mode | 0o755)
    size = out.stat().st_size
    if size > MAX_BYTES:
        out.unlink()
        die(f"Linux package is {size / 1e6:.0f} MB. The compiler pack must stay out of the download.")
    print(f"package ready: {out}")
    print(f" {len(files)} files, {size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
