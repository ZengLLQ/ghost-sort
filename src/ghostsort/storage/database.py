"""Database connection and initialization for GhostSort."""
from __future__ import annotations

import os
import sqlite3
import threading
from pathlib import Path
from typing import Optional


def get_default_data_dir() -> Path:
    """Return user data directory (%LOCALAPPDATA%/GhostSort or ~/.ghostsort)."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        path = Path(local_app_data) / "GhostSort"
    else:
        path = Path.home() / ".ghostsort"
    path.mkdir(parents=True, exist_ok=True)
    (path / "logs").mkdir(exist_ok=True)
    (path / "cache").mkdir(exist_ok=True)
    (path / "recovery").mkdir(exist_ok=True)
    return path


class Database:
    """SQLite database manager with thread-local connections and WAL mode."""

    def __init__(self, db_path: Optional[str | Path] = None):
        if db_path is None:
            self.db_path = get_default_data_dir() / "ghostsort.db"
        else:
            self.db_path = Path(db_path)
            self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self._local = threading.local()
        # Initialize schema on startup
        self.init_schema()

    def get_connection(self) -> sqlite3.Connection:
        """Get thread-local SQLite connection with optimal PRAGMAs."""
        if not hasattr(self._local, "conn") or self._local.conn is None:
            conn = sqlite3.connect(
                str(self.db_path),
                timeout=30.0,
                check_same_thread=False
            )
            conn.row_factory = sqlite3.Row
            # Enable WAL mode, foreign keys, and normal synchronous mode for fast safe writes
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("PRAGMA synchronous = NORMAL;")
            conn.execute("PRAGMA busy_timeout = 30000;")
            self._local.conn = conn
        return self._local.conn

    def close(self):
        """Close the thread-local connection if open."""
        if hasattr(self._local, "conn") and self._local.conn is not None:
            try:
                self._local.conn.close()
            except Exception:
                pass
            self._local.conn = None

    def init_schema(self):
        """Apply schema migrations."""
        from ghostsort.storage.migrations import run_migrations
        conn = self.get_connection()
        with conn:
            run_migrations(conn)
