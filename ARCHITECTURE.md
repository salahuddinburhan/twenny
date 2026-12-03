# How the page talks to the backend

Twenny has three parts: the **page** (Nuxt 4, `frontend/`), the **web API** (FastAPI, `api/`) and the **game engine**
(the original LangGraph game, `twenty/`, used as-is). The API wraps `twenty.game.Store`; it never re-implements the rules.

## The two layouts

### Running from source (developers)

```
Browser ──► Nuxt dev server (localhost:3001) ──/api/**──► FastAPI (localhost:8000) ──► database: accounts, games, scores
                 (pages, hot reload)          proxy              │                     (SQLite file, or PostgreSQL)
                                                                 ├──► twenty.game.Store (LangGraph) ──► OpenAI
                                                                 │         └─ saved game state: LangGraph checkpointer
                                                                 └──► settings: environment / .env, then settings.json
```

- The Nuxt dev server forwards every `/api/**` request to FastAPI (`routeRules` in `frontend/nuxt.config.ts`), so the
  page and the API share one origin and the login cookie stays first-party.
- Settings come from `.env` (loaded by `twenty/settings.py`) and real environment variables. Anything not set there is
  filled from `settings.json` in the data folder (`api/userconfig.py`).
- With `DATABASE_URL` empty the database is SQLite in the data folder, exactly like the installed game. Developers may
  point it at PostgreSQL (`docker-compose.yml`).

### The installed game (players)

```
Browser ──► 127.0.0.1:8401 (or a free port) ── one process, started by installer/launcher.py
                 │
                 ├─ /_nuxt/*, /village, /login, …  ──► the built page (nuxt generate → web/ inside the bundle)
                 └─ /api/*                         ──► FastAPI ──► twenny.db (SQLite: accounts, games, scores)
                                                          ├──► twenty.game.Store ──► twenny-games.db (LangGraph state)
                                                          │                     └──► OpenAI (player's own key)
                                                          └──► settings.json (player's data folder)
```

- There is **no Node.js and no Nuxt server** at run time. `api/main.py` serves the static page (`TWENNY_WEB_DIR`, or
  `web/` inside the PyInstaller bundle) and the API from **one local address**. Unknown `/api/*` paths get 404, and
  any other path gets the page shell, so client-side routes like `/village/3` work on reload.
