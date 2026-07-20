"""Data-access layer for Spendly (Step 1 — Database Setup).

Raw SQLite via the stdlib ``sqlite3`` module — no ORM. Routes should go
through :func:`get_db` here rather than opening their own connections.
"""

import os
import sqlite3

from werkzeug.security import generate_password_hash

# The database file lives at the app root (one level up from this
# ``database/`` package), alongside ``app.py``. It is gitignored and
# created locally by init_db()/seed_db().
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "expense_tracker.db")


def get_db():
    """Return a SQLite connection with dict-like rows and FK enforcement.

    - ``row_factory`` is set to ``sqlite3.Row`` so columns are accessible
      by name (e.g. ``row["email"]``).
    - Foreign key constraints are OFF by default in SQLite, so we enable
      them per-connection with a PRAGMA.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create all tables if they don't already exist."""
    conn = get_db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    NOT NULL,
            email      TEXT    NOT NULL UNIQUE,
            password   TEXT    NOT NULL,
            created_at TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS expenses (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            category    TEXT    NOT NULL,
            description TEXT,
            date        TEXT    NOT NULL,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );
        """
    )
    conn.commit()
    conn.close()


def seed_db():
    """Insert sample data for development.

    Idempotent: if the demo user already exists, seeding is skipped so
    repeated calls don't create duplicates. Amounts are in ₹ (INR).
    """
    conn = get_db()

    existing = conn.execute(
        "SELECT id FROM users WHERE email = ?", ("nitish@example.com",)
    ).fetchone()
    if existing is not None:
        conn.close()
        return

    cur = conn.execute(
        "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
        ("Nitish Kumar", "nitish@example.com", generate_password_hash("password123")),
    )
    user_id = cur.lastrowid

    sample_expenses = [
        # (amount, category, description, date)
        (450.00, "Food", "Lunch with team", "2026-07-18"),
        (1200.00, "Transport", "Monthly metro pass", "2026-07-15"),
        (2499.00, "Shopping", "New running shoes", "2026-07-12"),
        (899.00, "Entertainment", "Movie night", "2026-07-10"),
        (350.00, "Food", "Groceries", "2026-07-08"),
        (1500.00, "Bills", "Electricity bill", "2026-07-05"),
    ]
    conn.executemany(
        """INSERT INTO expenses (user_id, amount, category, description, date)
           VALUES (?, ?, ?, ?, ?)""",
        [(user_id, *row) for row in sample_expenses],
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    # Convenience: ``python database/db.py`` builds and seeds a fresh DB.
    init_db()
    seed_db()
    print(f"Initialized and seeded database at {DB_PATH}")
