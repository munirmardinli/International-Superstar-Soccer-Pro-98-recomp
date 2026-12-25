#!/usr/bin/env python3
"""Apply the RecompLauncher data-path patch without git.

Player machines, including a Steam Deck, often have no git. Newer git also
rejects `git apply --directory` when the engine path is absolute. Packaging
and CMake both use this script.

  python3 tools/apply_data_patch.py --engine psxrecomp
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "patches" / "recomplauncher-data-paths.patch"
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def already_applied(engine: Path) -> bool:
    main = (engine / "runtime" / "src" / "main.cpp").read_text(encoding="utf-8")
    binds = (engine / "runtime" / "src" / "psx_keybinds.c").read_text(encoding="utf-8")
    return "recomp_launcher_data_dir" in main and "RECOMPLAUNCHER_DATA" in binds


def parse_patch(text: str) -> list[tuple[str, list[tuple[int, list[str]]]]]:
    files: list[tuple[str, list[tuple[int, list[str]]]]] = []
    current: str | None = None
    hunks: list[tuple[int, list[str]]] = []
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.startswith("+++ "):
            if current is not None:
                files.append((current, hunks))
            target = line[4:]
            if target.startswith("b/"):
                target = target[2:]
            current = target
            hunks = []
            index += 1
            continue
        match = HUNK.match(line)
        if match and current is not None:
            old_start = int(match.group(1))
            body: list[str] = []
            index += 1
            while index < len(lines):
                item = lines[index]
                if item.startswith("@@ ") or item.startswith("diff --git ") or item.startswith("--- "):
                    break
                if item.startswith("\\"):
                    index += 1
                    continue
                body.append(item)
                index += 1
            hunks.append((old_start, body))
            continue
        index += 1
    if current is not None:
        files.append((current, hunks))
    if not files:
        raise SystemExit(f"no files in {PATCH}")
    return files


def apply_hunks(original: list[str], hunks: list[tuple[int, list[str]]], name: str) -> list[str]:
    result = list(original)
    offset = 0
    for old_start, body in hunks:
        old_lines: list[str] = []
        new_lines: list[str] = []
        for item in body:
            if not item:
                raise SystemExit(f"{name}: empty patch line")
            tag, text = item[0], item[1:]
            if tag == " ":
                old_lines.append(text)
                new_lines.append(text)
            elif tag == "-":
                old_lines.append(text)
            elif tag == "+":
                new_lines.append(text)
            else:
                raise SystemExit(f"{name}: bad patch line: {item}")
        start = old_start - 1 + offset
        if start < 0 or result[start:start + len(old_lines)] != old_lines:
            raise SystemExit(f"{name}: patch does not match at line {old_start}")
        result[start:start + len(old_lines)] = new_lines
        offset += len(new_lines) - len(old_lines)
    return result


def apply(engine: Path) -> None:
    if already_applied(engine):
        return
    parsed = parse_patch(PATCH.read_text(encoding="utf-8"))
    pending: list[tuple[Path, str]] = []
    for relative, hunks in parsed:
        path = engine / relative
        if not path.is_file():
            raise SystemExit(f"missing {path}")
        original = path.read_text(encoding="utf-8").splitlines()
        updated = apply_hunks(original, hunks, relative)
        text = "\n".join(updated)
        if path.read_text(encoding="utf-8").endswith("\n"):
            text += "\n"
        pending.append((path, text))
    for path, text in pending:
        path.write_text(text, encoding="utf-8")
    if not already_applied(engine):
        raise SystemExit("data-path patch did not land")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", type=Path, default=ROOT / "psxrecomp")
    args = parser.parse_args()
    apply(args.engine.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
