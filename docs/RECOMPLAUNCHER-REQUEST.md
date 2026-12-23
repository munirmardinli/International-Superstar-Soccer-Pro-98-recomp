# Listing request for RecompLauncher

This is the draft to send after the GitHub repository and the first Linux release exist. RecompLauncher lists a recomp from its GitHub repo and reads `recomplauncher.json` from the release, not from the working copy.

Submit at [https://recomplauncher.com](https://recomplauncher.com) (developer hub: [https://recomplauncher.com/dev](https://recomplauncher.com/dev)). A free developer account is claimed with GitHub.

## Message

Hello RecompLauncher team,

Please list this recomp:

- Game: International Superstar Soccer Pro '98
- Recomp name: International Superstar Soccer Pro '98 Recompiled
- Console: PlayStation
- Original release: Europe, SLES-01218
- Repository: https://github.com/munirmardinli/iss-pro-98-recomp
- Systems: Linux x86-64 and macOS
- Release files: `ISSPro98Recomp-v0.1.0-linux-x86_64.AppImage`, `ISSPro98Recomp-v0.1.0-macos-arm64.zip`
- Toolchain: PSXRecomp
- Player copy: own dump of SLES-01218. BIN/CUE (the `.cue`, with both audio tracks beside it), CHD, or ISO
- BIOS: OpenBIOS is bundled. No retail BIOS and no disc are in the release

`recomplauncher.json` is in the repository, at the top of the Linux AppImage, and beside `ISSPro98Recomp.app` in the macOS zip. Easy Setup asks for the player's copy, checks SLES-01218 / `SLES_012.18`, and starts the game with `--disc`, `--no-launcher`, and `--memcard-dir {data}/saves`. Settings, saves, mods, logs, and cache stay under `{data}`.

The dumps values are the Redump Track 1 size and CRC32 for International Superstar Soccer Pro '98 (Europe) (En,Fr,De,Es): size `392798112`, CRC32 `bc17731f`.

This title is not on the catalog yet. The README uses the Get it on RecompLauncher badge that links to https://recomplauncher.com.

Thank you.

## Before you send it

1. Create the public GitHub repository `munirmardinli/iss-pro-98-recomp` and push this project, including the submodules. Do not push the disc, extracted `SLES_012.18`, generated C, or a retail BIOS.
2. Build the Linux AppImage with `./build-docker.sh` and the macOS zip with `./build-macos.sh`, then publish `v0.1.0` with those archives and their `.sha256` files. The build and GitHub CI (`linux.yml`, `macos.yml`) do not need a disc. The first start builds the game from the player's cue.
3. Confirm the AppImage contains `recomplauncher.json` at the AppDir root, and the macOS zip contains `recomplauncher.json` beside `ISSPro98Recomp.app`.
4. If the repository name is different, change `repo` in `recomplauncher.json` before the release.

## What this request does not claim

- A Windows build
- A finished play-through of a full match
- A check inside the RecompLauncher interface
- Steam Deck
- Recomp Achievements
