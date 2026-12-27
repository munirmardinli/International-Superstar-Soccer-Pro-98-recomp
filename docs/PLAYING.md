# Playing

This program is a native recompilation of **International Superstar Soccer Pro '98**, Europe, serial **SLES-01218**. It does not include the game. You need your own copy.

## What you need

- Your own disc, or your own image of this Europe release.
- A Steam Deck release, or a build you made yourself. See [Building](BUILDING.md).
- No retail BIOS. OpenBIOS is included.

Other regions and later games are not this title. The launcher checks the id `SLES-01218` and the boot file `SLES_012.18`.

## Which image

The disc has three tracks: one data track and two audio tracks.

| Format | What you select |
| --- | --- |
| BIN/CUE | The `.cue` file. Every `.bin` track must sit beside it, with the same file names as in the cue. |
| CHD | The `.chd` file of the whole image. |
| ISO | The `.iso` file. An ISO often has no CD audio tracks. For the disc music, BIN/CUE or a complete CHD is the safe choice. |
| BIN, IMG, CAR | A single file, if that is how your image is stored. For a multi-track dump, pick the cue. |

The verified Redump data track, Track 1, has these values:

- Size: `392798112`
- CRC32: `bc17731f`
- MD5: `23b144b5c5a5b2c8f83646aa18b513d1`
- SHA-1: `9948c5d70ab0ab7f4806c65116bdcfe07af4a925`

A different dump may or may not boot. For further work, start with this exact Europe release.

`--disc=path` does not work. The option and the path are two arguments: `--disc`, then the path. `--game` points at `game.toml`, not at the disc.

## Linux and Steam Deck

Pick the AppImage for the machine. `<version>` is the number in `VERSION`. GitHub builds both files without a disc. Each package already contains the executable, Python, and tcc.

| Machine | File |
| --- | --- |
| Linux x86_64 and Steam Deck | `ISSPro98Recomp-v<version>-steamdeck-x86_64.AppImage` |
| Linux ARM64, including Ubuntu on an Apple Silicon Mac | `ISSPro98Recomp-v<version>-linux-arm64.AppImage` |

The other architecture stops with `Exec format error`.

1. Make the AppImage executable and open it:

```sh
chmod +x ISSPro98Recomp-v<version>-linux-arm64.AppImage
./ISSPro98Recomp-v<version>-linux-arm64.AppImage
```

On x86_64 and Steam Deck, use the `steamdeck-x86_64` file in the same two commands.

2. The first start copies the files to `~/iss-pro-98` and opens the installer.
3. Choose the `.cue`, the `.bin`, the `.zip`, or the folder that holds the `.cue` and the `.bin`. The installer copies the game into the package `disc` folder. Your original file is not changed.
4. The install translates the disc and compiles only the game module with the bundled tcc. It needs no internet connection, installs no packages, and asks for no password. SteamOS already has `kdialog`.
5. Play from the applications menu, under **International Superstar Soccer Pro '98**, or open the AppImage again.

You can also pass the cue to the setup script:

```sh
bash ~/iss-pro-98/setup.sh --disc "/path/to/your.cue"
```

## macOS

The macOS release is `ISSPro98Recomp-v<version>-macos-arm64.dmg` on Apple Silicon. `<version>` is the number in `VERSION`. Open the disk image, then open `ISSPro98Recomp.app`. The first start asks for your cue and builds the game from it. That build uses Apple Clang from the Xcode Command Line Tools.

```sh
version="$(python3 tools/version.py)"
open "ISSPro98Recomp-v${version}-macos-arm64.dmg"
```

## RecompLauncher

[RecompLauncher](https://recomplauncher.com) installs the release and asks for your disc. The first start builds the game on this computer. Later starts play it, without the game's own launcher.

The manifest label asks for the `.cue` when you use BIN/CUE. CHD and ISO are accepted as well. Details: [RecompLauncher](RECOMPLAUNCHER.md).

## Controls

The default is a digital PlayStation controller. A gamepad is the normal way to play.

Keyboard, player 1, until you rebind:

| PlayStation | Key |
| --- | --- |
| D-pad | Arrow keys |
| Cross | X |
| Circle | S |
| Triangle | A |
| Square | Z |
| L1 / R1 | Q / W |
| L2 / R2 | E / R |
| Start | Return |
| Select | Right Shift |

A fresh profile gives player 2 the same keys as player 1. For two people, use a second gamepad, or separate the bindings on the launcher Controls page.

F3 toggles analog mode when the game allows it. This title defaults to digital.

## Saves

Memory cards live in the `saves` folder.

| Start | Where settings and saves live |
| --- | --- |
| Directly, beside the program | Beside the executable. |
| Through RecompLauncher | In the data folder the launcher sets. The usual folder is `recompdata` beside the install. |

Keep those folders when you update the program. A new release does not replace them unless you delete the saves and `settings.toml`.

Settings live in `settings.toml`. A fresh profile starts with OpenGL, 4:3, and internal resolution 4x. 1x is the console picture. Higher steps depend on the graphics card.

## What this release does not contain

- no disc, and no `.bin`, `.cue`, `.iso`, or `.chd`
- no extracted `SLES_012.18`
- no retail BIOS `SCPH1001.BIN`