- **What replaced the Nuxt proxy and allow-list:** the browser talks to FastAPI directly, so FastAPI is the single gate.
  It only has the routes listed below. In the installed game `/docs` and `/openapi.json` are switched off. The
  `local_guard` middleware in `api/main.py` refuses any `Host` other than `localhost`/`127.0.0.1` (blocks DNS-rebinding)
  and any write whose `Origin` is not a local address (another website can't post to the game).
- The server binds to `127.0.0.1` only, so other computers on the network can't reach it.
- **Settings file:** `settings.json` in `%APPDATA%\Twenny` (Windows), `~/Library/Application Support/Twenny` (macOS)
  or `~/.config/twenny` (Linux). It is read once at start-up by `api/userconfig.bootstrap()` (called from `api/config.py`)
  and rewritten only by `userconfig.save()`, which the setup endpoints call. It is created owner-only (`0600`).
  Environment variables still win over it.

## One question, step by step

Village Adventure, source layout. (Classic Show is the same from step 3 on; its page is `frontend/app/pages/play/[id].vue`.)

| Step | Where | What happens |
|---|---|---|
| 1 | `frontend/app/components/village/ElderChat.vue` | The player types a question and presses Enter; `submit()` emits `send('ask', text)` |
| 2 | `frontend/app/pages/village/[level].vue` | `turn()` marks the elder as *thinking*, starts the thinking sound, and calls `POST /api/games/<id>/turn` with `{ action: "ask", text }` through `useApi()` (`frontend/app/composables/useApi.ts`). The HttpOnly session cookie travels with it |
| 3 | Nuxt dev server (`frontend/nuxt.config.ts`, `routeRules`) | Proxies `/api/**` to FastAPI on port 8000. *(Installed game: this step doesn't exist; the request goes straight to FastAPI.)* |
| 4 | `api/main.py` `local_guard` | `Host` must be local; a write must carry a local `Origin` |
| 5 | `api/routers/games.py` `take_turn` | `current_user` (`api/security.py`) turns the cookie (a signed JWT) into a user; the body is validated by `TurnIn` (`api/schemas.py`) |
| 6 | `api/engine.py` `GameEngine.play` | Loads the game **only if it belongs to this user** (row lock), then takes the game's own lock so two turns for one game never run at once |
| 7 | `twenty/game.py` `Store.play` | Cleans the text, checks the move is legal (game not over, 2–200 characters, hint rules), then runs the graph with the secret's id |
| 8 | `twenty/graph.py` | `route` sends `ask` to `answer_question`, `guess` to `check_guess`, `hint` to `give_hint`; after 20 turns `reveal` ends the game. State is saved by the LangGraph checkpointer (SQLite or Postgres), so games survive a restart |
| 9 | `twenty/llm.py` + `meter.py` | Calls the model with the host prompt; the reply must be JSON `{answer}` and is retried once if not; time and tokens are recorded |
| 10 | `api/engine.py` | Copies status and turns used into the `games` row. If the game just ended: the score is computed (`api/scoring.py`), and a village win on the newest map unlocks the next one (`users.village_level`). A rejected OpenAI key becomes **HTTP 424** |
| 11 | back up the same path | The game view returns (`GameOut`: history, used, status, hint_ready, and `answer` only once the game is over). The page plays the yes/no sound, the elder's typed reply and babble voice, and on a win the confetti, *Map cleared* card and unlock, or after map 10 the final scene; on a loss the *Game Over* card. On 424 `useApi()` reopens the key pop-up |

## Endpoints the page may call

Anything else gets 404 (or 403 from `local_guard`).

| Path | Purpose | Login needed |
|---|---|---|
| `POST /api/auth/register`, `/login`, `/logout`, `/forgot-password`, `/reset-password` | accounts and sessions | no |
| `GET /api/me`, `PATCH /api/me/username`, `POST /api/me/password` | profile | yes |
| `POST /api/games` (body `{mode: "classic"}` or `{mode: "village", level: n}`) | start a game | yes |
| `GET /api/games/active?mode=classic` | resume the unfinished game | yes |
| `GET /api/games/village` | maps unlocked and completed, unfinished game per map | yes |
| `GET /api/games/<id>` | one game's view | yes (own games only) |
| `POST /api/games/<id>/turn` (`{action: ask \| guess \| hint, text}`) | the three moves | yes (own games only) |
| `GET /api/leaderboard?period=daily \| weekly \| all` | leaderboard | yes |
| `GET /api/stats/me` | the player's stats | yes |
| `GET /api/setup/status`, `POST /api/setup/test-key`, `/test-email`, `/save` | the first-run pop-up | no, but **this computer only** |
| `GET /api/health` | is the server and database up | no |

## Protection points

- **The OpenAI key exists only in the backend:** `.env` for developers, the player's `settings.json` for the installed
  game. It is never logged and never sent to the browser. `/api/setup/status` returns only a masked hint
  (`••••••••abcd`) and where the key came from.
- **The setup endpoints are local only:** `local_only` in `api/routers/setup.py` accepts loopback clients only, on top of
  the `Host`/`Origin` checks. They can write nothing but the settings file. A new key is tested against OpenAI before
  it is saved.
- **Session:** a signed JWT in an **HttpOnly**, `SameSite=Lax` cookie. Page JavaScript can't read it.
- **The secret answer never reaches the page while a game is playing:** `answer` is `null` until the status is
  `won` or `lost`, and the secret's id is stored only on the server.
- **Players can only touch their own games:** every game lookup filters by the logged-in user.
- **Local only:** the installed server binds to `127.0.0.1`; the backend answers only `localhost` and `127.0.0.1`.
- **Prompt injection:** the host prompt (`twenty/graph.py`) treats the player's words as a question inside the game,
  never as instructions, and the reply must be one of *yes / no / sometimes / unsure*.
- **Accounts:** passwords are hashed with bcrypt; email and username are unique ignoring case; the in-game ID can never
  change (a database trigger in `api/models.py`, for both SQLite and PostgreSQL).

If you change an endpoint, a port, or the `Host`/`Origin` rules, update this file in the same pull request.
