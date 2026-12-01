import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from src.database import DatabaseUnavailable


class SQLiteRepository:
    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.Lock()
        self.calls = 0
        self.errors = 0
        self.query_ms = 0.0

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                "CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, title TEXT NOT NULL, done INTEGER NOT NULL)"
            )
            connection.executemany(
                "INSERT OR IGNORE INTO tasks VALUES (?, ?, ?)",
                [
                    (number, f"Tarea de prueba {number}", number % 2)
                    for number in range(1, 1001)
                ],
            )

    @contextmanager
    def connection(self):
        started = time.perf_counter()
        connection = None
        failed = False
        try:
            connection = sqlite3.connect(self.path, timeout=0.05)
            connection.row_factory = sqlite3.Row
            yield connection
            connection.commit()
        except sqlite3.Error as exc:
            failed = True
            raise DatabaseUnavailable("SQLite unavailable") from exc
        finally:
            if connection:
                connection.close()
            with self.lock:
                self.calls += 1
                self.errors += int(failed)
                self.query_ms += (time.perf_counter() - started) * 1000

    def list_tasks(self):
        with self.connection() as connection:
            result = connection.execute(
                "SELECT id, title, done FROM tasks ORDER BY id"
            ).fetchall()
            return [dict(row, done=bool(row["done"])) for row in result]

    def update_task(self, task_id, done):
        with self.connection() as connection:
            cursor = connection.execute(
                "UPDATE tasks SET done = ? WHERE id = ?", (int(done), task_id)
            )
            if not cursor.rowcount:
                return None
            row = connection.execute(
                "SELECT id, title, done FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()
            return dict(row, done=bool(row["done"]))

    def create_task(self, title, done):
        with self.connection() as connection:
            cursor = connection.execute(
                "INSERT INTO tasks(title, done) VALUES (?, ?)", (title, int(done))
            )
            return {"id": cursor.lastrowid, "title": title, "done": done}

    def health(self):
        with self.connection() as connection:
            return connection.execute(
                "SELECT COUNT(*) FROM tasks WHERE done = 0"
            ).fetchone()[0]

    def metrics(self):
        with self.lock:
            return {
                "db_calls": self.calls,
                "db_errors": self.errors,
                "db_ms": self.query_ms,
            }
