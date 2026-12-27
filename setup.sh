#!/usr/bin/env bash
# Install International Superstar Soccer Pro '98 Recompiled from your own disc.
# Linux and Steam Deck. The published package already contains the executable,
# Python, and tcc. This script translates your disc and compiles only the game
# module. It installs no system packages and asks for no password.
#
#   bash setup.sh
#   bash setup.sh ~/Downloads/game.cue
#   bash setup.sh --sim --sem-atalho --disc /path/to/game.cue
#
# --montar-pacote  CI: build the executable without game code and run the module self-test
# --otimizado      compile the whole game with clang instead of the tcc module
# --sem-atalho     do not create the applications-menu shortcut
# --sim            non-interactive
set -eEuo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
# The AppImage runtime sets APPIMAGE. The executable then looks for OpenBIOS
# beside the .AppImage instead of beside itself.
unset APPIMAGE APPDIR APPIMAGE_EXTRACT_AND_RUN
DISC_DIR="$ROOT/disc"
BUILD="$ROOT/build-release"
EXE="$BUILD/ISSPro98Recomp"
LOG="$ROOT/setup.log"
CLI="$ROOT/psxrecomp/psxrecomp_cli.py"
MOD_INFO="$BUILD/modulo"
MOD_ARQ="$BUILD/isspro_jogo.so"
MOD_PY="$BUILD/overlay_toolchain/python/bin/python3"
MOD_TCC="$BUILD/overlay_toolchain/tcc/tcc"
GERADO="$ROOT/build/generated/game"

DISC=""; BUILD_GAME=1; SHORTCUT=1; SIM=0; OTIMIZADO=0; MONTAR=0; PREPARE=0
ARGS=("$@")
while [ $# -gt 0 ]; do
  case "$1" in
    --otimizado) OTIMIZADO=1 ;;
    --montar-pacote) MONTAR=1 ;;
    --sem-compilar) BUILD_GAME=0 ;;
    --sem-atalho) SHORTCUT=0 ;;
    --sim) SIM=1 ;;
    --prepare) PREPARE=1; SHORTCUT=0; SIM=1 ;;
    --disc) DISC="${2:-}"; shift ;;
    --disc=*) DISC="${1#--disc=}" ;;
    --no-launcher|--memcard-dir) shift ;;
    --memcard-dir=*) ;;
    -h|--help) sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) echo "Unknown option: $1 (use --help)" >&2; exit 1 ;;
    *) DISC="$1" ;;
  esac
  shift
done

if [ -t 1 ]; then B=$'\e[1m'; R=$'\e[31m'; G=$'\e[32m'; Y=$'\e[33m'; C=$'\e[36m'; N=$'\e[0m'
else B=""; R=""; G=""; Y=""; C=""; N=""; fi
exec > >(tee "$LOG") 2>&1
export PYTHONUNBUFFERED=1
# The package ships the translators. The framework would otherwise rebuild
# them, and the package leaves out the recompiler tests that rebuild needs.
if [ -f "$ROOT/tools/apply_emitter_reuse.py" ] && [ -f "$ROOT/psxrecomp/psxrecomp_cli.py" ]; then
  PY_PATCH="$(command -v python3 || true)"
  if [ -z "$PY_PATCH" ] && [ -x "$ROOT/build-release/overlay_toolchain/python/bin/python3" ]; then
    PY_PATCH="$ROOT/build-release/overlay_toolchain/python/bin/python3"
  fi
  if [ -n "$PY_PATCH" ]; then
    "$PY_PATCH" "$ROOT/tools/apply_emitter_reuse.py" --engine "$ROOT/psxrecomp"
  fi
fi

