# Changelog

## 0.1.0

- First recompilation of International Superstar Soccer Pro '98 (SLES-01218).
- RecompLauncher support. Under the launcher, saves and settings are kept in `recompdata` instead of beside the program.
- Original window and desktop icon. The artwork does not use official cover art or league marks.
- English handbook in `docs/` for playing, building from a legal dump, packaging, and continuing the port.
- The Steam Deck release is `ISSPro98Recomp-v0.1.0-steamdeck-x86_64.AppImage`. The first start asks for the player's cue and builds the game with the compiler pack inside the kit. It installs no packages on SteamOS. The libwebp archive is in the kit, so that build stays offline.
- Opening the Steam Deck AppImage shows the disc chooser and the first build. A start with no window no longer exits with only a terminal message.
- The setup step prints `progress` lines for RecompLauncher.
- The kit already contains the RecompLauncher data paths, and the first start applies them with Python.
- GitHub CI is `.github/workflows/steamdeck.yml` and `.github/workflows/macos.yml`. They check the repository and build the player kit. They do not need a disc. The Steam Deck workflow builds the translator with the compiler pack and does not install system packages. After both succeed, `.github/workflows/release.yml` publishes the archives.
- `recomplauncher.json` names the GitHub repository `munirmardinli/iss-pro-98-recomp`.
- The GitHub release is the Steam Deck AppImage, `ISSPro98Recomp-v0.1.0-macos-arm64.dmg`, and `ISSPro98Recomp-v0.1.0-macos-arm64.zip`, each with a SHA-256 file. GitHub packs the Steam Deck AppImage. `./build-macos.sh` packs the macOS kit. Neither build uses a disc.
- On macOS the first start uses Apple Clang. The Mac compiler pack has CMake, Ninja, and Python, and no compiler of its own.
