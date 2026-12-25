#!/usr/bin/env bash
# Windowed installer for Linux and Steam Deck.
# Asks where the original game is, then runs setup.sh.
#
#   bash install.sh
#   bash install.sh --terminal
set -uo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SETUP="$ROOT/setup.sh"
DISC_DIR="$ROOT/disc"
OFICIAL="International Superstar Soccer Pro '98 (Europe) (En,Fr,De,Es)"
BIN_SIZE=392798112
NL=$'\n'

FORCE_TERMINAL=0
while [ $# -gt 0 ]; do
  case "$1" in
    --terminal) FORCE_TERMINAL=1 ;;
    --lang) shift ;;
    --lang=*) ;;
  esac
  shift
done

T_TITLE="ISS Pro 98 Recomp Installer"
T_WHERE="Where is the original game (European version, SLES-01218)?"
T_OPT_FILE="A file: the .zip, the .cue or the .bin"
T_OPT_FOLDER="A folder with the .cue and the .bin"
T_COLUMN="What you have"
T_BTN_FILE="A file"; T_BTN_FOLDER="A folder"
T_PICK_FILE="Choose the game: .zip, .cue or .bin"
T_PICK_FOLDER="Choose the folder with the .cue and the .bin"
T_FILTER_GAME="Game (.zip, .cue, .bin)"; T_FILTER_ALL="All files"
T_TERM_ASK="Where is the original game? It can be the .zip, the .cue, the .bin or the folder with the .cue + .bin.\nDrag the file or folder into this window and press Enter:"
T_YN="[Y/n]"
T_ERR_FOLDER="I couldn't find the game in this folder:\n\n%s\n\nChoose the folder that has the .cue and the .bin, or choose the game's .zip."
T_ERR_NOTFOUND="File not found:\n\n%s"
T_SUM_FOLDER="Folder: %s\nFiles found:"
T_AND_MORE="and %s more"
T_SUM_FILE="File: %s"
T_WARN_SIZE="Warning: this .bin is not the size of the European data track (392,798,112 bytes). The installation will most likely reject it."
T_ERR_CUE="The .bin is not in the same folder as the .cue:\n\n%s\n\nPut the .cue and the .bin together in the same folder and choose again."
T_ERR_ARCHIVE="The file is compressed as .%s.\n\nExtract it first and choose the folder that comes out."
T_ERR_UNKNOWN="I don't know how to use this file:\n\n%s\n\nChoose the .zip, the .cue, the .bin, the .chd, the .iso, or the folder with the .cue and the .bin."
T_EXISTING="The game is already in the project's disc folder:\n\n%s\n\nUse this one?"
T_BTN_USE="Use this one"; T_BTN_OTHER="Choose another"
T_SUM_EXISTING="Game already in the project's disc folder."
T_CONFIRM_RAPIDO="Ready to install.\n\n%s\n\n• The game is copied to the project's disc folder; your original file is not changed.\n• It takes a few minutes and needs no internet connection: everything comes in the package.\n• Nothing else needs to be installed."
T_CONFIRM="Ready to install.\n\n%s\n\n• The game is copied to the project's disc folder; your original file is not changed.\n• The fast install could not be used, so this compiles the whole game.\n• The first time, it downloads the build tools (up to 830 MB). Nothing is installed on the system."
T_BTN_INSTALL="Install"; T_BTN_CANCEL="Cancel"
T_STARTING="Starting the installation..."
T_STEPS="Checking the computer|Preparing the disc|Checking the package and the disc|Translating the game into C code|Compiling the game|Checking the installed game|Creating the shortcuts"
T_COMPILING="Compiling the game: part %s of %s"
T_CANCELLED="Installation cancelled.\n\nTo continue later, open the installer again: it reuses what was already done."
T_DONE="Installation complete.\n\nThe game is in your applications menu as \"International Superstar Soccer Pro '98\"."
T_BTN_PLAY="Play now"; T_BTN_CLOSE="Close"
T_FAIL_TITLE="%s: the installation stopped"
T_FAIL_HEAD="The installation stopped. The last messages are below.\nFull log: %s"
T_NO_TERM="I couldn't find a terminal program to show the installation.\n\nOpen a terminal in the folder %s and run: bash setup.sh"
T_NO_SETUP="I couldn't find setup.sh in %s. Run the installer from inside the project folder."
T_PRESS_ENTER="Press Enter to close this window..."

