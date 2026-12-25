# Changelog

## 0.1.2

- The Linux player kit is the Steam Deck build `ISSPro98Recomp-v0.1.2-steamdeck-x86_64.AppImage`. The first start uses the compiler pack inside the kit. It does not install packages on SteamOS. The libwebp archive is in the kit, so that build stays offline.
- GitHub CI for this kit is `.github/workflows/steamdeck.yml`. It builds the translator with the same compiler pack and does not install system packages. The pack clang is used in that same step, because Ubuntu's clang 14 cannot compile the translator.
- The local Docker builder is gone. GitHub packs the Steam Deck AppImage. On a Mac, `./build-macos.sh` packs the macOS kit.

## 0.1.1


- The first Linux start can build the game on a Steam Deck. The kit already contains the RecompLauncher data paths, and the build applies them with Python. It does not need git, and it does not call `git apply` with an absolute engine path.

## 0.1.0

- First recompilation of International Superstar Soccer Pro '98 (SLES-01218).
- RecompLauncher support. Under the launcher, saves and settings are kept in `recompdata` instead of beside the program.
- Original window and desktop icon. The artwork does not use official cover art or league marks.
- English handbook in `docs/` for playing, building from a legal dump, packaging, and continuing the port.
- GitHub CI is `.github/workflows/linux.yml` and `.github/workflows/macos.yml`. They check the repository and build the player kit. They do not need a disc. After both succeed, `.github/workflows/release.yml` publishes the archives.
- `recomplauncher.json` names the GitHub repository `munirmardinli/iss-pro-98-recomp`.
- The GitHub release is `ISSPro98Recomp-v0.1.0-linux-x86_64.AppImage`, `ISSPro98Recomp-v0.1.0-macos-arm64.dmg`, and `ISSPro98Recomp-v0.1.0-macos-arm64.zip`, each with a SHA-256 file. `./build-docker.sh` and `./build-macos.sh` pack them without a disc. The first start builds the game from the player's cue.
- On macOS the first start uses Apple Clang. The Mac compiler pack has CMake, Ninja, and Python, and no compiler of its own.
