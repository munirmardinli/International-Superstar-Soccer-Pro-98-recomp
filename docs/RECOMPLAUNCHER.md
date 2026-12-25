# RecompLauncher

RecompLauncher is the shared launcher for recompilations: [recomplauncher.com](https://recomplauncher.com). The guide for adding a title is [ADD-SUPPORT.md](https://github.com/elripalda/RecompLauncher/blob/main/docs/ADD-SUPPORT.md).

This game is not listed there yet. The README therefore uses the required badge, not a hand-drawn one.

The launcher inside the game is a different thing. `recomp-ui` has its own start screen. `RECOMP_LAUNCHER` in that UI means that screen, not elripalda RecompLauncher.

## Manifest

`recomplauncher.json` lives in the project root, in the AppImage, and in the macOS disk image.

Important fields:

- `inputs[0].id` is `game`. The label names the `.cue`, so `{input:game}` is the cue for BIN/CUE and not a single track.
- Accepted extensions: `cue`, `chd`, `iso`, `bin`, `img`, `car`.
- Check: id `SLES-01218`, ISO 9660 name `SLES_012.18`.
- Europe dump hint: track size `392798112`, CRC32 `bc17731f`.
- `prepare.program` looks for `ISSPro98Recomp.app` on macOS and `setup.sh` on Linux and Steam Deck. `start.program` looks for `ISSPro98Recomp.app`, `jogar.sh`, and the bare program name.
- Prepare: `--prepare --disc {input:game}`. Done when `{data}/prepared.txt` exists.
- Arguments: `--disc {input:game} --no-launcher --memcard-dir {data}/saves`
- Settings live in `{data}/settings.toml`.
- Saves: `{data}/saves` and `{data}/settings.toml`.

`{data}` is the launcher data folder. The game sees the same place as the environment variable `RECOMPLAUNCHER_DATA`.

`repo` is `munirmardinli/iss-pro-98-recomp`.

`prepare` builds the game from the player's cue on this computer. After that, start reads cue, CHD, and ISO.

Check the schema in an environment where `jsonschema` is installed:

```sh
python3 -m jsonschema -i recomplauncher.json https://recomplauncher.com/schema/recomplauncher.json
```

The exact command depends on the installed jsonschema version. The schema at the URL in `$schema` is authoritative.

## Data folder

Without `RECOMPLAUNCHER_DATA`, the program writes beside the executable. That is a start outside this launcher.

When RecompLauncher sets the variable, these live there:

- `settings.toml`
- `saves/`
- `mods/`
- caches, logs, diagnostics, and replays that the runtime would otherwise write beside the program

Shipped files stay beside the program: `game.toml`, OpenBIOS, assets, bundled mods. At start, the runtime copies missing bundled mods into the data folder once.

So this still works after a `chdir` into the data folder, the runtime remembers the program folder before it changes the working directory. That change is in `patches/recomplauncher-data-paths.patch` and in the local copies of `psxrecomp/runtime/src/main.cpp` and `psx_keybinds.c`. A fresh submodule checkout receives the patch during CMake configure.

A start without the variable must keep the old behavior. If you touch the patch, check both starts:

1. Without the variable: saves appear beside the program.
2. With the variable: saves appear only in the data folder, and the game still finds the BIOS and `game.toml`.

Example of the second start, not the player path:

```sh
RECOMPLAUNCHER_DATA="/tmp/iss98-data" ./build/release/ISSPro98Recomp \
  --disc "International Superstar Soccer Pro 98/International Superstar Soccer Pro '98 (Europe) (En,Fr,De,Es).cue" \
  --no-launcher \
  --memcard-dir "/tmp/iss98-data/saves"
```

## Launcher settings

The manifest offers window mode, window size, internal resolution, V-Sync, and renderer. The values match the keys in `settings.toml`:

- `video/fullscreen`: `0` windowed, `1` fullscreen, `2` exclusive
- `video/window_width`: width; height stays 4:3
- `video/internal_resolution`: `1x`, `2x`, `4x`, `8x`
- `video/vsync`: `on`, `immediate`, `adaptive`, `vrr`
- `video/renderer`: `opengl` or `software`

A fresh profile from the manifest sets OpenGL, a 1280-wide window, V-Sync on, resolution 4x, and aspect ratio 4:3.

## Not yet checked in RecompLauncher itself

On this machine, the data path was started with `RECOMPLAUNCHER_DATA` set when that check ran. The RecompLauncher interface, install from the disk image, and Easy Setup were not clicked through here. Anyone who ships the package should walk that path once on the target system: read the release, choose the cue, press Play, save, start again, and find the save.
