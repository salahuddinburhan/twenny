# PLAN — Twenty Questions: Game Show Edition

Build a full-stack web version of the existing Twenty Questions game: a FastAPI + PostgreSQL layer around the existing game engine, and a Nuxt 4 frontend with a **game show** theme.

---

## 0. Hard rules (read first)

1. **Do NOT modify** anything in `twenty/`, `meter.py` or `report.py`. The game rules and logic (20 questions, hint after 10, yes/no/sometimes/unsure answers, guess checking, hint guard, prompts) must stay exactly as they are.
2. All new backend code goes in `api/`, and all frontend code goes in `frontend/`. The API **wraps** the existing `twenty.game.Store`. It never re-implements game logic.
3. Never send the secret to the frontend while a game is still `playing`. Only use what `Store.view()` returns.
4. Work **phase by phase**. Test each phase, then give a short summary before starting the next.
5. **Visual checkpoint (mandatory):** before writing any frontend styling or animations, follow §6 and **stop and wait for the user to choose**. Do not build the visual layer until the user approves a direction.
6. Do not overwrite the existing `.env`. Add new keys to `.env.example`, and tell the user which keys to add.

---

## 1. Existing backend (for reference)

```
Game/
├── .env                 # OPENAI_API_KEY, OPENAI_MODEL, (optional) price keys
├── meter.py             # token/time meter (used by llm.py and report.py)
├── report.py            # cost/latency report: python report.py --runs 1
└── twenty/
    ├── game.py          # Store: create(), play(game_id, turn), view(game_id), state()
    ├── graph.py         # LangGraph: answer_question / check_guess / give_hint / reveal
    ├── llm.py           # OpenAI calls via LangChain, JSON-validated replies
    ├── models.py        # Reply (yes/no/sometimes/unsure), Hint
    ├── rules.py         # SECRETS, MAX_QUESTIONS=20, HINT_AFTER=10, BadMove, clean_line, is_correct
    └── settings.py      # loads Game/.env
```

How the engine works:
- `store.create(secret_id=None) -> game_id` (uuid hex). It picks a random secret and keeps it in `store.secrets[game_id]`.
- `store.play(game_id, {"action": "ask"|"guess"|"hint", "text": "..."}) -> view`. On an invalid move it raises `rules.BadMove`, for example when the game is over, the hint was already used, the hint isn't unlocked yet, or the text is shorter than 2 or longer than 200 characters.
- `view` = `{id, category, history[{who,text}], used, max, status: playing|won|lost, hint_ready, answer (only when finished)}`.
- `Store.__init__` builds the graph with `InMemorySaver`. `store.secrets` and `store.locks` are plain in-memory dicts.

---

## 2. Target structure

```
Game/
├── twenty/ meter.py report.py      # untouched
├── api/
│   ├── main.py          # FastAPI app, routers, startup (DB + checkpointer setup)
│   ├── config.py        # env settings (pydantic-settings)
│   ├── db.py            # SQLAlchemy engine/session (psycopg 3)
│   ├── models.py        # ORM tables
│   ├── schemas.py       # request/response models
│   ├── security.py      # bcrypt hashing, JWT, current-user dependency
│   ├── mailer.py        # Gmail SMTP sender
│   ├── engine.py        # persistent Store wrapper (see §3.3)
│   ├── scoring.py       # score formula
│   ├── routers/ auth.py users.py games.py leaderboard.py stats.py
│   └── tests/           # pytest
├── frontend/            # Nuxt 4 app
├── docker-compose.yml   # PostgreSQL 16
├── requirements-api.txt
├── .env.example
└── README.md            # how to run everything
```

Run the API from the `Game/` root so that `twenty` and `meter` can be imported: `uvicorn api.main:app --reload --port 8000`.

---

## 3. Backend: FastAPI + PostgreSQL

### 3.1 Stack
FastAPI, Uvicorn, SQLAlchemy 2 + psycopg 3, Alembic (or `create_all` with a note), pydantic-settings, passlib[bcrypt] or bcrypt, PyJWT, `langgraph-checkpoint-postgres`, `psycopg-pool`, pytest + httpx.

PostgreSQL runs in Docker (`docker-compose.yml`, image `postgres:16`, with a named volume). The same database holds both the app tables and the LangGraph checkpoint tables.

### 3.2 Database tables
- **users**:
  - `id` (pk)
  - `email` (unique, lowercased)
  - `username` (unique, case-insensitive, 3–20 chars, `[A-Za-z0-9_]`)
  - `in_game_id` (unique, **immutable**)
  - `password_hash`
  - `created_at`
- **password_reset_tokens**: `id`, `user_id`, `token_hash` (SHA-256 of the token; never store the raw token), `expires_at` (30 minutes), `used_at`.
- **games**:
  - `id` (= engine game_id, pk)
  - `user_id`
  - `secret_id`
  - `status` (playing/won/lost)
  - `used`, `hinted`
  - `score` (null until finished)
  - `created_at`, `finished_at`

