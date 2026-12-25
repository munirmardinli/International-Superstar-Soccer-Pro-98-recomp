#!/usr/bin/env python3
"""Point the title build at the game-module sources, or restore the game C paths.

psxrecomp_add_title always takes the generated dispatch from title.toml. The
Linux package builds the executable without that C, so this rewrite is applied
only while ISS_GAME_MODULE is on.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ORIGINAL = """        GEN_MARKER "${PSXT_DISPATCH}"
        GEN_FULL_FALLBACK "${PSXT_FULL_FALLBACK}"
        GEN_FULL_GLOB "${PSXT_FULL_GLOB}"
"""
MODULE = """        GEN_MARKER "${CMAKE_CURRENT_SOURCE_DIR}/modulo/iss_modulo_dispatch.c"
        GEN_FULL_FALLBACK "${CMAKE_CURRENT_SOURCE_DIR}/modulo/iss_modulo_carregador_0.c"
        GEN_FULL_GLOB "${CMAKE_CURRENT_SOURCE_DIR}/modulo/iss_modulo_carregador_*.c"
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--enable", action="store_true")
    args = parser.parse_args()
    path = args.engine / "cmake" / "PsxTitle.cmake"
    text = path.read_text(encoding="utf-8")
    if args.enable:
        if MODULE in text:
            return
        if ORIGINAL not in text:
            raise SystemExit(f"{path} no longer has the generated-C marker lines")
        path.write_text(text.replace(ORIGINAL, MODULE, 1), encoding="utf-8")
        return
    if ORIGINAL in text:
        return
    if MODULE not in text:
        raise SystemExit(f"{path} has neither the original nor the module marker lines")
    path.write_text(text.replace(MODULE, ORIGINAL, 1), encoding="utf-8")


if __name__ == "__main__":
    main()
