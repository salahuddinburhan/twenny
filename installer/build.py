"""Build the player installer for THIS operating system (PyInstaller cannot cross-compile).

    python installer/build.py                 # page + bundle + installer
    python installer/build.py --skip-web      # reuse frontend/.output/public
    python installer/build.py --version 1.2.0

Output in dist/:
    Windows  Twenny-<version>-Windows-Setup.exe   (needs Inno Setup 6: ISCC.exe)
    Linux    Twenny-<version>-x86_64.AppImage     (needs appimagetool; set APPIMAGETOOL or put it on PATH)
    macOS    Twenny-<version>-macOS-<arch>.dmg    (uses hdiutil, built into macOS)

Needs Node.js (for the page) and `pip install -r requirements.txt -r installer/requirements-build.txt`.
"""
from __future__ import annotations

import argparse
import os
import platform
import shutil
import stat
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FRONTEND = ROOT / "frontend"
BUILD = ROOT / "build"
DIST = ROOT / "dist"
WINDOWS = sys.platform == "win32"


def run(cmd: list[str], cwd: Path = ROOT, env: dict | None = None) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True, shell=WINDOWS and cmd[0] in ("npm", "npx"), env=env)


def build_web() -> None:
    if not (FRONTEND / "node_modules").exists():
        run(["npm", "ci"], cwd=FRONTEND)
    run(["npx", "nuxt", "generate"], cwd=FRONTEND)


def build_bundle(version: str) -> Path:
    env = {**os.environ, "TWENNY_VERSION": version}
    run([sys.executable, "-m", "PyInstaller", str(HERE / "twenny.spec"), "--noconfirm", "--clean",
         "--distpath", str(BUILD / "pyinstaller"), "--workpath", str(BUILD / "work")], env=env)
    out = BUILD / "pyinstaller"
    _check_no_secrets(out)
    return out


def _check_no_secrets(folder: Path) -> None:
    """The installer must never carry a key, a .env, a settings file or a database."""
    bad = [p for p in folder.rglob("*") if p.name in (".env", "settings.json") or p.suffix in (".db", ".sqlite")]
    if bad:
        raise SystemExit(f"Refusing to package private files: {bad}")


def package_windows(bundle: Path, version: str) -> Path:
    iscc = shutil.which("iscc") or shutil.which("ISCC")
    for guess in (r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe", r"C:\Program Files\Inno Setup 6\ISCC.exe"):
        if not iscc and Path(guess).exists():
            iscc = guess
    if not iscc:
        raise SystemExit("Inno Setup 6 is needed (https://jrsoftware.org/isinfo.php, or: choco install innosetup).")
    DIST.mkdir(exist_ok=True)
    run([iscc, f"/DAppVersion={version}", f"/DSourceDir={bundle / 'Twenny'}", f"/DOutputDir={DIST}",
         f"/DIconFile={HERE / 'assets' / 'icon.ico'}", str(HERE / "windows" / "twenny.iss")])
    return DIST / f"Twenny-{version}-Windows-Setup.exe"


def package_linux(bundle: Path, version: str) -> Path:
    appdir = BUILD / "Twenny.AppDir"
    shutil.rmtree(appdir, ignore_errors=True)
    (appdir / "usr" / "lib").mkdir(parents=True)
    shutil.copytree(bundle / "Twenny", appdir / "usr" / "lib" / "twenny")
    shutil.copy(HERE / "linux" / "AppRun", appdir / "AppRun")
    (appdir / "AppRun").chmod((appdir / "AppRun").stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    shutil.copy(HERE / "linux" / "twenny.desktop", appdir / "twenny.desktop")
    shutil.copy(HERE / "assets" / "icon.png", appdir / "twenny.png")
    tool = os.environ.get("APPIMAGETOOL") or shutil.which("appimagetool")
    if not tool:
        raise SystemExit("appimagetool is needed: https://github.com/AppImage/appimagetool/releases (set APPIMAGETOOL=path).")
    DIST.mkdir(exist_ok=True)
    out = DIST / f"Twenny-{version}-x86_64.AppImage"
    run([tool, str(appdir), str(out)], env={**os.environ, "ARCH": "x86_64", "APPIMAGE_EXTRACT_AND_RUN": "1"})
    return out


def package_macos(bundle: Path, version: str) -> Path:
    stage = BUILD / "dmg"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    run(["ditto", str(bundle / "Twenny.app"), str(stage / "Twenny.app")])
    (stage / "Applications").symlink_to("/Applications")
    DIST.mkdir(exist_ok=True)
    arch = "arm64" if platform.machine() == "arm64" else "x86_64"
    out = DIST / f"Twenny-{version}-macOS-{arch}.dmg"
    out.unlink(missing_ok=True)
    run(["hdiutil", "create", "-volname", "Twenny", "-srcfolder", str(stage), "-ov", "-format", "UDZO", str(out)])
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", default=os.environ.get("TWENNY_VERSION", "0.1.0"))
    parser.add_argument("--skip-web", action="store_true", help="reuse the page already in frontend/.output/public")
    parser.add_argument("--bundle-only", action="store_true", help="stop after PyInstaller (no installer file)")
    args = parser.parse_args()
    version = args.version.removeprefix("v")

    if not args.skip_web:
        build_web()
    bundle = build_bundle(version)
    if args.bundle_only:
        print("Bundle ready in", bundle)
        return
    if WINDOWS:
        out = package_windows(bundle, version)
    elif sys.platform == "darwin":
        out = package_macos(bundle, version)
    else:
        out = package_linux(bundle, version)
    print("\nInstaller ready:", out)


if __name__ == "__main__":
    main()
