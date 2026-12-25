import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "krikbuzz.db"


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()

    conn.execute("PRAGMA journal_mode = WAL")

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'fan'
                CHECK(role IN ('fan', 'admin'))
        );

        CREATE TABLE IF NOT EXISTS matches (
            id TEXT PRIMARY KEY,
            team1 TEXT NOT NULL,
            team2 TEXT NOT NULL,
            status TEXT DEFAULT 'live',
            innings INTEGER DEFAULT 1,
            runs INTEGER DEFAULT 0,
            wickets INTEGER DEFAULT 0,
            legal_balls INTEGER DEFAULT 0,
            seq INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS balls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            match_id TEXT NOT NULL,
            seq INTEGER NOT NULL,
            innings INTEGER NOT NULL,
            over INTEGER NOT NULL,
            ball INTEGER NOT NULL,
            batter TEXT,
            bowler TEXT,
            runs INTEGER NOT NULL,
            batter_runs INTEGER DEFAULT 0,
            wicket INTEGER DEFAULT 0,
            extra_type TEXT,
            is_legal INTEGER DEFAULT 1,
            commentary TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(match_id, seq),
            FOREIGN KEY(match_id) REFERENCES matches(id)
        );

        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            match_id TEXT NOT NULL,
            innings INTEGER NOT NULL,
            over INTEGER NOT NULL,
            bucket TEXT NOT NULL
                CHECK(bucket IN ('0-5', '6-10', '11+')),
            points INTEGER DEFAULT 0,
            scored INTEGER DEFAULT 0,
            UNIQUE(user_id, match_id, innings, over),
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(match_id) REFERENCES matches(id)
        );

        CREATE TABLE IF NOT EXISTS chat (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            match_id TEXT NOT NULL,
            text TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(match_id) REFERENCES matches(id)
        );

        INSERT OR IGNORE INTO matches
        (id, team1, team2, status)
        VALUES ('demo', 'India', 'Australia', 'live');
    """)

    conn.commit()
    conn.close()