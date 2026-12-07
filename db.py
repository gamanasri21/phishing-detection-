"""
utils/db.py
-----------
Everything related to talking to the SQLite database lives here so
app.py doesn't get cluttered with raw SQL. SQLite stores the whole
database as a single file (database/app.db) — nothing to install,
nothing to configure, perfect for a beginner project.

Three tables:
  users              -> registered accounts (passwords are HASHED, never
                         stored as plain text)
  prediction_history  -> every URL ever checked + the model's verdict
  contact_messages    -> messages submitted through the Contact page
"""

import sqlite3
from datetime import datetime

DB_PATH = "database/app.db"


def get_connection():
    """Open a new connection. sqlite3.Row lets us access columns by name
    (row['username']) instead of only by index (row[0]) — much more
    readable in the Flask routes."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create every table if it doesn't already exist yet. Safe to call
    every time the app starts."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS prediction_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            url TEXT NOT NULL,
            prediction TEXT NOT NULL,        -- 'Phishing' or 'Legitimate'
            confidence REAL NOT NULL,        -- 0-100
            risk_level TEXT NOT NULL,        -- 'Low' / 'Medium' / 'High'
            model_used TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()

    # Create a default admin account the very first time the app runs,
    # so the beginner has something to log into the Admin Panel with.
    # Username: admin   Password: Admin@123   (shown in README — please
    # change it after first login in a real deployment!)
    cur.execute("SELECT id FROM users WHERE username = ?", ("admin",))
    if cur.fetchone() is None:
        from werkzeug.security import generate_password_hash
        cur.execute(
            "INSERT INTO users (username, email, password_hash, is_admin, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                "admin",
                "admin@example.com",
                generate_password_hash("Admin@123"),
                1,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()

    conn.close()


def now_str():
    return datetime.now().isoformat(timespec="seconds")
