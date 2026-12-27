# Packaging

Linux and Steam Deck use `installer/make_package.py`. macOS uses `tools/player_kit.py` and `./build-macos.sh`. Neither package contains a disc, a retail BIOS, saves, or generated game C. `dist/` holds the AppImage and the disk image.

[Build](BUILDING.md) first.

Output goes to `dist/`.

## Linux and Steam Deck

GitHub builds the executable without the game code, then packs:

```text
dist/ISSPro98Recomp-v<version>-steamdeck-x86_64.AppImage
dist/ISSPro98Recomp-v<version>-linux-arm64.AppImage
```

The first file is for Linux x86_64 and Steam Deck. The second is for Linux ARM64.

The AppImage contains:

- `install.sh`, `setup.sh`, and `jogar.sh`
- the executable `build-release/ISSPro98Recomp`, without game code
- the translator `psxrecomp-game`
- Python and tcc in `build-release/overlay_toolchain`
- the sources needed to translate the player's disc
- `recomplauncher.json`

The first start copies the files to `~/iss-pro-98` and opens the installer. That install translates the player's own disc and compiles only the game module. It installs no packages on SteamOS.

The compiler pack is used only to build the executable. It stays out of the download. The package script stops if the AppImage would be larger than 150 MB.

The package script stops if it finds a disc file, generated game C, or a compiled game module.

## macOS

A macOS build produces:

```text
dist/ISSPro98Recomp-v<version>-macos-arm64.dmg
```

The disk image holds `ISSPro98Recomp.app` and `recomplauncher.json`. The first start on the Mac builds the game from the player's cue.

## Check before you share a package

The unpacked release must not contain:

- `.cue`, `.bin` other than `openbios.bin`, `.iso`, `.chd`, `.img`
- `SLES_012.18`
- `SCPH1001.BIN` or any other retail BIOS
- memory cards, `settings.toml`, `disc.cfg`
- generated game C or `isspro_jogo.so`

```sh
python3 tools/check_package.py "dist/ISSPro98Recomp-v$(python3 tools/version.py)-steamdeck-x86_64.AppImage"
python3 tools/check_package.py "dist/ISSPro98Recomp-v$(python3 tools/version.py)-linux-arm64.AppImage"
```

Then install with your own disc and save once. A package that only builds is not yet a tested game.

`tools/check_package.py` refuses an archive that contains a dump, a retail BIOS, or player state.

GitHub CI and the release workflow are described in [Releasing](RELEASING.md).
