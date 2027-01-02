"""SQLite-backed persistence for uploaded AXIOM datasets.

Raw source bytes are retained so CSV/Excel data can be reloaded without lossy
DataFrame serialisation. The database is local and suitable for the MVP; it is
not a multi-user production storage layer.
"""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _default_database_path() -> Path:
    configured = os.getenv("AXIOM_DB_PATH")
    if configured:
        return Path(configured).expanduser()
    return Path(__file__).resolve().parents[1] / "data" / "axiom.sqlite3"


class DatasetStore:
    def __init__(self, database_path: str | Path | None = None) -> None:
        self.database_path = Path(database_path) if database_path else _default_database_path()
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialise()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=30)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialise(self) -> None:
        with self._connect() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS datasets (
                    dataset_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    content BLOB NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def save(
        self, dataset_id: str, name: str, file_type: str, content: bytes
    ) -> None:
        created_at = datetime.now(timezone.utc).isoformat()
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO datasets (dataset_id, name, file_type, content, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (dataset_id, name, file_type, sqlite3.Binary(content), created_at),
            )

    def get(self, dataset_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT dataset_id, name, file_type, content, created_at "
                "FROM datasets WHERE dataset_id = ?",
                (dataset_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "dataset_id": row["dataset_id"],
            "name": row["name"],
            "file_type": row["file_type"],
            "content": bytes(row["content"]),
            "created_at": row["created_at"],
        }

    def list(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT dataset_id, name, file_type, created_at "
                "FROM datasets ORDER BY created_at DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def delete(self, dataset_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM datasets WHERE dataset_id = ?", (dataset_id,)
            )
            return cursor.rowcount > 0