tr_() {
  local fmt="$1"; shift
  # shellcheck disable=SC2059
  printf "$fmt" "$@"
}

UI=terminal
if [ "$FORCE_TERMINAL" = 0 ]; then
  if [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
    if command -v zenity >/dev/null 2>&1; then UI=zenity
    elif command -v kdialog >/dev/null 2>&1; then UI=kdialog
    fi
  fi
fi
if [ "$UI" = terminal ] && [ ! -t 0 ]; then
  for term in konsole gnome-terminal kgx xfce4-terminal mate-terminal xterm x-terminal-emulator; do
    command -v "$term" >/dev/null 2>&1 || continue
    case "$term" in
      gnome-terminal|kgx) exec "$term" -- bash "$0" --terminal ;;
      xfce4-terminal|mate-terminal) exec "$term" -x bash "$0" --terminal ;;
      *) exec "$term" -e bash "$0" --terminal ;;
    esac
  done
  exit 1
fi

msg_info() {
  case "$UI" in
    zenity) zenity --info --no-markup --title "$T_TITLE" --width 480 --text "$1" ;;
    kdialog) kdialog --title "$T_TITLE" --msgbox "$1" ;;
    *) printf '\n%s\n' "$1" ;;
  esac
}

msg_error() {
  case "$UI" in
    zenity) zenity --error --no-markup --title "$T_TITLE" --width 480 --text "$1" ;;
    kdialog) kdialog --title "$T_TITLE" --error "$1" ;;
    *) printf '\n%s\n' "$1" >&2 ;;
  esac
}

ask() {
  case "$UI" in
    zenity) zenity --question --no-markup --title "$T_TITLE" --width 480 --text "$1" \
      --ok-label "$2" --cancel-label "$3" ;;
    kdialog) kdialog --title "$T_TITLE" --yes-label "$2" --no-label "$3" --yesno "$1" ;;
    *) local answer; printf '\n%s\n%s ' "$1" "$T_YN"; read -r answer || return 1
      case "$answer" in ""|y|Y|yes|Yes) return 0 ;; *) return 1 ;; esac ;;
  esac
}

choose_kind() {
  case "$UI" in
    zenity) zenity --list --radiolist --title "$T_TITLE" --width 480 --height 240 --text "$T_WHERE" \
      --column "" --column "id" --column "$T_COLUMN" --hide-column 2 --print-column 2 \
      TRUE file "$T_OPT_FILE" FALSE folder "$T_OPT_FOLDER" ;;
    kdialog) kdialog --title "$T_TITLE" --radiolist "$T_WHERE" file "$T_OPT_FILE" on folder "$T_OPT_FOLDER" off ;;
  esac
}

start_dir() {
  local directory
  directory="$(xdg-user-dir DOWNLOAD 2>/dev/null || true)"
  [ -d "$directory" ] || directory="$HOME/Downloads"
  [ -d "$directory" ] || directory="$HOME"
  printf '%s' "$directory"
}

pick() {
  local directory
  directory="$(start_dir)"
  case "$UI:$1" in
    zenity:file) zenity --file-selection --title "$T_PICK_FILE" --filename "$directory/" \
      --file-filter "$T_FILTER_GAME | *.zip *.cue *.bin *.chd *.iso *.ZIP *.CUE *.BIN" \
      --file-filter "$T_FILTER_ALL | *" ;;
    zenity:folder) zenity --file-selection --directory --title "$T_PICK_FOLDER" --filename "$directory/" ;;
    kdialog:file) kdialog --title "$T_PICK_FILE" --getopenfilename "$directory" \
      "*.zip *.cue *.bin *.chd *.iso *.ZIP *.CUE *.BIN|$T_FILTER_GAME" ;;
    kdialog:folder) kdialog --title "$T_PICK_FOLDER" --getexistingdirectory "$directory" ;;
  esac
}