ETAPA="start"
step() { ETAPA="$1"; printf '\n%s==> %s%s\n' "$C$B" "$1" "$N"; }
ok() { printf ' %s✔%s %s\n' "$G" "$N" "$1"; }
warn() { printf ' %s!%s %s\n' "$Y" "$N" "$1"; }
die() {
  trap - ERR
  printf '\n%s✘ %s%s\n' "$R$B" "$1" "$N"
  shift; for line in "$@"; do printf ' %s\n' "$line"; done
  printf '\nThe full log is in: %s\n' "$LOG"
  exit 1
}
on_error() {
  trap - ERR
  printf '\n%s✘ Setup stopped during "%s".%s\n' "$R$B" "$ETAPA" "$N"
  printf ' See the log: %s\n' "$LOG"
}
trap on_error ERR

case "$ROOT" in
  *'['*|*']'*)
    die "This folder path contains [ ], and the build cannot use that:" \
      " $ROOT" \
      "Move the folder to a path without [ ] and run the installer again." ;;
esac

OS="$(uname -s)"
ARCH="$(uname -m)"

JOGO=clang
if [ "$OTIMIZADO" = 0 ] && [ "$MONTAR" = 0 ] && [ "$OS" = Linux ] && [ -x "$EXE" ] \
  && [ -f "$MOD_INFO/abi.txt" ] && [ -x "$MOD_PY" ] && [ -x "$MOD_TCC" ] \
  && "$MOD_PY" -c 'import sys' >/dev/null 2>&1; then
  JOGO=modulo
fi

