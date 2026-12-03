# PyInstaller recipe for the installed game. Build with `python installer/build.py` (it runs `nuxt generate` first).
#
# What goes in: the Python runtime, the game code (twenty/, api/, meter.py), the built page (frontend/.output/public -> web/)
# and the icon. What never goes in: .env, settings.json, databases, tests, reports/, report.py.
import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).parent
WEB = ROOT / "frontend" / ".output" / "public"
ASSETS = Path(SPECPATH) / "assets"
VERSION = os.environ.get("TWENNY_VERSION", "0.0.0")

if not (WEB / "index.html").exists():
    raise SystemExit("The page is not built. Run: cd frontend && npx nuxt generate")

hidden = (
    collect_submodules("api", filter=lambda name: ".tests" not in name)
    + collect_submodules("twenty")
    + collect_submodules("uvicorn")
    + collect_submodules("langgraph.checkpoint.sqlite")
    + ["meter", "tiktoken_ext.openai_public", "tiktoken_ext"]
)
datas = [(str(WEB), "web"), (str(ASSETS / "icon.png"), "assets")]
datas += collect_data_files("tzdata") + collect_data_files("certifi") + collect_data_files("email_validator")

excluded = [
    "pytest", "_pytest", "tkinter.test", "IPython", "matplotlib", "numpy.tests",
    "psycopg", "psycopg_pool", "psycopg_binary", "langgraph.checkpoint.postgres",  # the installed game uses SQLite only
]

a = Analysis(
    [str(Path(SPECPATH) / "launcher.py")],
    pathex=[str(ROOT)],
    datas=datas,
    hiddenimports=hidden,
    excludes=excluded,
    noarchive=False,
)
pyz = PYZ(a.pure)

icon = str(ASSETS / ("icon.ico" if sys.platform == "win32" else "icon.icns"))
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Twenny",
    console=False,  # the launcher shows its own small window
    icon=icon,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Twenny", upx=False)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="Twenny.app",
        icon=str(ASSETS / "icon.icns"),
        bundle_identifier="io.github.twenny.game",
        version=VERSION,
        info_plist={
            "CFBundleDisplayName": "Twenny",
            "CFBundleShortVersionString": VERSION,
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "11.0",
        },
    )
