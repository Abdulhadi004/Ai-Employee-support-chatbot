import sqlite3
from datetime import datetime, timezone
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "chat_history.db"


def record_image_generation_request(
    user_id,
    max_requests,
    window_seconds=3600
):
    if max_requests <= 0 or window_seconds <= 0:
        raise ValueError("Request limit and window must be positive.")

    now = datetime.now(timezone.utc).timestamp()
    cutoff = now - window_seconds
    connection = sqlite3.connect(DB_PATH, timeout=30.0)

    try:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("""
            CREATE TABLE IF NOT EXISTS image_generation_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                requested_at REAL NOT NULL
            )
        """)
        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_image_generation_requests_user_time
            ON image_generation_requests(user_id, requested_at)
        """)
        connection.execute(
            "DELETE FROM image_generation_requests WHERE requested_at <= ?",
            (cutoff,)
        )
        request_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM image_generation_requests
            WHERE user_id = ? AND requested_at > ?
            """,
            (user_id, cutoff)
        ).fetchone()[0]

        if request_count >= max_requests:
            connection.commit()
            return False

        connection.execute(
            """
            INSERT INTO image_generation_requests (user_id, requested_at)
            VALUES (?, ?)
            """,
            (user_id, now)
        )
        connection.commit()
        return True

    finally:
        connection.close()
