#!/usr/bin/env python3
"""Print the release version from VERSION.

  python3 tools/version.py
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def version() -> str:
    return (ROOT / "VERSION").read_text(encoding="utf-8").strip()


if __name__ == "__main__":
    print(version())
