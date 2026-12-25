# Packaging

`tools/player_kit.py` packages the Steam Deck and macOS player kits. GitHub packs the Steam Deck AppImage. `./build-macos.sh` packs the macOS kit on a Mac. The kit copies no disc, no retail BIOS, no saves, and no generated C. The first start builds the game from the player's cue.

[Build](BUILDING.md) first.

Output goes to `dist/`.

## What goes into the package

- the player-kit starter `ISSPro98Recomp`
- the translator `psxrecomp-game`
- the compiler pack `cmake-clang-v1-linux-x64.zip` for Steam Deck, or `cmake-clang-v1-macos-universal.zip` on macOS
- the sources needed to build the game, including `game.toml` without the developer line `disc = ...`
- the libwebp archive the Steam Deck build needs, so that start stays offline
- `recomplauncher.json`
- `README.md`, `CHANGELOG.md`, `START_HERE.txt`, and `docs/`

The script stops if it finds a disc file, a file named `SCPH...`, `settings.toml`, `state.toml`, `disc.cfg`, or `bios.cfg` in the package. `bios/openbios.bin` is the exception to the rule against `.bin`.

## Steam Deck

A Steam Deck build produces the AppImage, and a tarball of the same folder:

```text
dist/ISSPro98Recomp-v<version>-steamdeck-x86_64.AppImage
dist/ISSPro98Recomp-v<version>-steamdeck-x86_64.tar.xz
```

The AppImage is the Steam Deck file on the GitHub release. The desktop file is `packaging/linux/ISSPro98Recomp.desktop`. The icon beside it is named `ISSPro98Recomp.png`.

The first start uses the compiler pack in the kit. It installs no packages on SteamOS.

## macOS

A macOS build produces:

```text
dist/ISSPro98Recomp-v<version>-macos-arm64.zip
dist/ISSPro98Recomp-v<version>-macos-arm64.dmg
```

The zip holds `ISSPro98Recomp.app` and `recomplauncher.json`.

The Steam Deck workflow puts `appimagetool` on the runner. Packaging stops if `appimagetool` is missing.

## Check before you share a package

The unpacked release must not contain:

- `.cue`, `.bin` other than `openbios.bin`, `.iso`, `.chd`, `.img`
- `SLES_012.18`
- `SCPH1001.BIN` or any other retail BIOS
- memory cards, `settings.toml`, `disc.cfg`

```sh
python3 tools/check_package.py "dist/ISSPro98Recomp-v$(python3 tools/version.py)-steamdeck-x86_64.AppImage"
```

Check the AppImage on Linux, where that program can run.

Then start the program with your own disc and save once. A package that only builds is not yet a tested game.

## What this script does not replace

`psxrecomp/tools/package_title_release.py` is the framework packager. It expects `packaging/release.toml` and the usual framework flow. This project packages with `tools/player_kit.py`, because the release is the player kit and needs `recomplauncher.json` and the AppImage.

Each archive gets a `.sha256` file beside it. `tools/check_package.py` checks the checksum and refuses an archive that contains a dump, a retail BIOS, or player state.

GitHub CI and the release workflow are described in [Releasing](RELEASING.md).

## Version

The version is only in `VERSION`. `python3 tools/version.py` prints it. Packaging, the workflows, and the player kit read that file. Change that number and add the matching `CHANGELOG.md` section, then rebuild and package again. Packaging writes that version into `START_HERE.txt`.
