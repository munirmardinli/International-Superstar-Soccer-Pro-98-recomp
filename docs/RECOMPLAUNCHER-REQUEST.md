# Listing request for RecompLauncher

This is the draft to send after the GitHub repository and the first release exist. RecompLauncher lists a recomp from its GitHub repo and reads `recomplauncher.json` from the release, not from the working copy.

Submit at [https://recomplauncher.com](https://recomplauncher.com) (developer hub: [https://recomplauncher.com/dev](https://recomplauncher.com/dev)). A free developer account is claimed with GitHub.

## Message

Hello RecompLauncher team,

Please list this recomp:

- Game: International Superstar Soccer Pro '98
- Recomp name: International Superstar Soccer Pro '98 Recompiled
- Console: PlayStation
- Original release: Europe, SLES-01218
- Repository: https://github.com/munirmardinli/iss-pro-98-recomp
- Systems: Steam Deck, Linux ARM64, and macOS
- Release files: `ISSPro98Recomp-v<version>-steamdeck-x86_64.AppImage`, `ISSPro98Recomp-v<version>-linux-arm64.AppImage`, `ISSPro98Recomp-v<version>-macos-arm64.dmg`. `<version>` is the number in `VERSION`.
- Toolchain: PSXRecomp
- Player copy: own dump of SLES-01218. BIN/CUE (the `.cue`, with both audio tracks beside it), CHD, or ISO
- BIOS: OpenBIOS is bundled. No retail BIOS and no disc are in the release

`recomplauncher.json` is in the repository, in the AppImage, and beside `ISSPro98Recomp.app` in the disk image. Easy Setup asks for the player's copy, checks SLES-01218 / `SLES_012.18`, and starts the game with `--disc`, `--no-launcher`, and `--memcard-dir {data}/saves`. Settings, saves, mods, logs, and cache stay under `{data}`.

The dumps values are the Redump Track 1 size and CRC32 for International Superstar Soccer Pro '98 (Europe) (En,Fr,De,Es): size `392798112`, CRC32 `bc17731f`.

This title is not on the catalog yet. The README uses the Get it on RecompLauncher badge that links to https://recomplauncher.com.

Thank you.

## Before you send it

1. Create the public GitHub repository `munirmardinli/iss-pro-98-recomp` and push this project, including the submodules. Do not push the disc, extracted `SLES_012.18`, generated C, or a retail BIOS.
2. Let GitHub CI pack the AppImage (`steamdeck.yml`) and pack the disk image with `./build-macos.sh` or `macos.yml`, then publish `v` plus the number in `VERSION` with those two files. The build and GitHub CI do not need a disc. On Linux, the first start builds the game from the player's cue. The Steam Deck install installs no packages.
3. Confirm the AppImage contains `recomplauncher.json`, and the disk image contains `recomplauncher.json` beside `ISSPro98Recomp.app`.
4. If the repository name is different, change `repo` in `recomplauncher.json` before the release.

## What this request does not claim

- A Windows build
- A finished play-through of a full match
- A check inside the RecompLauncher interface
- A first start on a Steam Deck
- Recomp Achievements
