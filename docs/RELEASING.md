# Releasing

A release is a version tag plus the Linux AppImage and the macOS zip on the GitHub release. RecompLauncher installs from that GitHub release. A green Actions run that uploads nothing is not a release.

The player build does not take a disc. A disc is not stored in Git, not uploaded as an Actions artifact, and not attached to the release.

## Version

1. Set `VERSION` to the new version, for example `0.1.1`.
2. Add a `## 0.1.1` section to `CHANGELOG.md`.
3. The tag is `v` plus that version: `v0.1.1`.

`packaging/package_release.py` writes the version into `START_HERE.txt`. You do not edit that file by hand for a version bump.

A tag with a suffix, such as `v0.2.0-rc.1`, is published as a GitHub pre-release.

## Linux release

```sh
./build-docker.sh
```

That command packs the Linux player kit in Docker, writes `dist/ISSPro98Recomp-v<version>-linux-x86_64.AppImage` and the matching `.sha256`, and checks the archive with `tools/check_package.py`. The kit contains no disc and no compiled game.

## macOS release

```sh
./build-macos.sh
```

That command packs the macOS player kit on a Mac, writes `dist/ISSPro98Recomp-v<version>-macos-arm64.zip` on Apple Silicon and the matching `.sha256`, and checks the archive. The kit contains no disc and no compiled game.

To publish, the repository needs a remote and `gh` signed in:

```sh
./build-docker.sh --publish
```

`--publish` creates the GitHub release `v<version>` or updates that release. It uploads the Linux AppImage and its `.sha256`.

`python3 tools/release.py --publish-only` does not rebuild. It checks the AppImage already in `dist/` and creates or updates the GitHub release `v<version>`.

## GitHub CI

`.github/workflows/linux.yml` and `.github/workflows/macos.yml` run on pushes to `main`, on tags `v*`, on pull requests, and on manual dispatch.

They check the repository: `CHANGELOG.md` must have the `VERSION`, no dump may be tracked, and `recomplauncher.json` must pass the schema. Then they build the player kit. That kit contains the translator, the compiler pack, and the sources. It contains no disc and no compiled game.

When both of those runs succeed for the same commit on `main` or on a tag, `.github/workflows/release.yml` publishes `v<version>`. The release gets the Linux AppImage, the macOS zip, the macOS disk image, and a `.sha256` file for each archive. A pull request does not publish. You can also start Release yourself and pass the tag.

The workflows do not look for a disc and do not download one. The first start reads the player's own cue and builds the game on that computer.

Do not put a disc in the repository, in a secret file, or in the release.

## What the release must contain

- the Linux AppImage, named with the version and `linux-x86_64`
- the macOS zip, named with the version and `macos-arm64` or `macos-x86_64`
- a `.sha256` file for each archive
- `recomplauncher.json` in the package
- no disc, no boot executable from the disc, no retail BIOS, no saves