**In-game ID**: format `TQ-XXXXXX`, using 6 characters from `ABCDEFGHJKLMNPQRSTUVWXYZ23456789` (no 0/O/1/I). Generate it with `secrets`. The unique constraint guarantees no duplicates: on an `IntegrityError`, retry up to 5 times. It is assigned at sign-up and can never be edited.

### 3.3 Persistent game engine (`api/engine.py`), without changing `twenty/`
- At startup, create a `psycopg_pool.ConnectionPool` (with `autocommit=True, prepare_threshold=0, row_factory=dict_row`). Then create `PostgresSaver(pool)` and call `.setup()` once.
- Create one `Store()` and then **replace its graph**: `store.graph = build_graph(postgres_saver)`. This is an attribute swap from outside the class. The class itself is not edited.
- On **create**, call `store.create()`, then insert a `games` row with `secret_id = store.secrets[game_id]`.
- Before any `play` or `view`, if `game_id` is missing from `store.secrets` (for example after a restart), restore `store.secrets[game_id]` from the DB and `store.locks[game_id] = threading.Lock()`.
- Wrap `store.play` in `with store.locks[game_id]:` so the same game can't take two turns at once.
- After each play, update `games.status/used/hinted`. When the status becomes `won` or `lost`, set `finished_at` and `score`, calculated with §3.5.
- Map `rules.BadMove` → HTTP 400 `{detail: message}`. Map a missing game or another user's game → 404.

### 3.4 API endpoints (all under `/api`)
| Method | Path | Notes |
|---|---|---|
| POST | `/auth/register` | email, username, password (min 8). Returns user incl. `in_game_id`. Logs in. |
| POST | `/auth/login` | email + password → sets httpOnly cookie |
| POST | `/auth/logout` | clears cookie |
| POST | `/auth/forgot-password` | always returns the same 200 message (no account enumeration); sends the email if the account exists |
| POST | `/auth/reset-password` | token + new password; single-use, 30-min expiry |
| GET | `/me` | current user |
| PATCH | `/me/username` | unique check |
| POST | `/me/password` | current password + new password |
| POST | `/games` | start a new game → view |
| GET | `/games/active` | latest `playing` game of user (resume) or 404 |
| GET | `/games/{id}` | view (owner only) |
| POST | `/games/{id}/turn` | `{action, text?}` → view + `score` when finished |
| GET | `/leaderboard?period=daily\|weekly\|all&limit=50` | rank, username, in_game_id, total_score, wins, games; plus `me` row |
| GET | `/stats/me` | see §3.6 |

**Auth**: JWT (HS256, 7-day expiry) in an httpOnly, `SameSite=Lax` cookie, with `Secure` turned on in production. Add basic rate limiting on login and forgot-password (an in-memory limit is fine).

**Email**: Gmail SMTP, `smtp.gmail.com:587` with STARTTLS and an App Password. The link is `{FRONTEND_URL}/reset-password?token=...`. Send a simple HTML email in the game show style. If the SMTP settings are missing in dev, log the link to the console and print a warning.

### 3.5 Score (`api/scoring.py`)
```
won:  100 + (20 - used) * 5 - (20 if hinted else 0)
lost: 0
```
`used` is the value from the final view. The engine already counts asks, guesses and the hint.
Leaderboard ranking: total score (desc) → wins (desc) → earliest last-win.

### 3.6 Leaderboard periods and stats
- Use the timezone **Asia/Kuala_Lumpur**. *Daily* means games finished since today's local midnight. *Weekly* means games finished since Monday 00:00 local time. *All* means every game. Only count finished games.
- `/stats/me` returns: games played, wins, losses, win rate, average turns per win, best score, current win streak, best win streak, hint usage rate, the last 10 results, and wins by category.

### 3.7 Backend tests (pytest)
Cover: register/login/logout, duplicate email and username, in-game ID uniqueness and format, the forgot/reset flow (token single-use and expiry), changing username and password, the score formula, leaderboard periods, and stats. **Mock the LLM** in game tests by patching `twenty.llm.ask` from the test only, so the tests don't need OpenAI. Also include one test showing that game state survives a fresh `Store` instance (the restart scenario).

---

## 4. Frontend: Nuxt 4

### 4.1 Stack
- Nuxt 4 (`app/` directory structure)
- **Nuxt UI v4** for forms, tables, tabs, modals and toasts
- **Inspira UI** for animated effects, copying only the components you need
- `canvas-confetti`
- TypeScript, Pinia (optional; `useState` is fine)

Proxy `/api/**` to FastAPI (`routeRules: { '/api/**': { proxy: 'http://localhost:8000/api/**' } }`), so the cookie stays on the same origin and CORS isn't needed.

