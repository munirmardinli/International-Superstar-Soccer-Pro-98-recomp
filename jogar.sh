#!/usr/bin/env bash
# Start the installed game. Extra arguments are passed through.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
EXE="$ROOT/build-release/ISSPro98Recomp"
# A start from the AppImage must still read BIOS and game.toml beside the executable.
unset APPIMAGE APPDIR APPIMAGE_EXTRACT_AND_RUN
if [ ! -x "$EXE" ]; then
  echo "The game is not installed yet. Run: bash \"$ROOT/install.sh\"" >&2
  exit 1
fi
cd "$ROOT/build-release"
exec "$EXE" "$@"
