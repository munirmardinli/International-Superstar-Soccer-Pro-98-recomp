# Releasing

A release is a version tag plus the x86_64 AppImage, the ARM64 AppImage, and the macOS disk image on the GitHub release. RecompLauncher installs from that GitHub release. A green Actions run that uploads nothing is not a release.

The player build does not take a disc. A disc is not stored in Git, not uploaded as an Actions artifact, and not attached to the release.

## Version

1. Set `VERSION` to the new version. That file is the only place the number is written.
2. Add a `##` section to `CHANGELOG.md` with the same number.
3. The tag is `v` plus `python3 tools/version.py`.

`packaging/package_release.py` writes the version into `START_HERE.txt`. You do not edit that file by hand for a version bump.

A tag with a suffix, such as `v0.2.0-rc.1`, is published as a GitHub pre-release.

## Linux and Steam Deck release

`.github/workflows/steamdeck.yml` builds the executable without the game code and writes `ISSPro98Recomp-v<version>-steamdeck-x86_64.AppImage`. `.github/workflows/linux-arm64.yml` writes `ISSPro98Recomp-v<version>-linux-arm64.AppImage`. Each package contains no disc and no compiled game. The first start copies the files to `~/iss-pro-98` and opens the installer. That install uses the Python and tcc inside the package. The x86_64 install installs no packages on SteamOS.

## macOS release

```sh
./build-macos.sh
```

That command packs the macOS player kit on a Mac and writes `dist/ISSPro98Recomp-v<version>-macos-arm64.dmg` on Apple Silicon. The kit contains no disc and no compiled game.

`python3 tools/release.py --publish-only` does not rebuild. It checks the packages already in `dist/` and creates or updates the GitHub release `v<version>`.

## GitHub CI

`.github/workflows/steamdeck.yml`, `.github/workflows/linux-arm64.yml`, and `.github/workflows/macos.yml` run on pushes to `main`, on tags `v*`, on pull requests, and on manual dispatch.

They check the repository: `CHANGELOG.md` must have the `VERSION`, no dump may be tracked, and `recomplauncher.json` must name `setup.sh` and `jogar.sh`. Then they build the packages. The Linux package contains the executable without game code, the translator, Python, and tcc. The macOS kit contains the translator, the compiler pack, and the sources. Neither contains a disc or compiled game. The Steam Deck workflow installs no system packages for the player.

When those three runs succeed for the same commit on `main` or on a tag, `.github/workflows/release.yml` publishes `v<version>`. The release gets both AppImages and the macOS disk image. A pull request does not publish. You can also start Release yourself and pass the tag.

The workflows do not look for a disc and do not download one. The first start reads the player's own cue and builds the game on that computer.

Do not put a disc in the repository, in a secret file, or in the release.

## What the release must contain

- the AppImage, named with the version and `steamdeck-x86_64`
- the AppImage, named with the version and `linux-arm64`
- the macOS disk image, named with the version and `macos-arm64` or `macos-x86_64`
- `recomplauncher.json` in the package
- no disc, no boot executable from the disc, no retail BIOS, no saves