ask_path_terminal() {
  local path
  printf '\n%b\n> ' "$T_TERM_ASK"
  read -r path || return 1
  path="${path#"${path%%[![:space:]]*}"}"; path="${path%"${path##*[![:space:]]}"}"
  case "$path" in \'*\') path="${path:1:${#path}-2}" ;; \"*\") path="${path:1:${#path}-2}" ;; esac
  path="${path#file://}"
  [ -n "$path" ] || return 1
  printf '%s' "$path"
}

fsize() { stat -c %s "$1" 2>/dev/null || stat -f %z "$1" 2>/dev/null || echo 0; }
lower() { printf '%s' "$1" | tr 'A-Z' 'a-z'; }

check_choice() {
  local path="$1" ext list n
  RESUMO=""; ERRO=""
  if [ -d "$path" ]; then
    list="$(find "$path" -maxdepth 2 -type f \( -iname '*.cue' -o -iname '*.bin' -o -iname '*.zip' -o -iname '*.chd' -o -iname '*.iso' \) 2>/dev/null | sort)"
    if [ -z "$list" ]; then ERRO="$(tr_ "$T_ERR_FOLDER" "$path")"; return 1; fi
    RESUMO="$(tr_ "$T_SUM_FOLDER" "$path")"
    n=0
    while IFS= read -r file; do
      n=$((n + 1)); [ "$n" -le 4 ] && RESUMO="$RESUMO${NL} • ${file#"$path"/}"
    done <<< "$list"
    [ "$n" -gt 4 ] && RESUMO="$RESUMO${NL} • $(tr_ "$T_AND_MORE" $((n - 4)))"
    return 0
  fi
  if [ ! -f "$path" ]; then ERRO="$(tr_ "$T_ERR_NOTFOUND" "$path")"; return 1; fi
  ext="$(lower "${path##*.}")"
  case "$ext" in
    zip|chd|iso) RESUMO="$(tr_ "$T_SUM_FILE" "$path")" ;;
    cue)
      if ! find "$(dirname "$path")" -maxdepth 1 -type f -iname '*.bin' | grep -q .; then
        ERRO="$(tr_ "$T_ERR_CUE" "$path")"; return 1
      fi
      RESUMO="$(tr_ "$T_SUM_FILE" "$path")" ;;
    bin)
      RESUMO="$(tr_ "$T_SUM_FILE" "$path")"
      [ "$(fsize "$path")" != "$BIN_SIZE" ] && RESUMO="$RESUMO${NL}${NL}$T_WARN_SIZE" ;;
    7z|rar) ERRO="$(tr_ "$T_ERR_ARCHIVE" "$ext")"; return 1 ;;
    *) ERRO="$(tr_ "$T_ERR_UNKNOWN" "$path")"; return 1 ;;
  esac
  return 0
}

progress_filter() {
  awk -v steps="$T_STEPS" -v compiling="$T_COMPILING" '
    BEGIN { split("1 4 7 12 18 93 98", base, " "); split(steps, name, "|"); s = 0 }
    /==> \[[1-7]\/7\]/ {
      s = substr($0, index($0, "==> [") + 5, 1) + 0
      print base[s]; print "# [" s "/7] " name[s]; fflush(); next
    }
    s == 5 && /^\[[0-9]+\/[0-9]+\]/ {
      split(substr($0, 2), a, /[\/\]]/)
      if (a[2] >= 1) {
        p = 18 + int(75 * a[1] / a[2])
        if (p != last) { last = p; print p
          print "# [5/7] " sprintf(compiling, a[1], a[2]); fflush() }
      }
    }
  '
}

