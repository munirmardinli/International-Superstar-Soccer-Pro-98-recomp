#!/usr/bin/env python3
"""Stage the bundled Python and tcc beside the Linux runtime. No disc is read.

The pinned framework stages an x86_64 Linux Python and x86_64 musl headers.
On aarch64 this script keeps the same layout and substitutes the matching
Python build and musl architecture. The framework pin itself stays unchanged.
"""
from __future__ import annotations

import os
import platform
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build-release"

# Same python-build-standalone release and version as the framework's Linux pin.
# SHA-256 matches the publisher sidecar for the 20250115 aarch64 asset.
AARCH64_PYTHON_URL = (
    "https://github.com/astral-sh/python-build-standalone/releases/"
    "download/20250115/cpython-3.13.1%2B20250115-aarch64-unknown-"
    "linux-gnu-install_only_stripped.tar.gz"
)
AARCH64_PYTHON_SHA256 = "852b909cf77f84814d66fe9a373447c57371edbe88a531781e02a2163247572a"


def linux_musl_arch() -> str:
    machine = platform.machine().lower()
    if machine in {"x86_64", "amd64"}:
        return "x86_64"
    if machine in {"aarch64", "arm64"}:
        return "aarch64"
    raise SystemExit(f"unsupported Linux architecture for the bundled tcc: {machine}")


def stage_linux_tcc(release_stage, toolchain, dl_cache, pins, log=print) -> None:
    """Build pinned TinyCC and stage musl headers for this machine."""
    musl_arch = linux_musl_arch()
    work = os.path.join(dl_cache, "tcc_linux_build")
    if os.path.isdir(work):
        shutil.rmtree(work)
    release_stage._mkdirs(work)
    src = release_stage.get_pinned_archive(
        pins["tcc_source_url"],
        pins["tcc_sha256"],
        os.path.join(dl_cache, release_stage._url_basename(pins["tcc_source_url"])),
        log=log,
    )
    top = "tcc-" + pins["tcc_version"]
    release_stage._extract_tar_top_level(src, work, top)
    tcc_src = os.path.join(work, top)
    inst = os.path.join(work, "inst")
    cc = os.environ.get("CC", "cc")
    release_stage._run_build(
        ["./configure", "--prefix=" + inst, "--cc=" + cc, "--extra-cflags=-O2"],
        tcc_src,
        "tcc configure",
    )
    jobs = os.cpu_count() or 2
    release_stage._run_build(["make", f"-j{jobs}", "BCHECK_O="], tcc_src, "tcc build")
    release_stage._run_build(["make", "install", "BCHECK_O="], tcc_src, "tcc install")

    musl = release_stage.get_pinned_archive(
        pins["musl_url"],
        pins["musl_sha256"],
        os.path.join(dl_cache, release_stage._url_basename(pins["musl_url"])),
        log=log,
    )
    mtop = "musl-" + pins["musl_version"]
    release_stage._extract_tar_top_level(musl, work, mtop)
    minst = os.path.join(work, "musl-inst")
    release_stage._run_build(
        ["make", "install-headers", f"ARCH={musl_arch}", "prefix=" + minst],
        os.path.join(work, mtop),
        "musl install-headers",
    )

    dest = os.path.join(toolchain, "tcc")
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    release_stage._mkdirs(dest)
    shutil.copy2(os.path.join(inst, "bin", "tcc"), os.path.join(dest, "tcc"))
    os.chmod(os.path.join(dest, "tcc"), 0o755)
    libdir = os.path.join(inst, "lib", "tcc")
    shutil.copy2(os.path.join(libdir, "libtcc1.a"), dest)
    shutil.copytree(os.path.join(libdir, "include"), os.path.join(dest, "include"))
    shutil.copytree(os.path.join(minst, "include"), os.path.join(dest, "libc-include"))
    release_stage.adapt_musl_headers_for_tcc(os.path.join(dest, "libc-include"))
    shutil.copy2(
        os.path.join(work, mtop, "COPYRIGHT"),
        os.path.join(dest, "libc-include", "COPYRIGHT"),
    )
    release_stage.stage_tcc_notice(dest, pins)
    shutil.rmtree(work)
    log(
        "TinyCC %s built from source with musl %s %s headers -> %s"
        % (pins["tcc_version"], pins["musl_version"], musl_arch, dest)
    )


def main() -> None:
    sys.path.insert(0, str(ROOT / "psxrecomp" / "tools"))
    import release_stage

    emitter_dir = ROOT / "psxrecomp" / "recompiler" / "build"
    if not (emitter_dir / "psxrecomp-game").is_file():
        raise SystemExit(f"missing translator: {emitter_dir / 'psxrecomp-game'}")

    if linux_musl_arch() == "aarch64":
        pins = dict(release_stage.TOOLCHAIN_PINS["linux"])
        pins["python_url"] = AARCH64_PYTHON_URL
        pins["python_sha256"] = AARCH64_PYTHON_SHA256
        release_stage.TOOLCHAIN_PINS["linux"] = pins
        release_stage.stage_linux_tcc = (
            lambda toolchain, dl_cache, pins, log=print: stage_linux_tcc(
                release_stage, toolchain, dl_cache, pins, log=log
            )
        )

    release_stage.stage_toolchain(
        str(BUILD),
        str(emitter_dir),
        str(ROOT / "psxrecomp" / "tools"),
        str(ROOT / "psxrecomp" / "runtime" / "include"),
        str(ROOT / ".cache" / "overlay-toolchain"),
        platform_tag="linux",
    )
    python = BUILD / "overlay_toolchain" / "python" / "bin" / "python3"
    tcc = BUILD / "overlay_toolchain" / "tcc" / "tcc"
    if not python.is_file() or not tcc.is_file():
        raise SystemExit("overlay toolchain is missing python or tcc")
    print(BUILD / "overlay_toolchain")


if __name__ == "__main__":
    main()
