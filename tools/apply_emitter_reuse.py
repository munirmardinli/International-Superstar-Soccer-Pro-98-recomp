#!/usr/bin/env python3
"""Use the translators already in the package when cmake or ninja is absent.

The framework rebuilds psxrecomp-game whenever the recompiler sources are
present. The Linux package includes those sources and the built translators,
and it includes no cmake. A player install must run the bundled translators.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ORIGINAL = """        if not have_sources:
            try:
                game, bios = find_emitters(project_root)
                progress.log(f"Emitters ready: {game}, {bios}")
                return game, bios
            except FileNotFoundError:
                pass
"""

REUSE = """        if not have_sources:
            try:
                game, bios = find_emitters(project_root)
                progress.log(f"Emitters ready: {game}, {bios}")
                return game, bios
            except FileNotFoundError:
                pass
        elif have_sources:
            # ISS player package: translators are already built, cmake is not.
            try:
                game, bios = find_emitters(project_root)
            except FileNotFoundError:
                game = None
                bios = None
            if game is not None and (
                _which_tool("cmake") is None or _which_tool("ninja") is None
            ):
                progress.log(f"Emitters ready: {game}, {bios}")
                return game, bios
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", type=Path, required=True)
    args = parser.parse_args()
    path = args.engine / "psxrecomp_cli.py"
    text = path.read_text(encoding="utf-8")
    if REUSE in text:
        return
    if ORIGINAL not in text:
        raise SystemExit(f"{path} no longer has the emitter check")
    path.write_text(text.replace(ORIGINAL, REUSE, 1), encoding="utf-8")


if __name__ == "__main__":
    main()
