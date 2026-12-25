#!/usr/bin/env python3
"""Stage the bundled Python and tcc beside the Linux runtime. No disc is read."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build-release"


def main() -> None:
    sys.path.insert(0, str(ROOT / "psxrecomp" / "tools"))
    import release_stage

    emitter_dir = ROOT / "psxrecomp" / "recompiler" / "build"
    if not (emitter_dir / "psxrecomp-game").is_file():
        raise SystemExit(f"missing translator: {emitter_dir / 'psxrecomp-game'}")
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
