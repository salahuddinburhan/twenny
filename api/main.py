import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from api import models  # noqa: F401  (registers tables on Base.metadata)
from api.config import DEV_JWT_SECRET, get_settings
from api.db import create_schema, ping
from api.engine import GameEngine
from api.routers import auth, games, leaderboard, setup, stats, users

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.game_engine = None
    if settings.jwt_secret == DEV_JWT_SECRET:
        log.warning("JWT_SECRET is not set: using an insecure dev secret. Add JWT_SECRET to .env.")
    if ping():
        create_schema()  # create_all + small column additions (no Alembic in this project)
        try:
            app.state.game_engine = GameEngine(settings.checkpoint_url)
        except Exception:
            log.exception("Could not start the game engine (LangGraph checkpointer).")
    else:
        log.error("The database is not reachable. With PostgreSQL, start it with: docker compose up -d")
    yield
    if app.state.game_engine is not None:
        app.state.game_engine.close()


def _web_dir() -> Path | None:
    """The built page (nuxt generate). Served by this server in the installed game."""
    override = os.environ.get("TWENNY_WEB_DIR", "").strip()
    if override:
        return Path(override)
    bundle = getattr(sys, "_MEIPASS", None)  # PyInstaller
    return Path(bundle) / "web" if bundle else None


WEB = _web_dir()
SERVES_PAGE = WEB is not None and (WEB / "index.html").exists()

# The installed game (one server for page + API) exposes only the game's own routes: no /docs or /openapi.json.
app = FastAPI(
    title="Twenny API",
    lifespan=lifespan,
    docs_url=None if SERVES_PAGE else "/docs",
    redoc_url=None,
    openapi_url=None if SERVES_PAGE else "/openapi.json",
)

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


@app.middleware("http")
async def local_guard(request: Request, call_next):
    """The game only runs on this computer.

    - Host header must be one of ALLOWED_HOSTS (localhost, 127.0.0.1): blocks DNS-rebinding tricks.
    - Writes must come from the game's own page: a browser sends an Origin header, and it must be
      a local address too, so another website can't post to the game on the player's behalf.
    """
    hosts = get_settings().hosts
    host = (request.headers.get("host") or "").rsplit(":", 1)[0].strip("[]").lower()
    if host and host not in hosts:
        return JSONResponse({"detail": "This game only answers on this computer."}, status_code=403)
    origin = request.headers.get("origin")
    if request.method in WRITE_METHODS and request.url.path.startswith("/api/") and origin:
        if (urlsplit(origin).hostname or "").lower() not in hosts:
            return JSONResponse({"detail": "Requests must come from the game's own page."}, status_code=403)
    return await call_next(request)


app.include_router(setup.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(games.router)
app.include_router(leaderboard.router)
app.include_router(stats.router)


@app.get("/api/health")
def health():
    ok = ping()
    return JSONResponse(
        {"status": "ok" if ok else "degraded", "database": "up" if ok else "down"},
        status_code=200 if ok else 503,
    )


if SERVES_PAGE:
    app.mount("/_nuxt", StaticFiles(directory=WEB / "_nuxt"), name="nuxt-assets")

    @app.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
    def api_not_found(rest: str):
        return JSONResponse({"detail": "Not found."}, status_code=404)

    @app.get("/{path:path}", include_in_schema=False)
    def page(path: str):
        """Files from the build, otherwise the single-page app shell (client-side routes)."""
        target = (WEB / path).resolve()
        if path and target.is_file() and WEB.resolve() in target.parents:
            return FileResponse(target)
        shell = WEB / "200.html" if (WEB / "200.html").exists() else WEB / "index.html"
        return FileResponse(shell, headers={"Cache-Control": "no-cache"})
