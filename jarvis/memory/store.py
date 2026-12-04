"""Memoria de conversaciones y recordatorios en SQLite."""
import sqlite3
import threading
from datetime import datetime, timedelta
from pathlib import Path


class MemoryStore:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._init_schema()

    def _init_schema(self):
        with self._lock:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    due_at TEXT NOT NULL,
                    done INTEGER NOT NULL DEFAULT 0,
                    announced INTEGER NOT NULL DEFAULT 0
                );
                """
            )
            self._conn.commit()

    # --- Conversaciones -------------------------------------------------
    def add_message(self, session: str, role: str, content: str):
        with self._lock:
            self._conn.execute(
                "INSERT INTO messages (session, role, content, created_at) VALUES (?, ?, ?, ?)",
                (session, role, content, datetime.now().isoformat()),
            )
            self._conn.commit()

    def history(self, session: str, limit: int = 12) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT role, content FROM messages WHERE session = ? "
                "ORDER BY id DESC LIMIT ?",
                (session, limit),
            ).fetchall()
        return [{"role": role, "content": content} for role, content in reversed(rows)]

    # --- Recordatorios ---------------------------------------------------
    def add_reminder(self, text: str, due_at: datetime) -> int:
        with self._lock:
            cursor = self._conn.execute(
                "INSERT INTO reminders (text, due_at) VALUES (?, ?)",
                (text, due_at.isoformat()),
            )
            self._conn.commit()
            return cursor.lastrowid

    def due_reminders(self, now: datetime | None = None) -> list[tuple[int, str]]:
        now = now or datetime.now()
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, text FROM reminders WHERE done = 0 AND announced = 0 AND due_at <= ?",
                (now.isoformat(),),
            ).fetchall()
            if rows:
                self._conn.execute(
                    "UPDATE reminders SET announced = 1 WHERE id IN (%s)"
                    % ",".join("?" * len(rows)),
                    [row[0] for row in rows],
                )
                self._conn.commit()
        return rows

    def list_reminders(self) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, text, due_at, done FROM reminders WHERE done = 0 ORDER BY due_at"
            ).fetchall()
        return [
            {"id": row[0], "text": row[1], "due_at": row[2]}
            for row in rows
        ]

    def mark_done(self, reminder_id: int) -> bool:
        with self._lock:
            cursor = self._conn.execute(
                "UPDATE reminders SET done = 1 WHERE id = ?", (reminder_id,)
            )
            self._conn.commit()
            return cursor.rowcount > 0
