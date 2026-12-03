# installer/

Everything that turns the source into a one-click player installer.

| File | What it does |
|---|---|
| `launcher.py` | The program behind the shortcut. Picks a port on `127.0.0.1` (8401, or a free one), starts the server, opens the browser, shows a small window. Closing the window stops the game. A second launch just reopens the browser. |
| `twenny.spec` | PyInstaller recipe: Python runtime + `twenty/` + `api/` + `meter.py` + the built page (`web/`). Never includes `.env`, settings, databases, tests or `report.py`. |
| `build.py` | One command per OS: `nuxt generate`, PyInstaller, then the installer file. |
| `windows/twenny.iss` | Inno Setup script. Per-user install (no admin), Start menu + optional desktop shortcut. The uninstaller asks **"Also remove my data?"** (default **No**). |
| `linux/AppRun`, `linux/twenny.desktop` | AppImage entry point and menu entry. |
| `make_icons.py`, `assets/` | Draws the app icon (`icon.png`, `.ico`, `.icns`). |
| `requirements-build.txt` | PyInstaller and Pillow (build machines only). |

## Build by hand

Build each installer **on its own operating system** (PyInstaller does not cross-compile).

```bash
pip install -r requirements.txt -r installer/requirements-build.txt
python installer/build.py --version 1.0.0
```

| OS | Extra tool | Output in `dist/` |
|---|---|---|
| Windows 10/11 | [Inno Setup 6](https://jrsoftware.org/isinfo.php) (`choco install innosetup`) | `Twenny-1.0.0-Windows-Setup.exe` |
| Ubuntu 22.04+ | [appimagetool](https://github.com/AppImage/appimagetool/releases) (`APPIMAGETOOL=/path/to/appimagetool`), `python3-tk` | `Twenny-1.0.0-x86_64.AppImage` |
| macOS 11+ | none (`hdiutil` is built in) | `Twenny-1.0.0-macOS-arm64.dmg` (or `-x86_64`) |

Options: `--skip-web` reuses `frontend/.output/public`; `--bundle-only` stops after PyInstaller
(`build/pyinstaller/`), handy for a quick test:

```bash
TWENNY_DATA_DIR=/tmp/twenny-test build/pyinstaller/Twenny/Twenny          # Linux
TWENNY_DATA_DIR=/tmp/twenny-test build/pyinstaller/Twenny.app/Contents/MacOS/Twenny   # macOS
```

## Build on GitHub

`.github/workflows/release.yml` runs when a tag starting with `v` is pushed:

```bash
git tag v1.0.0
git push origin v1.0.0
```

It builds on Windows, Ubuntu 22.04, macOS (Apple silicon) and macOS (Intel), then attaches the four files to the
GitHub Release for that tag. "Run workflow" on the Actions tab does a test build without a release.

The installers are not code-signed: Windows shows "Windows protected your PC" (More info, then Run anyway) and macOS
asks you to confirm in System Settings (see the player README).
