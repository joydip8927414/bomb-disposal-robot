import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from config import Config


def _get_connection():
    db_dir = os.path.dirname(Config.DATABASE_PATH)
    os.makedirs(db_dir, exist_ok=True)
    return sqlite3.connect(Config.DATABASE_PATH, timeout=5.0)


def init_db():
    with closing(_get_connection()) as conn:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS activity_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    level TEXT NOT NULL,
                    category TEXT NOT NULL,
                    message TEXT NOT NULL,
                    details TEXT
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON activity_logs(timestamp)")


def add_log(level: str, category: str, message: str, details=None):
    try:
        init_db()
        details_str = json.dumps(details) if details is not None else None
        now_iso = datetime.now(timezone.utc).isoformat()

        with closing(_get_connection()) as conn:
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO activity_logs (timestamp, level, category, message, details)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (now_iso, level.upper(), category.upper(), message, details_str),
                )
                return cursor.lastrowid
    except Exception as exc:
        print(f"Error logging to DB: {exc}")
        return None


def get_logs(limit: int = 100, level: str = None, category: str = None):
    try:
        init_db()
        with closing(_get_connection()) as conn:
            conn.row_factory = sqlite3.Row
            query = "SELECT * FROM activity_logs"
            conditions = []
            params = []

            if level and level.lower() != "all":
                conditions.append("level = ?")
                params.append(level.upper())
            if category and category.lower() != "all":
                conditions.append("category = ?")
                params.append(category.upper())

            if conditions:
                query += " WHERE " + " AND ".join(conditions)

            query += " ORDER BY id DESC LIMIT ?"
            params.append(max(1, min(limit, 500)))

            rows = conn.execute(query, params).fetchall()
            return [
                {
                    "id": row["id"],
                    "timestamp": row["timestamp"],
                    "level": row["level"],
                    "category": row["category"],
                    "message": row["message"],
                    "details": json.loads(row["details"]) if row["details"] else None,
                }
                for row in rows
            ]
    except Exception as exc:
        print(f"Error reading logs: {exc}")
        return []


def clear_logs():
    try:
        init_db()
        with closing(_get_connection()) as conn:
            with conn:
                conn.execute("DELETE FROM activity_logs")
        return True
    except Exception as exc:
        print(f"Error clearing logs: {exc}")
        return False
