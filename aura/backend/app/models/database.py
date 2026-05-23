import sqlite3
import threading
from pathlib import Path
from typing import Optional

from app.config import config
from app.utils.logger import aura_logger


class DatabaseManager:
    _instance: Optional["DatabaseManager"] = None
    _lock: threading.Lock = threading.Lock()

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or config.db_dir / "aura.db"
        self._local = threading.local()
        self._init_db()

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super().__new__(cls)
        return cls._instance

    @property
    def conn(self) -> sqlite3.Connection:
        if not hasattr(self._local, "conn") or self._local.conn is None:
            self._local.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
            self._local.conn.row_factory = sqlite3.Row
            self._local.conn.execute("PRAGMA journal_mode=WAL")
            self._local.conn.execute("PRAGMA foreign_keys=ON")
        return self._local.conn

    def _init_db(self):
        aura_logger.info(f"Initializing database at {self.db_path}")
        self.conn.executescript(SCHEMA_SQL)
        self.conn.commit()

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self.conn.execute(sql, params)

    def executemany(self, sql: str, params: list) -> sqlite3.Cursor:
        return self.conn.executemany(sql, params)

    def fetch_one(self, sql: str, params: tuple = ()) -> Optional[dict]:
        row = self.conn.execute(sql, params).fetchone()
        return dict(row) if row else None

    def fetch_all(self, sql: str, params: tuple = ()) -> list[dict]:
        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        if hasattr(self._local, "conn") and self._local.conn:
            self._local.conn.close()
            self._local.conn = None


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS commands (
    id TEXT PRIMARY KEY,
    text TEXT NOT NULL,
    intent TEXT,
    status TEXT DEFAULT 'pending',
    execution_plan TEXT,
    result TEXT,
    duration_ms REAL,
    risk_level TEXT DEFAULT 'low',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS memory_preferences (
    id TEXT PRIMARY KEY,
    key TEXT UNIQUE NOT NULL,
    value TEXT NOT NULL,
    category TEXT DEFAULT 'general',
    confidence REAL DEFAULT 1.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS memory_workflows (
    id TEXT PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    description TEXT,
    steps TEXT NOT NULL,
    triggers TEXT,
    usage_count INTEGER DEFAULT 0,
    last_used_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS app_registry (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    path TEXT,
    category TEXT DEFAULT 'other',
    aliases TEXT,
    launch_count INTEGER DEFAULT 0,
    last_launched_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS automation_logs (
    id TEXT PRIMARY KEY,
    command_id TEXT,
    action TEXT NOT NULL,
    target TEXT,
    status TEXT DEFAULT 'started',
    error TEXT,
    duration_ms REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (command_id) REFERENCES commands(id)
);

CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP,
    command_count INTEGER DEFAULT 0,
    metadata TEXT
);

CREATE INDEX IF NOT EXISTS idx_commands_created ON commands(created_at);
CREATE INDEX IF NOT EXISTS idx_commands_intent ON commands(intent);
CREATE INDEX IF NOT EXISTS idx_memory_preferences_key ON memory_preferences(key);
CREATE INDEX IF NOT EXISTS idx_memory_workflows_name ON memory_workflows(name);
CREATE INDEX IF NOT EXISTS idx_app_registry_name ON app_registry(name);
CREATE INDEX IF NOT EXISTS idx_automation_logs_command ON automation_logs(command_id);
"""


db = DatabaseManager()
