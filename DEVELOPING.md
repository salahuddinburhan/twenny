# Developing Twenny

How to get the code, run it from source on Windows, macOS or Linux, test it, build the player installers and
send changes. Players don't need any of this: they use the installer (see [README.md](README.md)).

## Getting the code

- **Collaborator:** the owner adds you under *Settings → Collaborators*. Accept the invitation, then
  `git clone https://github.com/<owner>/<repo>.git`.
- **Outside contributor:** fork the repository on GitHub, clone your fork, and open a pull request to the original.

## What you need

| Tool | Version | Why |
|---|---|---|
| Python | 3.12 | backend (`twenty/`, `api/`) |
| Node.js | 22 LTS (20 or newer works) | the Nuxt page (`frontend/`) |
| An OpenAI API key | | the host's answers and hints |
| Docker | optional | only if you want PostgreSQL instead of the built-in SQLite file |

## Run it from source

Run everything **from the project folder** (the one with `requirements.txt`). You need two terminals.

### 1. Settings file (once)

| Windows (PowerShell) | macOS / Linux |
|---|---|
| `Copy-Item .env.example .env` | `cp .env.example .env` |

Fill in `OPENAI_API_KEY=` and `OPENAI_MODEL=` (for example `gpt-6-luna`, the default). Leave the rest empty to get the same
behaviour as the installed game (SQLite in your data folder, a generated `JWT_SECRET`). **Never commit or share `.env`.**

If you leave the key out of `.env`, the page shows the same first-run pop-up as the installed game and saves the key
to `settings.json` in your data folder instead. Values in `.env` (or real environment variables) always win over
`settings.json`.

### 2. Optional: PostgreSQL instead of SQLite

```bash
docker compose up -d --wait
```

Then set in `.env`:

```
DATABASE_URL=postgresql+psycopg://twenty:twenty@localhost:5434/twenty
CHECKPOINT_DB_URL=postgresql://twenty:twenty@localhost:5434/twenty
```

### 3. Install the backend (once)

| Windows (PowerShell) | macOS / Linux |
|---|---|
| `py -3.12 -m venv .venv` | `python3.12 -m venv .venv` |
| `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` | `.venv/bin/python -m pip install -r requirements.txt` |

(A conda environment works too: `conda create -n game python=3.12`, then the same `pip install`.)

### 4. Terminal 1: the backend

| Windows (PowerShell) | macOS / Linux |
|---|---|
| `.\.venv\Scripts\python.exe -m uvicorn api.main:app --reload --port 8000` | `.venv/bin/python -m uvicorn api.main:app --reload --port 8000` |

Check <http://localhost:8000/api/health> → `"database": "up"`. The API docs are at <http://localhost:8000/docs>
(only when running from source).

### 5. Terminal 2: the page

```bash
cd frontend
npm install        # first time only
npm run dev
```

Open **<http://localhost:3001>**. The Nuxt dev server forwards every `/api/...` request to port 8000.

### Run it like the installed game (one server, no Node at run time)

```bash
cd frontend && npx nuxt generate && cd ..
python installer/launcher.py
```

The launcher serves the built page and the API together on `http://127.0.0.1:8401` (or a free port), opens your
browser, and stops when you close its window.

## Tests

| Windows (PowerShell) | macOS / Linux |
|---|---|
| `.\.venv\Scripts\python.exe -m pytest -q` | `.venv/bin/python -m pytest -q` |

The tests use a fake model, so they make **no OpenAI calls** and cost nothing. They run on a temporary SQLite database
by default. To run them against PostgreSQL too (needs `docker compose up -d`): set `TEST_DATABASE=postgres`.
All tests must pass before you open a pull request.

Also check before a pull request:

```bash
npm --prefix frontend run typecheck        # page type check
shasum -a 256 -c .protected.sha256         # twenty/, meter.py and report.py are unchanged (macOS/Linux)
```

## The cost and speed report