preparar_ferramentas_clang() {
  step "[1/7] Checking the computer and the build tools"
  TC_DIR="$ROOT/.ferramentas"
  TC_PACK="$TC_DIR/pack"
  TC_ASSET="cmake-clang-v1-linux-x64.zip"
  TC_URL="https://github.com/RetroPortingToolKit/RetroPorting-Toolchains/releases/download/v1.0.14/$TC_ASSET"
  if [ "$OS" != Linux ] || [ "$ARCH" != x86_64 ]; then
    die "The clang fallback of this package is for 64-bit x86 Linux." \
      "On Linux ARM64, use the linux-arm64 AppImage and the bundled tcc." \
      "On a Mac, use the macOS disk image."
  fi
  if [ ! -x "$TC_PACK/bin/cmake" ]; then
    mkdir -p "$TC_DIR"
    zip="$TC_DIR/$TC_ASSET"
    if [ ! -f "$zip" ]; then
      echo " downloading the build tools (about 830 MB, only if the fast install cannot finish)..."
      curl -fL --retry 5 --retry-delay 3 -o "$zip.part" "$TC_URL" \
        || die "Could not download the build tools." "Check the internet connection and run the installer again."
      mv -f "$zip.part" "$zip"
    fi
    rm -rf "$TC_PACK"
    mkdir -p "$TC_PACK"
    python3 - "$zip" "$TC_PACK" <<'PY'
import sys, zipfile
from pathlib import Path
archive, dest = Path(sys.argv[1]), Path(sys.argv[2])
with zipfile.ZipFile(archive) as zipped:
    zipped.extractall(dest)
if not (dest / "bin" / "cmake").is_file():
    nested = [p for p in dest.iterdir() if p.is_dir() and (p / "bin" / "cmake").is_file()]
    if len(nested) != 1:
        raise SystemExit("compiler pack has no cmake")
    for item in nested[0].iterdir():
        item.rename(dest / item.name)
PY
  fi
  chmod +x "$TC_PACK"/bin/* "$TC_PACK"/python/bin/* 2>/dev/null || true
  export PATH="$TC_PACK/bin:$TC_PACK/python/bin:$PATH"
  export RETCOMM_TOOLCHAIN_DIR="$TC_PACK"
  export PSXRECOMP_TOOLCHAIN_DIR="$TC_PACK"
  export CC="$TC_PACK/bin/clang"
  export CXX="$TC_PACK/bin/clang++"
  # The main configure finds zlib through the pack sysroot. The OpenBIOS
  # emitter is a second CMake run and searches the host, which on a Steam Deck
  # has the zlib library and no zlib.h. Point both runs at the pack copy.
  if [ -f "$TC_PACK/deps/include/zlib.h" ]; then
    export ZLIB_ROOT="$TC_PACK/deps"
  elif [ -f "$TC_PACK/include/zlib.h" ]; then
    export ZLIB_ROOT="$TC_PACK"
  else
    die "The compiler pack has no zlib headers." \
      "Delete $TC_DIR and run the installer again."
  fi
  PY="$TC_PACK/python/bin/python3"
  ok "portable build tools"
}

if [ "$MONTAR" = 1 ]; then
  step "[montar-pacote] Building the executable without the game code"
  [ -f "$CLI" ] || die "The framework is missing: $CLI"
  PY="$(command -v python3)"
  "$PY" "$CLI" ensure-emitters --project-root "$ROOT"
  "$PY" "$CLI" rebuild --config game.toml --project-root "$ROOT" --build-dir build-release \
    --target psx-runtime --exe-basename ISSPro98Recomp --no-pgo \
    --cmake-extra=-DISS_GAME_MODULE=ON \
    --cmake-extra=-DSDL_X11_XTEST=OFF \
    --cmake-extra=-DCMAKE_DISABLE_FIND_PACKAGE_OpenSSL=ON \
    --cmake-extra=-DCMAKE_DISABLE_FIND_PACKAGE_Freetype=ON
  [ -x "$EXE" ] || die "The build finished, but the executable is missing:" " $EXE"
  "$PY" "$ROOT/tools/stage_linux_runtime.py"
  step "[montar-pacote] Module self-test with the bundled tcc"
  "$MOD_PY" "$BUILD/modulo/construir_modulo.py" --runtime "$BUILD" \
    --gerado "$ROOT/modulo/autoteste" --saida "$BUILD/modulo/autoteste.so"
  unset APPIMAGE APPDIR APPIMAGE_EXTRACT_AND_RUN
  ISS_MODULO_AUTOTESTE=1 ISS_MODULO="$BUILD/modulo/autoteste.so" "$EXE" \
    || die "The module self-test failed."
  rm -f "$BUILD/modulo/autoteste.so" "$BUILD/modulo/autoteste.so.abi"
  ok "module self-test"
  printf '\n%sExecutable ready for the package: %s%s\n' "$G$B" "$BUILD" "$N"
  exit 0
fi

if [ "$JOGO" = modulo ]; then
  step "[1/7] Checking the computer and the free space"
  PY="$MOD_PY"
  ok "package tools (Python and tcc)"
else
  preparar_ferramentas_clang
fi

free_kb="$(df -Pk "$ROOT" | awk 'NR==2 {print $4}')"
if [ "${free_kb:-0}" -lt $((2 * 1024 * 1024)) ]; then
  die "Not enough free space. The install needs about 2 GB." \
    "Free some space and run the installer again."
fi
ok "free space is enough"

# --- Disc -------------------------------------------------------------------
step "[2/7] Preparing the disc"
mkdir -p "$DISC_DIR"
OFICIAL="$DISC_DIR/International Superstar Soccer Pro '98 (Europe) (En,Fr,De,Es).cue"
if [ -z "$DISC" ] && [ -f "$OFICIAL" ]; then DISC="$OFICIAL"; fi
if [ -z "$DISC" ]; then
  for ext in cue zip bin; do
    DISC="$(find "$DISC_DIR" -maxdepth 1 -iname "*.$ext" -print 2>/dev/null | sort | head -n1)"
    [ -n "$DISC" ] && break
  done
fi
if [ -z "$DISC" ]; then
  die "I could not find the game disc." \
    "Choose the .cue, the .bin, the .zip, or the folder with the .cue and the .bin." \
    "Or run: bash setup.sh /path/to/the/game.cue"
fi
[ -e "$DISC" ] || die "File not found: $DISC"
if [ -d "$DISC" ]; then DISC="$(cd "$DISC" && pwd)"
else DISC="$(cd "$(dirname "$DISC")" && pwd)/$(basename "$DISC")"; fi

CRIADOS="$DISC_DIR/.criados-pelo-setup"
: > "$CRIADOS"
DISC="$("$PY" - "$DISC" "$DISC_DIR" "$CRIADOS" <<'PY'
import os, re, shutil, sys, zipfile

src, disc_dir, criados = sys.argv[1], sys.argv[2], sys.argv[3]
_open = open

def open(path, mode="r", **kw):
    if "w" in mode:
        with _open(criados, "a", encoding="utf-8") as handle:
            handle.write(path + "\n")
    return _open(path, mode, **kw)

def copy(a, b):
    with open(b, "wb") as out, _open(a, "rb") as inp:
        shutil.copyfileobj(inp, out, 1 << 20)

def fail(*lines):
    print("\n".join(" " + line for line in lines), file=sys.stderr)
    sys.exit(2)

def same(a, b):
    return os.path.exists(b) and os.path.samefile(a, b)

def say(msg):
    print(" " + msg, file=sys.stderr)

def pick_in_folder(folder):
    found = {".cue": [], ".zip": [], ".bin": []}
    for directory in [folder] + sorted(
        os.path.join(folder, name) for name in os.listdir(folder)
        if os.path.isdir(os.path.join(folder, name))
    ):
        for name in sorted(os.listdir(directory)):
            ext = os.path.splitext(name)[1].lower()
            path = os.path.join(directory, name)
            if ext in found and os.path.isfile(path):
                found[ext].append(path)
    for ext in (".cue", ".zip", ".bin"):
        items = found[ext]
        if ext == ".zip":
            items = [
                item for item in items
                if zipfile.is_zipfile(item)
                and any(name.lower().endswith(".bin") for name in zipfile.ZipFile(item).namelist())
            ]
        if items:
            say("in the chosen folder, using: " + os.path.relpath(items[0], folder))
            return items[0]
    fail(
        "I could not find the game in that folder (no .cue, .bin, or .zip with a .bin):",
        " " + folder,
    )

if os.path.isdir(src):
    src = pick_in_folder(src)
ext = os.path.splitext(src)[1].lower()
if ext in (".7z", ".rar"):
    fail("Extract the .%s first, then choose the .cue or the folder." % ext[1:])
if ext in (".iso", ".chd", ".ecm", ".img", ".pbp"):
    # The translator accepts these images directly. Copy nothing.
    print(src)
    sys.exit(0)

if ext == ".zip":
    try:
        archive = zipfile.ZipFile(src)
    except zipfile.BadZipFile:
        fail("That .zip is damaged. Copy it again.")
    members = [item for item in archive.infolist() if not item.is_dir()]
    wanted = [item for item in members if item.filename.lower().endswith((".cue", ".bin"))]
    if not any(item.filename.lower().endswith(".bin") for item in wanted):
        fail("That .zip has no .bin inside.")
    for item in wanted:
        name = os.path.basename(item.filename)
        dest = os.path.join(disc_dir, name)
        if os.path.exists(dest) and os.path.getsize(dest) == item.file_size:
            say("already extracted: " + name)
            continue
        say("extracting " + name + " ...")
        with archive.open(item) as inp, open(dest, "wb") as out:
            shutil.copyfileobj(inp, out, 1 << 20)
    cues = [os.path.basename(item.filename) for item in wanted if item.filename.lower().endswith(".cue")]
    bins = [os.path.basename(item.filename) for item in wanted if item.filename.lower().endswith(".bin")]
    src = os.path.join(disc_dir, cues[0] if cues else bins[0])
    ext = os.path.splitext(src)[1].lower()

if ext == ".bin":
    name = os.path.basename(src)
    if not same(src, os.path.join(disc_dir, name)):
        say("copying " + name + " ...")
        copy(src, os.path.join(disc_dir, name))
    cue = os.path.join(disc_dir, os.path.splitext(name)[0] + ".cue")
    if not os.path.exists(cue):
        say("writing the missing .cue")
        with open(cue, "w", encoding="utf-8", newline="\n") as handle:
            handle.write('FILE "%s" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n' % name)
    print(cue)
    sys.exit(0)

if ext != ".cue":
    fail("I do not know how to use " + os.path.basename(src) + ". Choose a .zip, .cue, .bin, .chd, or .iso.")

src_dir = os.path.dirname(src)
text = open(src, encoding="utf-8", errors="replace").read()
files = re.findall(r'^\s*FILE\s+"([^"]+)"', text, re.M)
if not files:
    fail("The .cue does not name a .bin file.")
missing = [name for name in files if not os.path.isfile(os.path.join(src_dir, name))]
cue_out = os.path.join(disc_dir, os.path.basename(src))
if missing:
    fail(
        "The .cue names '%s', but that file is not beside the .cue." % missing[0],
        " " + src_dir,
        "Keep the .cue and every .bin in the same folder.",
    )
for name in files:
    source = os.path.join(src_dir, name)
    dest = os.path.join(disc_dir, name)
    if not same(source, dest):
        say("copying " + name + " ...")
        copy(source, dest)
if not same(src, cue_out):
    copy(src, cue_out)
print(cue_out)
PY
)" || die "Could not prepare the disc (see the reason above)."
ok "disc: $DISC"

# --- Framework --------------------------------------------------------------
if [ "$JOGO" = modulo ]; then
  step "[3/7] Checking the package and the disc"
else
  step "[3/7] Checking the framework and the disc"
fi
[ -f "$CLI" ] || die "The framework is missing: $CLI" \
  "Download the Linux package again. A GitHub source zip does not include it."
ok "framework ready"

cd "$ROOT"
if ! "$PY" "$CLI" verify-disc --config game.toml --project-root . --disc "$DISC"; then
  while IFS= read -r copied; do rm -f "$copied"; done < "$CRIADOS"
  rm -f "$CRIADOS"
  die "This disc is not the accepted Europe release (SLES-01218)." \
    "Other regions, or a damaged copy, are refused."
fi
rm -f "$CRIADOS"
ok "disc checked: SLES-01218"

recuar() {
  warn "$1"
  if [ "$ARCH" != x86_64 ]; then
    die "$1" \
      "The game module did not run with the bundled tcc." \
      "Linux ARM64 installs with that tcc. It does not switch to the x86 clang build."
  fi
  warn "I will install again by compiling with clang."
  cp -f "$LOG" "$ROOT/setup-tcc.log" 2>/dev/null || true
  cd "$ROOT"
  exec bash "$0" --otimizado ${ARGS[@]+"${ARGS[@]}"}
}

if [ "$JOGO" = modulo ]; then
  ABI="$(cat "$MOD_INFO/abi.txt") $(cat "$ROOT/VERSION" 2>/dev/null)"
  PRONTO=0
  if [ -f "$MOD_ARQ" ] && [ "$(cat "$MOD_ARQ.abi" 2>/dev/null)" = "$ABI" ]; then
    step "[4/7] The game code is already translated for this version"
    if "$PY" "$MOD_INFO/construir_modulo.py" --runtime "$BUILD" \
      --gerado "$GERADO" --verificar "$DISC" --so-verificar; then
      PRONTO=1
      ok "game module checked"
      step "[5/7] Nothing to compile"
    else
      warn "The installed module did not run. I will translate and compile again."
    fi
  fi
  if [ "$PRONTO" = 0 ]; then
    step "[4/7] Translating the game into C code"
    rm -rf "$GERADO"
    "$PY" "$CLI" generate --config game.toml --project-root . --disc "$DISC"
    ok "C code generated"
    if [ "$BUILD_GAME" = 1 ]; then
      step "[5/7] Compiling the game"
      if "$PY" "$MOD_INFO/construir_modulo.py" --runtime "$BUILD" \
        --gerado "$GERADO" --verificar "$DISC" --carimbo "$ABI"; then
        ok "game code compiled and checked"
      else
        recuar "The game code did not compile or run with tcc."
      fi
    else
      step "[5/7] Compile skipped (--sem-compilar)"
    fi
  fi
else
  step "[4/7] Translating the game into C code"
  rm -rf "$GERADO"
  "$PY" "$CLI" generate --config game.toml --project-root . --disc "$DISC"
  ok "C code generated"
  if [ "$BUILD_GAME" = 1 ]; then
    step "[5/7] Compiling the game (the longest step)"
    "$PY" "$CLI" rebuild --config game.toml --project-root . --build-dir build-release \
      --target psx-runtime --exe-basename ISSPro98Recomp --no-pgo \
      --cmake-extra=-DISS_GAME_MODULE=OFF \
      --cmake-extra=-DSDL_X11_XTEST=OFF \
      --cmake-extra=-DZLIB_ROOT="$ZLIB_ROOT" \
      --cmake-extra=-DCMAKE_DISABLE_FIND_PACKAGE_OpenSSL=ON \
      --cmake-extra=-DCMAKE_DISABLE_FIND_PACKAGE_Freetype=ON
    [ -x "$EXE" ] || die "The build finished, but the executable is missing:" " $EXE"
    ok "executable created"
  else
    step "[5/7] Compile skipped (--sem-compilar)"
  fi
fi

step "[6/7] Checking the installed game"
[ -x "$EXE" ] || die "The executable is missing:" " $EXE"
if [ "$JOGO" = modulo ]; then
  [ -f "$MOD_ARQ" ] || die "The game module is missing:" " $MOD_ARQ"
fi
ok "game ready"

step "[7/7] Creating the shortcuts"
LAUNCHER="$ROOT/jogar.sh"
if [ "$BUILD_GAME" = 1 ] && [ "$SHORTCUT" = 1 ] && [ "$OS" = Linux ]; then
  APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
  mkdir -p "$APPS"
  ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons"
  mkdir -p "$ICON_DIR"
  cp -f "$ROOT/assets/psxrecomp.png" "$ICON_DIR/iss-pro-98-recomp.png"
  cat > "$APPS/iss-pro-98-recomp.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=International Superstar Soccer Pro '98
Comment=Recompiled from your own disc
Exec=$LAUNCHER
Icon=$ICON_DIR/iss-pro-98-recomp.png
Categories=Game;
Terminal=false
EOF
  chmod +x "$APPS/iss-pro-98-recomp.desktop" "$LAUNCHER"
  if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPS" >/dev/null 2>&1 || true
  fi
  ok "applications menu: International Superstar Soccer Pro '98"
else
  step_note=1
  ok "shortcut skipped"
fi

if [ -n "${RECOMPLAUNCHER_DATA:-}" ]; then
  mkdir -p "$RECOMPLAUNCHER_DATA"
  printf 'prepared\n' > "$RECOMPLAUNCHER_DATA/prepared.txt"
fi

ETAPA="fim"
printf '\n%sInstallation complete.%s\n\n' "$G$B" "$N"
if [ "$BUILD_GAME" = 1 ]; then
  echo " To play:"
  if [ "$SHORTCUT" = 1 ] && [ "$OS" = Linux ]; then
    echo "  • look for \"International Superstar Soccer Pro '98\" in the applications menu;"
  fi
  echo "  • or run: \"$LAUNCHER\""
  echo
  echo " Executable: $EXE"
  echo " Memory cards: $BUILD/saves/"
fi
echo " Log: $LOG"
if [ "$PREPARE" = 1 ]; then
  exit 0
fi
exit 0
