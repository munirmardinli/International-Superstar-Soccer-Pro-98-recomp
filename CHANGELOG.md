# Changelog

## 0.1.1

- Linux and Steam Deck keep OpenBIOS beside the executable when the game is started from the AppImage. The first start no longer looks for `bios/openbios.bin` next to the AppImage file.
- The game module compiled with tcc records a non-executable stack. TinyCC 0.9.27 leaves that header out, and current Linux then refuses to load the module.
- The Linux and Steam Deck install translates the disc with the translators already in the package. It does not rebuild them, including on a computer that already has cmake.
- The repository records the `psxrecomp` and `recomp-ui` submodules at the commits in `framework_pins.txt`.
- The Linux clang install finds zlib in the compiler pack. The OpenBIOS configure no longer needs zlib headers on the computer.
- Linux ARM64 has its own AppImage, `ISSPro98Recomp-v0.1.1-linux-arm64.AppImage`. The Steam Deck file stays `steamdeck-x86_64`. An x86_64 AppImage does not run on ARM64.
- Linux ARM64 patches the bundled TinyCC so it can link the game module as a shared library. TinyCC 0.9.27 leaves that unfinished on aarch64, and the package self-test stopped at that link.
- The Linux game module binds the memory and cycle symbols the generated code uses, including `psx_write_word`. The first start no longer stops because the loader cannot find that symbol.
- On Linux ARM64, a failed module install reports that failure. It does not continue with the x86 clang build.
- A new Linux package replaces the previously compiled game module, so the installer prepares it again for the new executable.

## 0.1.0

- First recompilation of International Superstar Soccer Pro '98 (SLES-01218).
- RecompLauncher support. Under the launcher, saves and settings are kept in `recompdata` instead of beside the program.
- Original window and desktop icon. The artwork does not use official cover art or league marks.
- English handbook in `docs/` for playing, building from a legal dump, packaging, and continuing the port.
- The Linux and Steam Deck release is `ISSPro98Recomp-v0.1.0-steamdeck-x86_64.AppImage`. Open it. The first start copies the files to `~/iss-pro-98` and opens the installer. The package already contains the executable, Python, and tcc. The compiler pack stays out of the download, so the AppImage stays under 150 MB. The installer asks for the player's disc, translates it, and compiles only the game module. It installs no packages and asks for no password.
- After that install, play from the applications menu, with `~/iss-pro-98/jogar.sh`, or by opening the AppImage again.
- GitHub CI is `.github/workflows/steamdeck.yml` and `.github/workflows/macos.yml`. They check the repository and build the packages. They do not need a disc. The Steam Deck workflow builds the translator with the compiler pack and does not install system packages. After both succeed, `.github/workflows/release.yml` publishes the archives.
- `recomplauncher.json` names the GitHub repository `munirmardinli/iss-pro-98-recomp`.
- The GitHub release is the AppImage and `ISSPro98Recomp-v0.1.0-macos-arm64.dmg`. GitHub packs the AppImage. `./build-macos.sh` packs the disk image. Neither build uses a disc.
- On macOS the first start uses Apple Clang. The Mac compiler pack has CMake, Ninja, and Python, and no compiler of its own. The macOS first start is unchanged.
