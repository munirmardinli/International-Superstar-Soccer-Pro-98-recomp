# International Superstar Soccer Pro '98

<a href="https://recomplauncher.com"><picture><source media="(prefers-color-scheme: dark)" srcset="https://recomplauncher.com/assets/press/launcher/badge-light.svg"><img alt="Get it on RecompLauncher" src="https://recomplauncher.com/assets/press/launcher/badge-dark.svg" height="48"></picture></a>

Native recompilation of the Europe PlayStation release **SLES-01218**, built with [PSXRecomp](https://github.com/RetroPortingToolKit/psxrecomp).

![Icon](assets/icon.png)

The handbook is in [docs/README.md](docs/README.md): playing, building from your own disc, packaging, RecompLauncher, the icon, and how to continue the port. The documentation is in English, the same language as RecompLauncher and PSXRecomp.

## How to play

You need your own copy of *International Superstar Soccer Pro '98* (Europe). The release does not include the disc, extracted game files, or a retail BIOS. OpenBIOS is bundled.

Accepted copies: BIN/CUE (pick the `.cue`, with every track beside it), CHD, or ISO. For the disc music, BIN/CUE or a complete CHD is the safe choice.

With RecompLauncher, install a release and choose that copy. The first start builds the game on your computer from that disc. Later starts play it.

Without the launcher, start `ISSPro98Recomp` and choose the disc in its own launcher, or:

```sh
./ISSPro98Recomp --disc "/path/to/International Superstar Soccer Pro '98 (Europe) (En,Fr,De,Es).cue"
```

`--disc=path` as a single argument does not work.

Saves and settings stay next to the program, except under RecompLauncher, which keeps them in its data folder. The usual folder is `recompdata` beside the install.

## Build

The Linux, Steam Deck, and macOS builds do not take a disc. Do not commit a dump or the generated C. On Linux x86_64, Linux ARM64, and Steam Deck, the AppImage opens the installer and builds the game from your own cue. On macOS, the first start does that.

```sh
git submodule update --init --recursive
./build-macos.sh
```

GitHub CI is `.github/workflows/steamdeck.yml`, `.github/workflows/linux-arm64.yml`, and `.github/workflows/macos.yml`: they check the repository and build the packages, and they never need a disc. The Linux and Steam Deck package is `ISSPro98Recomp-v<version>-steamdeck-x86_64.AppImage`. Linux ARM64, including Ubuntu on an Apple Silicon Mac, uses `ISSPro98Recomp-v<version>-linux-arm64.AppImage`. Open the file that matches the machine. The first start uses the Python and tcc inside the package. The x86_64 package installs nothing on SteamOS. The macOS release is the disk image. See [docs/RELEASING.md](docs/RELEASING.md) and [docs/BUILDING.md](docs/BUILDING.md).

`patches/recomplauncher-data-paths.patch` is applied on configure when it is missing. Only when `RECOMPLAUNCHER_DATA` is set, settings, saves, mods, caches, and logs are written there. A start without that variable keeps the usual folders next to the program.