run_zenity() {
  local out pid rc
  out="$(mktemp "${TMPDIR:-/tmp}/iss-installer.XXXXXX")"
  setsid bash "$SETUP" --sim "$@" >"$out" 2>&1 &
  pid=$!
  zenity --progress --title "$T_TITLE" --width 560 --auto-close --percentage 0 \
    --text "$T_STARTING" < <(tail -n +1 -f --pid="$pid" "$out" | progress_filter)
  if kill -0 "$pid" 2>/dev/null; then
    kill -TERM -- "-$pid" 2>/dev/null; sleep 2; kill -KILL -- "-$pid" 2>/dev/null
    wait "$pid" 2>/dev/null; rm -f "$out"
    msg_info "$T_CANCELLED"
    return 130
  fi
  wait "$pid"; rc=$?
  if [ "$rc" -eq 0 ]; then
    rm -f "$out"
    if ask "$T_DONE" "$T_BTN_PLAY" "$T_BTN_CLOSE"; then
      setsid "$ROOT/jogar.sh" >/dev/null 2>&1 &
    fi
  else
    {
      tr_ "$T_FAIL_HEAD" "$ROOT/setup.log"
      echo; echo; echo "────────────────────────────────────────"; echo
      tail -n 40 "$out"
    } | zenity --text-info --title "$(tr_ "$T_FAIL_TITLE" "$T_TITLE")" --width 820 --height 520 --font "monospace 9"
    rm -f "$out"
  fi
  return "$rc"
}

run_in_terminal() {
  if [ -t 0 ] && [ -t 1 ]; then exec bash "$SETUP" "$@"; fi
  local wrap=(bash -c 'bash "$0" "${@:2}"; echo; read -rp "$1 " _' "$SETUP" "$T_PRESS_ENTER" "$@")
  for term in konsole gnome-terminal kgx xfce4-terminal mate-terminal tilix kitty alacritty xterm x-terminal-emulator; do
    command -v "$term" >/dev/null 2>&1 || continue
    case "$term" in
      gnome-terminal|kgx|tilix) "$term" -- "${wrap[@]}" ;;
      xfce4-terminal|mate-terminal) "$term" -x "${wrap[@]}" ;;
      kitty) "$term" "${wrap[@]}" ;;
      *) "$term" -e "${wrap[@]}" ;;
    esac
    return $?
  done
  msg_error "$(tr_ "$T_NO_TERM" "$ROOT")"
  return 1
}

[ -f "$SETUP" ] || { msg_error "$(tr_ "$T_NO_SETUP" "$ROOT")"; exit 1; }

DISC=""; USAR_DISC=0
if [ -f "$DISC_DIR/$OFICIAL.cue" ]; then
  if ask "$(tr_ "$T_EXISTING" "$DISC_DIR/$OFICIAL.cue")" "$T_BTN_USE" "$T_BTN_OTHER"; then
    USAR_DISC=1; RESUMO="$T_SUM_EXISTING"
  fi
fi

if [ "$USAR_DISC" = 0 ]; then
  while :; do
    if [ "$UI" = terminal ]; then
      DISC="$(ask_path_terminal)" || exit 0
    else
      kind="$(choose_kind)" || exit 0
      [ -n "$kind" ] || exit 0
      DISC="$(pick "$kind")" || continue
      [ -n "$DISC" ] || continue
    fi
    DISC="${DISC%/}"
    if check_choice "$DISC"; then break; fi
    msg_error "$ERRO"
  done
fi

if [ -f "$ROOT/build-release/modulo/abi.txt" ]; then
  T_CONFIRM="$T_CONFIRM_RAPIDO"
fi
ask "$(tr_ "$T_CONFIRM" "$RESUMO")" "$T_BTN_INSTALL" "$T_BTN_CANCEL" || exit 0

ARGS=()
[ -n "$DISC" ] && ARGS=("$DISC")
if [ "$UI" = zenity ]; then run_zenity ${ARGS[@]+"${ARGS[@]}"}
else run_in_terminal ${ARGS[@]+"${ARGS[@]}"}; fi