`report.py` plays full games against the real model (18 questions, 1 hint, 1 correct guess = 19 paid calls per
game) and measures latency, tokens and cost. Set `OPENAI_PRICE_INPUT_PER_M` and `OPENAI_PRICE_OUTPUT_PER_M` in `.env`
first (US dollars per million tokens, from the provider's pricing page).

| Windows (PowerShell) | macOS / Linux |
|---|---|
| `.\.venv\Scripts\python.exe report.py --runs 20` | `.venv/bin/python report.py --runs 20` |

It asks `Continue? (y/n)` before spending money (`--yes` skips the question). Results go to `reports/` (ignored by git).
Copy them to `submission/cost_report.md` and `submission/cost_report.csv`.

## Building the player installers

Each installer is built **on its own operating system** (PyInstaller does not cross-compile). Full details are in
[installer/README.md](installer/README.md).

```bash
pip install -r requirements.txt -r installer/requirements-build.txt
python installer/build.py --version 1.0.0
```

| OS | Also needs | Result in `dist/` |
|---|---|---|
| Windows | Inno Setup 6 | `Twenny-1.0.0-Windows-Setup.exe` |
| Linux (build on Ubuntu 22.04) | `appimagetool`, `python3-tk` | `Twenny-1.0.0-x86_64.AppImage` |
| macOS | nothing extra | `Twenny-1.0.0-macOS-<arch>.dmg` |

**Release on GitHub:** push a tag that starts with `v`. `.github/workflows/release.yml` builds all installers on
GitHub's Windows, Ubuntu 22.04 and macOS runners and attaches them to the Release:

```bash
git tag v1.0.0
git push origin v1.0.0
```

### Test the installers before a release

Test each installer on a **clean machine** (no Python, Node.js or Docker), installing it the way a player would.
A virtual machine is fine: for example Windows 11 in Parallels Desktop, VMware or VirtualBox. On an Apple-silicon Mac
that is Windows 11 for ARM, which runs the 64-bit installer through Windows' built-in emulation.

1. Get the installers **without** making a public release: on GitHub open **Actions → release → Run workflow**.
   When the run finishes, download **installer-windows-latest** (and the others) under *Artifacts* at the bottom
   of the run page. Each is a zip containing the installer.
2. Install as in the player steps of [README.md](README.md) (Windows: *More info → Run anyway*).
3. Check that:
   - the first-run pop-up appears;
   - a wrong key is rejected by **Test key** and a right key lets you in;
   - you can create an account and play;
   - both a win and a Game Over work;
   - closing the small Twenny window stops the game;
   - uninstalling asks **"Also remove my data?"** (Windows).
4. When everything works, push the `v…` tag to publish the Release.

## Working rules

1. Never work on `main`: `git switch -c feature/<short-name>`, commit small, push the branch, open a pull request.
2. Never commit `.env`, `settings.json`, `reports/`, `node_modules/`, `build/`, `dist/`, installer files or a key.
   Run both checks before you push. Each must print nothing:

   | Windows (PowerShell) | macOS / Linux |
   |---|---|
   | `git ls-files \| Select-String -Pattern '(^\|/)\.env$'` | `git ls-files \| grep -E '(^\|/)\.env$'` |
   | `git grep -n -I -E "sk-[A-Za-z0-9_-]{20,}"` | `git grep -n -I -E "sk-[A-Za-z0-9_-]{20,}"` |

   If a key was ever committed, **revoke it at OpenAI** and make a new one. Deleting the file doesn't remove it from history.
3. A pull request says what changed and how you checked it. Another team member reviews it before it is merged.
4. New settings go in `.env.example` with an **empty** value; the real value stays in your own `.env`
   (or, for the installed game, the player's `settings.json`).
5. `twenty/`, `meter.py` and `report.py` are the original game engine and stay unchanged. The API wraps
   `twenty.game.Store` and never re-implements the rules.

## Where things live

| To change | Edit |
|---|---|
| The secrets, their facts, the 20-question and hint rules | `twenty/rules.py` |
| The host's prompts and the game flow (ask, guess, hint, out of questions) | `twenty/graph.py` |
| Which model is called, and how calls are timed and counted | `twenty/llm.py`, `meter.py` |
| How the web API runs a turn, saved games, map unlocking | `api/engine.py` |
| Endpoints | `api/routers/*.py` (auth, users, games, leaderboard, stats, setup) |
| Accounts, games, the Game ID "cannot change" trigger | `api/models.py`, `api/db.py` |
| Scoring | `api/scoring.py` |
| Settings loading, the data folder, `settings.json` | `api/config.py`, `api/userconfig.py` |
| The first-run pop-up (key and email) | `api/routers/setup.py`, `frontend/app/components/SetupDialog.vue`, `frontend/app/composables/useSetup.ts` |
| Classic Show page | `frontend/app/pages/play/[id].vue`, `frontend/app/components/game/` |
| Village maps (layout, season, colours, elder's intro) | `frontend/app/utils/levels.ts` |
| The walking scene, Elder Hoot, the conversation, the final scene | `frontend/app/components/village/WorldScene.vue`, `ElderChat.vue`, `FinalScene.vue`, `frontend/app/pages/village/` |
| Sound effects | `frontend/app/composables/useSfx.ts` |
| Page styles and theme | `frontend/app/assets/css/main.css`, `frontend/app/app.config.ts` |
| Launcher, installer scripts, icon | `installer/` |
| Release workflow | `.github/workflows/release.yml` |
| Backend tests | `api/tests/` |
