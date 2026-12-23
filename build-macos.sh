#!/bin/sh
# Build the macOS player kit on this Mac.
# No disc is used. The kit contains the translator, the compiler pack, and
# the sources. The first start builds the game from the player's own cue.
#
#   ./build-macos.sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

if [ "$(uname -s)" != "Darwin" ]; then
    echo "build-macos.sh runs on macOS" >&2
    exit 1
fi

cd "$ROOT"
python3 tools/release.py
