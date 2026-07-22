# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

"Spendly" — a Flask expense tracker, built as a guided step-by-step learning exercise. The app code lives in `expense-tracker/`, not the repo root. Comments in the code (e.g. `database/db.py`, `app.py`) explicitly mark what "students will implement" at each step, and most non-landing-page functionality is still a placeholder. When asked to add a feature, check whether it corresponds to one of these unbuilt steps before assuming it needs to be designed from scratch.

Current state:
- **Step 1 (Database Setup) is complete.** `database/db.py` provides `get_db()` (SQLite connection, `sqlite3.Row` row_factory, foreign keys on), `init_db()` (CREATE TABLE IF NOT EXISTS for `users` and `expenses`), and `seed_db()` (sample data). `app.py` calls `init_db()` at import time, so the tables exist on every boot — running `python database/db.py` by hand is only needed to seed.
- **Step 2 (Registration) is complete.** `/register` handles both GET and POST: it validates name/email/password server-side, rejects duplicate emails (with `sqlite3.IntegrityError` as the backstop), hashes with `generate_password_hash`, inserts via `get_db()`, and redirects to `/login`. It deliberately does *not* create a session — that's Step 3.
- Real routes/templates exist for landing, register, login, terms, privacy.
- Stub routes exist for `/logout`, `/profile`, `/expenses/add`, `/expenses/<id>/edit`, `/expenses/<id>/delete` — each just returns a "coming in Step N" string. No sessions or expense CRUD logic exists yet.
- `app.config["SECRET_KEY"]` is read from the `SECRET_KEY` env var with a dev fallback. Step 3 needs it for sessions; don't commit a real secret.
- `static/js/main.js` is essentially empty; JS so far is inlined per-template (e.g. the video-modal script in `templates/landing.html`).

## Commands

Run all commands from `expense-tracker/` (the Flask app directory), not the repo root.

```bash
cd expense-tracker
pip install -r requirements.txt   # flask, werkzeug, pytest, pytest-flask
python app.py                     # dev server on http://127.0.0.1:5001 (debug=True)
pytest                            # run tests (no test files exist yet — pytest-flask is set up for when they're added)
pytest path/to/test_file.py::test_name   # run a single test
```

A venv already exists at the repo root (`venv/`); activate it before installing/running if not already active:
```bash
# Windows PowerShell
venv\Scripts\Activate.ps1
```

## Architecture

- **`app.py`** — single-file Flask app; all routes are registered directly on `app` (no blueprints). Routes just call `render_template`; no request handling logic yet beyond that.
- **`database/db.py`** — intended to be the sole data-access layer (raw SQLite via `sqlite3`, not an ORM). Once implemented, routes should go through `get_db()` here rather than opening connections themselves.
- **`templates/`** — Jinja2, all extending `templates/base.html`, which defines the shared nav/footer and three overridable blocks: `title`, `head` (per-page `<style>`/`<link>`), and `content`, plus a `scripts` block for per-page `<script>` tags. Follow this pattern (page-local styles/scripts in blocks) rather than adding new global CSS/JS files per page.
- **`static/css/style.css`** — single global stylesheet. Design tokens (colors, fonts, radii, max-widths) are defined as CSS custom properties in the `:root` block at the top — reuse those variables instead of hardcoding values. Currency is ₹ (INR) throughout copy and mockups.
- **Database file** (`expense_tracker.db`) is gitignored and created locally by `init_db()`/`seed_db()` once implemented — don't assume it's checked in.

## Repo layout note

This repo has an unusual nesting: git's top level is `expense-tracker/` (the outer folder), and the actual Flask project is one level down at `expense-tracker/expense-tracker/`. Always double check which of the two you're in before running commands or resolving relative paths.
