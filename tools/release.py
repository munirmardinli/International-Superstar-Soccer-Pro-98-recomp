#!/usr/bin/env python3
"""Build, package, and optionally publish a release for this machine.

No disc is read. Linux packs the AppImage: executable without game code,
translator, Python, and tcc. macOS packs the disk image.
The player's own cue stays on their computer.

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
sys.path.insert(0, str(ROOT / "tools"))
from version import version


def run(argv: list[str]) -> None:
    print("+ " + " ".join(argv), flush=True)
    subprocess.run(argv, cwd=ROOT, check=True)


def host_package_names() -> list[str]:
    ver = version()
    if platform.system() == "Darwin":
        machine = platform.machine().lower()
        arch = "arm64" if machine in {"arm64", "aarch64"} else "x86_64"
        return [
            f"ISSPro98Recomp-v{ver}-macos-{arch}.dmg",
        ]
    machine = platform.machine().lower()
    if machine in {"aarch64", "arm64"}:
        return [
            f"ISSPro98Recomp-v{ver}-linux-arm64.AppImage",
        ]
    return [
        f"ISSPro98Recomp-v{ver}-steamdeck-x86_64.AppImage",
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
    assets = [str(archive) for archive in release_packages()]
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


def linux_arm64() -> bool:
    return platform.machine().lower() in {"aarch64", "arm64"}


def package_linux() -> None:
    """Build the Linux AppImage the same way the Steam Deck workflow does."""
    import hashlib
    import shutil
    import urllib.request
    import zipfile

    import player_kit

    env = os.environ.copy()
    if linux_arm64():
        # RetroPorting publishes no Linux aarch64 compiler pack. The ARM64
        # build uses the native compiler already on this machine.
        for tool in ("cmake", "ninja", "clang", "clang++", "python3"):
            if shutil.which(tool) is None:
                raise SystemExit(f"Linux ARM64 build needs {tool} on PATH")
        env["CC"] = shutil.which("clang") or "clang"
        env["CXX"] = shutil.which("clang++") or "clang++"
    else:
        archive = player_kit.download_toolchain(ROOT / "build" / "player-kit")
        dest = ROOT / "build" / "steamdeck-toolchain"
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        with zipfile.ZipFile(archive) as zipped:
            zipped.extractall(dest)
        toolchain = dest if (dest / "bin" / "cmake").is_file() else None
        if toolchain is None:
            nested = [path for path in dest.iterdir() if path.is_dir() and (path / "bin" / "cmake").is_file()]
            if len(nested) != 1:
                raise SystemExit("compiler pack has no cmake")
            toolchain = nested[0]
        for binary in list((toolchain / "bin").iterdir()) + list((toolchain / "python" / "bin").iterdir()):
            binary.chmod(binary.stat().st_mode | 0o111)
        env["PATH"] = f"{toolchain / 'bin'}:{toolchain / 'python' / 'bin'}:{env.get('PATH', '')}"
        env["RETCOMM_TOOLCHAIN_DIR"] = str(toolchain)
        env["PSXRECOMP_TOOLCHAIN_DIR"] = str(toolchain)
        env["CC"] = str(toolchain / "bin" / "clang")
        env["CXX"] = str(toolchain / "bin" / "clang++")

    cache = ROOT / "psxrecomp" / ".cache" / "overlay-toolchain"
    local = ROOT / ".cache" / "overlay-toolchain"
    cache.mkdir(parents=True, exist_ok=True)
    local.mkdir(parents=True, exist_ok=True)
    musl = local / "musl-1.2.5.tar.gz"
    expected = "a9a118bbe84d8764da0ea0d28b3ab3fae8477fc7e4085d90102b8596fc7c75e4"
    if not musl.is_file() or hashlib.sha256(musl.read_bytes()).hexdigest() != expected:
        downloaded = False
        for url in (
            "https://musl.libc.org/releases/musl-1.2.5.tar.gz",
            "https://sources.buildroot.net/musl/musl-1.2.5.tar.gz",
        ):
            try:
                urllib.request.urlretrieve(url, musl)
            except OSError:
                musl.unlink(missing_ok=True)
                continue
            if hashlib.sha256(musl.read_bytes()).hexdigest() == expected:
                downloaded = True
                break
            musl.unlink(missing_ok=True)
        if not downloaded:
            raise SystemExit("could not download the musl headers for the bundled tcc")
    shutil.copy2(musl, cache / "musl-1.2.5.tar.gz")

    subprocess.run(["bash", "setup.sh", "--montar-pacote", "--sim"], cwd=ROOT, env=env, check=True)
    name = host_package_names()[0]
    out = ROOT / "dist" / name
    run([sys.executable, "installer/make_package.py", str(out), "--executavel", "linux"])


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
            run([sys.executable, "tools/player_kit.py", "package"])
        else:
            package_linux()
    built = release_packages()
    smoke_targets = [
        path for path in built
        if path.name.endswith((".AppImage", ".dmg"))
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
