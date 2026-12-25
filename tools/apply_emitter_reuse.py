#!/usr/bin/env python3
"""Use the translators already built into the Linux package.

The framework rebuilds psxrecomp-game whenever the recompiler sources are
present. The player package ships those sources and the built translators,
and it leaves out the recompiler tests. A rebuild on the player computer
therefore stops in CMake, even when cmake is installed. The install must
run the translators that are already in the package.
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

PREVIOUS = """        if not have_sources:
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

REUSE = """        if not have_sources:
            try:
                game, bios = find_emitters(project_root)
                progress.log(f"Emitters ready: {game}, {bios}")
                return game, bios
            except FileNotFoundError:
                pass
        elif have_sources:
            # ISS player package: the translators are already built.
            try:
                game, bios = find_emitters(project_root)
            except FileNotFoundError:
                game = None
                bios = None
            if game is not None:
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
    if PREVIOUS in text:
        path.write_text(text.replace(PREVIOUS, REUSE, 1), encoding="utf-8")
        return
    if ORIGINAL not in text:
        raise SystemExit(f"{path} no longer has the emitter check")
    path.write_text(text.replace(ORIGINAL, REUSE, 1), encoding="utf-8")


if __name__ == "__main__":
    main()
