
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parent.parent / "research.db"


def get_connection():

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def initialise_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_conversations_session
            ON conversations(session_id, id)
        """)


def save_message(session_id, role, content):

    timestamp = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO conversations
            (session_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
        """, (session_id, role, content, timestamp))


def get_history(session_id):

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT role, content, created_at
            FROM conversations
            WHERE session_id = ?
            ORDER BY id ASC
        """, (session_id,)).fetchall()

        return [dict(row) for row in rows]


def clear_history(session_id):

    with get_connection() as connection:

        connection.execute("""
            DELETE FROM conversations
            WHERE session_id = ?
        """, (session_id,))


initialise_database()
