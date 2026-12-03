"""Twenny launcher: the program behind the desktop shortcut.

1. Picks a port on 127.0.0.1 (8401 if free, otherwise any free one).
2. Starts the game server (FastAPI + the built page) inside this process.
3. Opens the player's browser at it.
4. Shows a small window: "Open the game" / "Quit". Closing the window stops the game.

If the game is already running, a second launch just opens the browser at the running copy.
Run from source for testing:  python installer/launcher.py   (after `nuxt generate`)
"""
from __future__ import annotations

import json
import logging
import logging.handlers
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

PREFERRED_PORT = 8401
HERE = Path(__file__).resolve().parent
FROZEN = getattr(sys, "frozen", False)
BUNDLE = Path(getattr(sys, "_MEIPASS", HERE.parent))


def _prepare_environment() -> None:
    """Settings the installed game needs before the API module is imported."""
    if FROZEN:
        os.environ.setdefault("TWENNY_WEB_DIR", str(BUNDLE / "web"))
    else:  # running from source: use the page from `nuxt generate`
        sys.path.insert(0, str(HERE.parent))
        os.environ.setdefault("TWENNY_WEB_DIR", str(HERE.parent / "frontend" / ".output" / "public"))
    os.environ.setdefault("ALLOWED_HOSTS", "localhost,127.0.0.1")
    os.environ.setdefault("COOKIE_SECURE", "false")


def _data_dir() -> Path:
    from api.userconfig import data_dir
    return data_dir()


def _setup_logging(folder: Path) -> Path:
    """A rotating log file in the data folder. Keys and passwords are never logged."""
    log_file = folder / "twenny.log"
    handler = logging.handlers.RotatingFileHandler(log_file, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logging.getLogger(name).handlers = [handler]
        logging.getLogger(name).propagate = False
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    # A windowed app on Windows has no console: give print() somewhere to go.
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
    return log_file


def _port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def _pick_port() -> int:
    if _port_free(PREFERRED_PORT):
        return PREFERRED_PORT
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _healthy(url: str, timeout: float = 1.5) -> bool:
    try:
        with urllib.request.urlopen(f"{url}/api/health", timeout=timeout) as r:
            return json.load(r).get("status") in ("ok", "degraded")
    except Exception:
        return False


def _open_browser(url: str) -> None:
    # PyInstaller changes LD_LIBRARY_PATH for itself; the browser must get the system's own value back.
    if FROZEN and sys.platform.startswith("linux"):
        original = os.environ.get("LD_LIBRARY_PATH_ORIG")
        if original is not None:
            os.environ["LD_LIBRARY_PATH"] = original
        else:
            os.environ.pop("LD_LIBRARY_PATH", None)
    webbrowser.open(url)


class Game:
    def __init__(self, port: int):
        import uvicorn

        from api.main import app

        self.url = f"http://127.0.0.1:{port}"
        config = uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None, access_log=False)
        self.server = uvicorn.Server(config)
        self.thread = threading.Thread(target=self.server.run, name="twenny-server", daemon=True)

    def start(self) -> bool:
        self.thread.start()
        deadline = time.time() + 60
        while time.time() < deadline:
            if _healthy(self.url, 1):
                return True
            if not self.thread.is_alive():
                return False
            time.sleep(0.25)
        return False

    def stop(self) -> None:
        self.server.should_exit = True
        self.thread.join(timeout=10)


def _window(game: Game, log_file: Path) -> None:
    """A small control window. Falls back to the console when there is no display toolkit."""
    try:
        import tkinter as tk
    except Exception:
        _console(game)
        return
    try:
        root = tk.Tk()
    except Exception:  # no display (for example over SSH)
        _console(game)
        return

    cream, ink, orange = "#FFF3DC", "#2B1B17", "#E8702A"
    root.title("Twenny")
    root.configure(bg=cream, padx=24, pady=18)
    root.resizable(False, False)
    icon = BUNDLE / "assets" / "icon.png" if FROZEN else HERE / "assets" / "icon.png"
    if icon.exists():
        try:
            root.iconphoto(True, tk.PhotoImage(file=str(icon)))
        except Exception:
            pass

    tk.Label(root, text="★ TWENNY! ★", font=("Helvetica", 22, "bold"), fg=orange, bg=cream).pack()
    tk.Label(root, text="The game is running in your browser.", font=("Helvetica", 12), fg=ink, bg=cream).pack(pady=(6, 0))
    tk.Label(root, text=game.url, font=("Courier", 12), fg=ink, bg=cream).pack(pady=(2, 10))
    row = tk.Frame(root, bg=cream)
    row.pack()

    def quit_game() -> None:
        root.destroy()

    tk.Button(row, text="Open the game", width=14, command=lambda: _open_browser(game.url)).pack(side="left", padx=4)
    tk.Button(row, text="Quit", width=8, command=quit_game).pack(side="left", padx=4)
    tk.Label(root, text="Closing this window stops the game.", font=("Helvetica", 10), fg="#7a5a40", bg=cream).pack(pady=(10, 0))
    tk.Label(root, text=f"Log: {log_file}", font=("Helvetica", 9), fg="#9c8068", bg=cream).pack()
    root.protocol("WM_DELETE_WINDOW", quit_game)

    def watch() -> None:  # if the server dies, close the window too
        if not game.thread.is_alive():
            root.destroy()
        else:
            root.after(1000, watch)

    root.after(1000, watch)
    root.mainloop()


def _console(game: Game) -> None:
    print(f"Twenny is running at {game.url}  (press Ctrl+C to stop)")
    try:
        while game.thread.is_alive():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass


def _error_box(message: str) -> None:
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Twenny", message)
        root.destroy()
    except Exception:
        print(message, file=sys.stderr)


def main() -> int:
    _prepare_environment()
    folder = _data_dir()
    log_file = _setup_logging(folder)
    log = logging.getLogger("twenny.launcher")

    running_file = folder / "running.json"
    try:  # already open? show it instead of starting a second copy
        previous = json.loads(running_file.read_text(encoding="utf-8")).get("url", "")
        if previous.startswith("http://127.0.0.1:") and _healthy(previous):
            _open_browser(previous)
            return 0
    except (OSError, ValueError):
        pass

    port = _pick_port()
    os.environ["FRONTEND_URL"] = f"http://127.0.0.1:{port}"  # links in password-reset emails
    log.info("Starting Twenny on 127.0.0.1:%s (data folder %s)", port, folder)
    try:
        game = Game(port)
        started = game.start()
    except Exception:
        log.exception("Twenny could not start")
        started = False
    if not started:
        _error_box(f"Twenny could not start.\n\nDetails are in the log file:\n{log_file}")
        return 1
    running_file.write_text(json.dumps({"url": game.url, "pid": os.getpid()}), encoding="utf-8")
    _open_browser(game.url)
    try:
        _window(game, log_file)
    finally:
        log.info("Stopping Twenny")
        game.stop()
        try:
            running_file.unlink()
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
