# Icon

The icon is original artwork: a ball, a gold rim, and the year 98 on a green pitch field. It uses no Konami mark, no league mark, no club crest, and not the official cover.

## Files

| File | Use |
| --- | --- |
| `assets/icon-1024.png` | Master |
| `assets/icon.png` | Preview, 512 pixels |
| `assets/psxrecomp.png` | Window icon. The runtime looks for exactly this name under `assets/` beside the program. |
| `assets/psxrecomp.ico` | Program icon. `title.toml` points `icon` at this file. |
| `assets/ISSPro98Recomp.png` | Linux desktop file and AppImage |

`title.toml` also sets `cover` to `assets/psxrecomp.png`, so the game's launcher shows the same image.

## Regenerate

```sh
python3 tools/make_icon.py
```

Then build again with `./build-docker.sh`, so the Linux package picks up `assets/psxrecomp.png`.

The generated image files belong in the repository. The disc does not.

The runtime loads only `assets/psxrecomp.png`.

## Check

- The built folder contains `assets/psxrecomp.png`, and that file is the ball icon, not the framework icon.
- The AppImage contains `ISSPro98Recomp.png`.
- A release still contains no disc.
