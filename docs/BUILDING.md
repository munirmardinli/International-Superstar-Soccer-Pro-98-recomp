# Building from source

The build does not take a disc. The repository does not contain the game, and the build does not put a disc into Git.

The player build is the Linux x86-64 player kit and the macOS player kit. Build Linux with Docker, and macOS on a Mac, from the scripts in the project root.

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

Python 3.11 or newer, CMake 3.20 or newer, Ninja, and a C/C++ compiler. The Linux image uses Ubuntu 24.04, because the build scripts need `tomllib`.

**Linux, Debian or Ubuntu**

```sh
sudo apt install build-essential cmake ninja-build python3 pkg-config
```

More packages may be required if SDL3 is not already on the system. PSXRecomp downloads a pinned SDL3 when the system does not provide a suitable one. Details are in `psxrecomp/docs/BUILDING.md`.

**Linux, in Docker**

Docker builds the Linux x86-64 player kit. The image contains the compiler only. No disc is mounted.

```sh
./build-docker.sh
```

The script writes the Linux archives into `dist/`. Add `--publish` to upload the archives already in `dist/` to the GitHub release.

**macOS**

On a Mac, with CMake, Ninja, and the Xcode command-line tools:

```sh
./build-macos.sh
```

The script writes the macOS zip into `dist/`. No disc is used.

## Build

From the project root, on Linux or in Docker:

```sh
./build-docker.sh
```

On a Mac:

```sh
./build-macos.sh
```

Inside the Linux image, that command:

1. Builds the Linux translator.
2. Packs the translator, the compiler pack, and the sources into the AppImage.
3. Checks that the package asks for the player's cue and contains no disc.

The package does not open a `.cue`, `.bin`, CHD, or ISO. The first start builds the game from the player's own copy.

The first package run takes a while, because it downloads the compiler pack. Later runs are shorter if `build/player-kit/` stays in place.

`title.toml` sets `bios_stems = ["OpenBIOS"]`. The player kit uses OpenBIOS. A retail BIOS is not required and is never packaged.

Only if you want to compile the retail path yourself do you need your own `SCPH-1001`. That is a developer step, not part of the release.

That developer path is not the player release. The player build stays `./build-docker.sh`.

## Start after the build

```sh
./dist/ISSPro98Recomp-v0.1.0-linux-x86_64.AppImage --disc "International Superstar Soccer Pro 98/International Superstar Soccer Pro '98 (Europe) (En,Fr,De,Es).cue"
```

The first start builds the game from that cue. Later starts play it.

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
