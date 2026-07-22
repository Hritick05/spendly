# Spec: Registration

## Overview

Registration is the first interactive feature in Spendly and the entry point to
every logged-in feature that follows. Today `GET /register` renders a complete,
styled form (`templates/register.html`) that posts to `/register`, but the route
accepts only GET — submitting it returns a 405 and no user is ever created. This
step makes the form real: accept the POST, validate the submitted name, email and
password, reject duplicate emails, hash the password with werkzeug, insert the row
through the existing `get_db()` data-access layer, and redirect to the login page
on success. It deliberately stops short of logging the new user in — sessions and
`current_user`-style helpers belong to Step 3 (Login and Logout) — so that the
account-creation path can be built and verified on its own.

## Depends on

- **Step 1 — Database Setup** (complete). `database/db.py` already provides
  `get_db()` (with `sqlite3.Row` and `PRAGMA foreign_keys = ON`), `init_db()`
  creating the `users` and `expenses` tables, and `seed_db()`. The `users` table
  already has the `email TEXT NOT NULL UNIQUE` constraint this step relies on.

No other steps are required. Step 3 (Login/Logout) depends on this step, not the
other way round.

> Note: the "Current state" section of `CLAUDE.md` still describes
> `database/db.py` as an empty stub. That is stale — it was implemented and
> committed in `147b382 create database setup`. Update that section as part of
> this step.

## Routes

- `POST /register` — handle account-creation form submission; validate input, hash
  the password, insert the user, redirect to `/login` on success or re-render
  `register.html` with an `error` message on failure — **public**

The existing `GET /register` keeps its current behaviour (render the empty form);
the route decorator changes to `methods=["GET", "POST"]`. No other new routes.

## Database changes

**No database changes.** The `users` table created by `init_db()` in
`database/db.py` already has every column this feature writes:

| Column | Type | Notes |
| --- | --- | --- |
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | generated |
| `name` | TEXT NOT NULL | from the form |
| `email` | TEXT NOT NULL UNIQUE | from the form, stored lowercased |
| `password` | TEXT NOT NULL | werkzeug hash, never plaintext |
| `created_at` | TEXT NOT NULL DEFAULT (datetime('now')) | leave to the default |

The `UNIQUE` constraint on `email` is the authoritative duplicate guard. A
pre-insert `SELECT` gives the friendly error message, but the `INSERT` must still
be wrapped so a race that slips past the check surfaces as a form error rather
than a 500.

## Templates

**Create:** none.

**Modify:**
- `templates/register.html` — the form and the `{% if error %}` block already
  exist and need no structural change. Two small edits:
  1. Change `action="/register"` to `action="{{ url_for('register') }}"` to match
     the `url_for` convention used elsewhere in the file (the `login` link on
     line 45 already does this).
  2. Repopulate `name` and `email` on a failed submit via
     `value="{{ name or '' }}"` / `value="{{ email or '' }}"` so a user who
     mistypes their password does not lose the rest of the form.
- `templates/login.html` — optionally render an `{% if success %}` notice so the
  post-registration redirect can confirm the account was created. Only add this
  if the template does not already have a suitable block.

## Files to change

- `expense-tracker/app.py`
  - Extend the `flask` import to include `request`, `redirect`, `url_for`.
  - Import `generate_password_hash` from `werkzeug.security` and `get_db` from
    `database.db`.
  - Set `app.config["SECRET_KEY"]` — **not currently set anywhere**. It is not
    strictly required by this step (no session or flash use yet) but Step 3 will
    need it, and adding it here keeps the config in one place. Read it from an
    env var with a dev fallback; never commit a real secret.
  - Change `@app.route("/register")` to accept `GET` and `POST` and implement the
    handler described above.
- `expense-tracker/templates/register.html` — the two edits listed above.
- `CLAUDE.md` — refresh the stale "Current state" bullets: mark Step 1 complete
  and note that `/register` now handles POST.

## Files to create

**No new files.** Registration reuses the existing route module, template and
stylesheet.

Optional, if you want the step covered by tests: `expense-tracker/tests/test_register.py`
(pytest + pytest-flask are already declared in `requirements.txt`, and no test
files exist yet, so this would also establish the `tests/` directory).

## New dependencies

**No new dependencies.** `flask` and `werkzeug` are already pinned in
`expense-tracker/requirements.txt`; `generate_password_hash` ships with werkzeug.

## Rules for implementation

- **No SQLAlchemy or ORMs.** Raw `sqlite3` only, through `get_db()` from
  `database/db.py`. The route must not open its own connection or reference the
  database filename.
- **Parameterised queries only.** Every value goes in as a `?` placeholder — no
  f-strings, `%`, `.format()`, or concatenation anywhere in a SQL string.
- **Passwords hashed with werkzeug.** Store only
  `generate_password_hash(password)`. Plaintext passwords must never be written to
  the database, logged, or echoed back into the rendered template.
- **Use CSS variables — never hardcode hex values.** Any styling touch-ups use the
  tokens in the `:root` block of `static/css/style.css` (`--danger`,
  `--danger-light`, `--accent`, `--border`, …). `.auth-error`, `.form-input` and
  `.btn-submit` already exist — reuse them rather than adding new classes.
- **All templates extend `base.html`**, with page-local styles in `{% block head %}`
  and scripts in `{% block scripts %}`. Do not add new global CSS or JS files.
- Close the database connection on every path, including validation failures and
  the duplicate-email branch.
- Normalise the email before checking and inserting: `.strip().lower()`. Strip
  whitespace from `name` too.
- Validation rules, all re-rendering `register.html` with a specific `error` and
  an HTTP 200: name non-empty; email non-empty and containing `@`; password at
  least 8 characters (the form placeholder already promises "Min. 8 characters");
  email not already registered.
- Server-side validation is the source of truth. The HTML `required` attributes
  are a convenience only and must not be relied on.
- On success, `redirect(url_for("login"))` — POST/redirect/GET. Do not render a
  template directly from the POST handler on success.
- Do not create a session or log the user in. That is Step 3.

## Definition of done

Run `cd expense-tracker && python app.py` and verify against
`http://127.0.0.1:5001`:

1. `GET /register` still renders the styled form with no error banner.
2. Submitting valid details (e.g. "Asha Menon" / `asha.menon42@gmail.com` /
   `password123`) redirects to `/login` — the browser URL ends in `/login` and no
   405 or 500 appears.
3. `sqlite3 expense_tracker.db "SELECT id, name, email, created_at FROM users ORDER BY id DESC LIMIT 1;"`
   shows the new row, with `created_at` populated.
4. `sqlite3 expense_tracker.db "SELECT password FROM users ORDER BY id DESC LIMIT 1;"`
   returns a werkzeug hash string (starts with `scrypt:` or `pbkdf2:`), **not**
   `password123`.
5. Re-submitting the same email re-renders the form with a visible
   "email already registered" error, and the users row count is unchanged.
6. Submitting a password shorter than 8 characters re-renders the form with a
   length error and creates no row.
7. Submitting a blank name or an email with no `@` re-renders the form with an
   error and creates no row.
8. After any failed submit, the name and email fields are still filled in and the
   password field is empty.
9. Submitting with browser validation bypassed (e.g. `curl -X POST -d "name=&email=x&password=1"
   http://127.0.0.1:5001/register`) returns the form with an error, not a
   traceback — proving validation is server-side.
10. The error banner renders in the palette's danger colours, and inspecting
    `style.css` shows no new hardcoded hex values were introduced.
