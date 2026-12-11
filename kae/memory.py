"""SQLite memory: conversation history + remembered facts."""
import sqlite3
import threading
import time

from . import config


class Memory:
    def __init__(self, path=None):
        self.path = str(path or (config.data_dir() / "kae_memory.db"))
        self._lock = threading.Lock()
        with self._conn() as c:
            c.execute("CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, ts REAL, role TEXT, text TEXT)")
            c.execute("CREATE TABLE IF NOT EXISTS facts (key TEXT PRIMARY KEY, value TEXT, ts REAL)")

    def _conn(self):
        return sqlite3.connect(self.path)

    def add(self, role: str, text: str) -> None:
        with self._lock, self._conn() as c:
            c.execute("INSERT INTO history (ts, role, text) VALUES (?,?,?)", (time.time(), role, text))

    def recent(self, turns: int = 6):
        with self._lock, self._conn() as c:
            rows = c.execute("SELECT role, text FROM history ORDER BY id DESC LIMIT ?", (turns * 2,)).fetchall()
        return list(reversed(rows))

    def all_history(self, limit: int = 500):
        with self._lock, self._conn() as c:
            rows = c.execute("SELECT ts, role, text FROM history ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return list(reversed(rows))

    def clear_history(self) -> None:
        with self._lock, self._conn() as c:
            c.execute("DELETE FROM history")

    def remember(self, key: str, value: str) -> None:
        with self._lock, self._conn() as c:
            c.execute("INSERT OR REPLACE INTO facts (key, value, ts) VALUES (?,?,?)", (key.lower().strip(), value.strip(), time.time()))

    def recall(self, key: str):
        with self._lock, self._conn() as c:
            r = c.execute("SELECT value FROM facts WHERE key=?", (key.lower().strip(),)).fetchone()
        return r[0] if r else None

    def facts(self):
        with self._lock, self._conn() as c:
            return c.execute("SELECT key, value FROM facts ORDER BY ts").fetchall()

    def forget(self, key: str) -> bool:
        with self._lock, self._conn() as c:
            return c.execute("DELETE FROM facts WHERE key=?", (key.lower().strip(),)).rowcount > 0
