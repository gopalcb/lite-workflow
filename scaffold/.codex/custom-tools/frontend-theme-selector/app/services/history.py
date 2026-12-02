"""Store draft theme selections across picker sessions."""

import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.services.selection import Selection


class SelectionHistory:
    def __init__(self, path: Path) -> None:
        self.path = path

    @contextmanager
    def connect(self):
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path.touch(mode=0o600, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute(
                """CREATE TABLE IF NOT EXISTS selections (
                    id TEXT PRIMARY KEY,
                    tool_call_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    selection TEXT NOT NULL
                )"""
            )
            yield db

    def add(self, tool_call_id: str, selection: Selection) -> str:
        identifier = uuid4().hex
        with self.connect() as db:
            db.execute(
                "INSERT INTO selections VALUES (?, ?, ?, ?)",
                (identifier, tool_call_id, datetime.now(timezone.utc).isoformat(),
                 json.dumps(selection, ensure_ascii=False)),
            )
        return identifier

    def get(self, identifier: str) -> Selection | None:
        with self.connect() as db:
            row = db.execute("SELECT selection FROM selections WHERE id = ?", (identifier,)).fetchone()
        return json.loads(row["selection"]) if row else None

    def list(self) -> list[dict]:
        with self.connect() as db:
            rows = db.execute("SELECT * FROM selections ORDER BY created_at DESC").fetchall()
        return [{**dict(row), "selection": json.loads(row["selection"])} for row in rows]