### 4.2 Pages
| Route | Content |
|---|---|
| `/login` | email + password, links to sign up / forgot password |
| `/register` | email, username, password, confirm |
| `/forgot-password` | email → neutral confirmation message |
| `/reset-password?token=` | new password + confirm |
| `/` (Lobby) | player card (username, **in-game ID with copy button**, total score), Start game / Resume game, links |
| `/play/[id]` | the game screen (§4.3) |
| `/leaderboard` | tabs: **Daily / Weekly / All-time**, my row highlighted, top 3 podium |
| `/stats` | stat tiles + last-10 strip + wins by category chart |
| `/settings` | change username, change password, logout |

Add a global auth middleware: every page except the auth pages requires login, and logged-in users are redirected away from the auth pages.

### 4.3 Game screen behaviour (the visual design comes from §6)
- The category is shown at the top. Ask and guess have separate inputs or a toggle, with a 2–200 character limit shown in the UI.
- 20 turn lights (one per turn used, matching `used`/`max`).
- The **hint button** is disabled until `hint_ready` is true, then unlocks with an animation.
- History shown as a game-show dialogue between the player and the host.
- The **host avatar reacts** to each answer: yes / no / sometimes / unsure, plus a thinking state while waiting and states for a correct guess, a wrong guess, a hint and a loss.
- **Win**: the secret card flips over, confetti bursts, the score counts up, and buttons for Play again and Leaderboard appear. **Lose**: a dramatic reveal of `answer`.
- Show a loading state and disable the inputs while a turn is being processed. Show `BadMove` messages as toasts.
- Respect `prefers-reduced-motion`.

---

## 5. Build order (stop and summarize after each phase)

1. **Setup**: `docker-compose.yml`, `requirements-api.txt`, `.env.example`, the `api/` skeleton, and a DB connection health check.
2. **Auth and users**: register/login/logout, in-game ID, forgot/reset via SMTP, username/password change, plus tests.
3. **Game API**: persistent engine (§3.3), game endpoints, scoring, plus tests that include the restart scenario.
4. **Leaderboard and stats**: endpoints and tests.
5. **Frontend foundation**: Nuxt 4 + Nuxt UI setup, API proxy, auth pages and middleware working end-to-end, using **plain default styling only**.
6. **🛑 Visual checkpoint**: follow §6 and wait for the user's choice.
7. **Visual build**: apply the chosen direction to all pages, the game screen, host avatar reactions, and win and lose effects.
8. **Leaderboard and stats pages**: with the chosen styling.
9. **Polish**: responsive layout (mobile and desktop), empty states, error states, README run guide, final test pass.

---

## 6. 🛑 Visual checkpoint: suggest before building

Before building any visuals (phase 6), **propose 3 distinct visual directions within the game show theme**. Example directions, which you may change: *1970s retro TV quiz show*, *modern neon late-night show*, *Malaysian prime-time variety show*.

For each direction, give:
1. **Name and mood**, in one or two lines.
2. **Colour palette** (hex codes) and **fonts** (Google Fonts).
3. **Host avatar concept**: its style, such as SVG/CSS character, Lottie animation or emoji-style, and how it shows yes / no / sometimes / unsure / thinking / win / lose.
4. **Game screen layout**: where the stage, the 20 lights, the history and the inputs sit.
5. **Win and lose effects**: described step by step.
6. **Sources**: which Nuxt UI or Inspira UI components, Lottie files and fonts it would use, with links.

Then **build a static, clickable mockup of the game screen for each direction**. Use plain HTML/CSS, or a temporary `/mockups` route in Nuxt with hard-coded fake data, including a fake win state. Tell the user how to open them.

**Then stop and ask the user to choose one direction, or to mix parts of several.** Do not continue to phase 7 until the user approves. If the user asks for changes, revise the mockup and ask again.

---

## 7. Environment variables (`.env.example`)
```
# existing (already in .env)
OPENAI_API_KEY=
OPENAI_MODEL=
# database
DATABASE_URL=postgresql+psycopg://twenty:twenty@localhost:5432/twenty
CHECKPOINT_DB_URL=postgresql://twenty:twenty@localhost:5432/twenty
# auth
JWT_SECRET=change-me-to-a-long-random-string
FRONTEND_URL=http://localhost:3000
# Gmail SMTP (needs 2-Step Verification + App Password)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=you@gmail.com
SMTP_PASSWORD=your-16-char-app-password
SMTP_FROM="Twenty Questions <you@gmail.com>"
```

---

## 8. Definition of done
- All 6 lecturer requirements work end-to-end: Nuxt 4 frontend connected; login, sign up, forgot and reset password; unique in-game ID; game state saved in PostgreSQL that survives a restart; leaderboard screen; set username and change password.
- Optional requirement done: a custom win and lose effect in the approved visual style.
- Extras: stats page, daily/weekly/all-time leaderboard tabs, host avatar reactions.
- `twenty/`, `meter.py` and `report.py` are unchanged (check with a diff).
- Backend tests pass. The README explains: start Postgres → start the API → start Nuxt.
