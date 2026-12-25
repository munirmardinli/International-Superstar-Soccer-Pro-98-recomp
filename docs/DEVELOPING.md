# Developing

This project is a title for [PSXRecomp](https://github.com/RetroPortingToolKit/psxrecomp). The engine stays in the submodule. Title rules, seeds, hooks, and package data stay here.

To follow the same path for another PS1 game, start from your own disc and `python3 psxrecomp/tools/title.py add`. `add` does not overwrite an existing title project. This game is already set up. Do not run `add` again in this folder.

## Layout

| Path | Role |
| --- | --- |
| `title.toml` | Name, id, executable name, OpenBIOS, icon |
| `game.toml` | Boot file, disc check, seeds, video, netplay fingerprint |
| `seeds/ghidra_funcs.txt` | Function starts for the recompiler |
| `src/hooks/` | Your own C or C++ hooks, once any are needed |
| `patches/recomplauncher-data-paths.patch` | Data folder for RecompLauncher |
| `recomplauncher.json` | Contract with RecompLauncher |
| `packaging/` | Release package and Steam Deck desktop file |
| `assets/` | Original icon |
| `tools/make_icon.py` | Regenerates the icon |
| `docs/` | This handbook |
| `psxrecomp/`, `recomp-ui/` | Submodules |
| `build/` | Generated C and the built program; do not commit |
| `International Superstar Soccer Pro 98/` | Local disc; do not commit |
| `disc/` | Extracted boot program from that disc; do not commit |

`game.toml` was generated from the disc. The comments there are the automatic detection. Before sharing, check the values against your own disc.

Fixed values for this title:

- Name: International Superstar Soccer Pro '98
- Id: SLES-01218
- Boot program: SLES_012.18
- Load address: `0x80010000`
- Entry: `0x800155C8`
- Players: 2
- Default controller: digital
- Netplay requires a cue, 3 tracks, and the fingerprint in `game.toml`

Netplay is not a finished multiplayer promise in this title. The fingerprint is in place if the online path is checked later.

## Regenerate

After a change to the seeds or to `game.toml`:

```sh
python3 psxrecomp/tools/title.py generate --project-root . --disc "International Superstar Soccer Pro 98/International Superstar Soccer Pro '98 (Europe) (En,Fr,De,Es).cue"
python3 psxrecomp/tools/title.py build --project-root . --mode release --disc "International Superstar Soccer Pro 98/International Superstar Soccer Pro '98 (Europe) (En,Fr,De,Es).cue"
```

`generate` writes to `build/generated/game/`. Do not edit those files by hand, and do not commit them.

## If the game hangs or runs wrong

First record how far it gets: BIOS, menu, kickoff, match, save, load.

Then:

1. Build and start with `--mode qa`. That mode stops at the first piece that was not translated natively.
2. Check the missing address. If it is a real function, add the start to `seeds/ghidra_funcs.txt` and generate again.
3. Write a hook under `src/hooks/` only when the engine does not reproduce the game's behavior. `title.toml` picks up `src/hooks/*.c` and `src/hooks/*.cpp`.
4. After each such step, start again with your own disc.

Engine pages for that work:

- `psxrecomp/docs/FUNCTION_DISCOVERY.md`
- `psxrecomp/docs/TITLE_APP.md`
- `psxrecomp/docs/GAME_PROJECT_SETUP.md`
- `psxrecomp/docs/TESTING.md`
- `psxrecomp/docs/ORIGINAL_DISC_POLICY.md`
- `psxrecomp/docs/PLAYER_SETTINGS.md`

Do not guess seeds. A wrong address can make the build worse. The current list has 1121 entries from the first discovery pass.

## Checklist for a playable build

These points are the bar, not a claim about the current build:

- Boot with OpenBIOS through to the game menu
- One friendly or league match through to the final whistle
- Goal, replay, and half time, where the game shows them
- CD audio or stadium music, with BIN/CUE and all three tracks
- Create a memory card, save, quit, load the save
- Two gamepads
- Windowed and fullscreen
- Start through RecompLauncher, with the save in the data folder
- Start without that launcher, with the save beside the program
- Package contains no disc and no retail BIOS

## What already ran on this build

Filled in after the Steam Deck package and the listing request: see the end of the current work.

## What is not checked yet

- A full match played by hand, past the menu
- CHD and ISO as a player start
- The RecompLauncher interface itself
- A first start on a Steam Deck
- Netplay

Do not extend the workflow so that it downloads a disc. The workflow packs the player kit. The game build still needs the player's own disc, and the disc stays off GitHub.

## Bring another game to the same state

1. Make a separate folder. Do not overwrite this title.
2. Prepare your own disc. Publish none of it.
3. Fetch the framework and the UI as submodules.
4. Run `title.py add` with your own disc.
5. Set `title.toml` to OpenBIOS for the player package, if the title boots without a retail BIOS.
6. Build a release and start it with your own disc.
7. Write `recomplauncher.json` from ADD-SUPPORT. The input label must name the cue when BIN/CUE has several tracks.
8. Change a data path only when the launcher sets `RECOMPLAUNCHER_DATA`. Without that variable, keep the previous behavior.
9. Package, and check the package for disc files.
10. Put the badge in the README while the title is not listed.
11. Only after that, do hooks, seeds, and play tests.

The legal and practical line stays the same: the program may be shared, the disc may not. Someone who wants to play uses their own copy.
