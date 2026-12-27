# Building from source

The build does not take a disc. The repository does not contain the game, and the build does not put a disc into Git.

The player build is the Linux AppImage and the macOS disk image. GitHub packs the x86_64 AppImage and the ARM64 AppImage. On a Mac, pack the disk image with `./build-macos.sh`.

## Get the source

The project uses two submodules:

- `psxrecomp` — recompiler and runtime
- `recomp-ui` — the game's launcher

Once a remote exists:

```sh
git clone --recurse-submodules <repository-url>
cd iss-pro-98-recomp
git submodule update --init --recursive
```

Without the recursive checkout, `psxrecomp/external/shared-cores` and the launcher are missing. Configure then fails.

This working copy has no remote yet. If you already have the folder, only check the submodules.

## Tools

Python 3.11 or newer. The Linux package brings its own Python and tcc. The player install on SteamOS installs no packages.

**macOS**

On a Mac, with CMake, Ninja, and the Xcode command-line tools:

```sh
./build-macos.sh
```

The script writes the macOS disk image into `dist/`. No disc is used.

## Linux and Steam Deck

`.github/workflows/steamdeck.yml` builds the executable without the game code and packs `dist/ISSPro98Recomp-v<version>-steamdeck-x86_64.AppImage`. That run needs no disc. The package contains the executable, the translator, Python, tcc, and the sources. It does not contain the compiler pack.

The first start copies the files to `~/iss-pro-98` and opens the installer. The player chooses their own copy. The install translates that disc and compiles only the game module. It installs no packages.

The first package run takes a while, because it downloads the compiler pack used to build the executable. Later runs are shorter if `build/player-kit/` stays in place.

## Linux ARM64

`.github/workflows/linux-arm64.yml` builds the same kind of package on `ubuntu-26.04-arm` and packs `dist/ISSPro98Recomp-v<version>-linux-arm64.AppImage`. There is no portable compiler pack for Linux ARM64, so that build uses the compiler on the machine. The finished AppImage still carries Python and tcc. The player install compiles the game module with that tcc and does not download a compiler pack.

On Ubuntu aarch64:

```sh
sudo apt update
sudo apt install -y build-essential cmake ninja-build pkg-config clang python3 \
  zlib1g-dev libgl1-mesa-dev libegl1-mesa-dev libgles2-mesa-dev \
  libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxi-dev \
  libxfixes-dev libxss-dev libxtst-dev libxkbcommon-dev \
  libwayland-dev wayland-protocols libdecor-0-dev \
  libdbus-1-dev libibus-1.0-dev libudev-dev libusb-1.0-0-dev \
  libasound2-dev libpulse-dev libpipewire-0.3-dev \
  libfribidi-dev libthai-dev libdrm-dev libgbm-dev \
  file curl
git submodule update --init --recursive
python3 tools/release.py
```

That writes `dist/ISSPro98Recomp-v<version>-linux-arm64.AppImage`. Then:

```sh
chmod +x dist/ISSPro98Recomp-v<version>-linux-arm64.AppImage
./dist/ISSPro98Recomp-v<version>-linux-arm64.AppImage
```

If the AppImage cannot mount, start it with `APPIMAGE_EXTRACT_AND_RUN=1`. The first start copies the files to `~/iss-pro-98` and opens the installer. Choose your own cue there.

`title.toml` sets `bios_stems = ["OpenBIOS"]`. The player kit uses OpenBIOS. A retail BIOS is not required and is never packaged.

Only if you want to compile the retail path yourself do you need your own `SCPH-1001`. That is a developer step, not part of the release.

## Start after the build

```sh
bash ~/iss-pro-98/setup.sh --disc "International Superstar Soccer Pro 98/International Superstar Soccer Pro '98 (Europe) (En,Fr,De,Es).cue"
~/iss-pro-98/jogar.sh
```

The setup builds the game from that cue. Later starts play it.

The window icon is `assets/psxrecomp.png`. To regenerate it, see [Icon](ICON.md).

## What not to commit

`.gitignore` keeps out, among other things:

- `International Superstar Soccer Pro 98/`, `disc/`, `*.bin`, `*.cue`, `*.iso`, `*.chd`, `*.img`
- `build/`, `saves/`, `dist/`, `recompdata/`
- retail BIOS images
- keystores

Generated C stays on the player's computer after the first start and does not belong in the repository.

`patches/recomplauncher-data-paths.patch` changes the runtime so RecompLauncher can keep its own data folder. `CMakeLists.txt` applies the patch at configure time if the submodule does not already contain it. Do not delete the patch while the submodule still lacks that change.

## Other modes

`title.py build --mode` accepts `quick`, `release`, `debug`, `REFERENCE`, and `qa`. The player kit uses `release` on the first start.

- `release` is the build for a package.
- `quick` is the faster developer build.
- `qa` stops at the first piece that was not translated natively. That is for debugging, not for players.

Then [package](PACKAGING.md).
