"""Checksum-verified, idempotent SQLite migration runner."""
from __future__ import annotations

import hashlib
from pathlib import Path
import sqlite3
from datetime import UTC, datetime


class MigrationRunner:
    def __init__(self, connection: sqlite3.Connection, directory: Path | None = None) -> None:
        self.connection = connection
        self.directory = directory or Path(__file__).with_name("migrations") / "sqlite"

    def run(self) -> list[str]:
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS memory_schema_migrations (version TEXT PRIMARY KEY, checksum TEXT NOT NULL, applied_at TEXT NOT NULL)"
        )
        applied = dict(self.connection.execute("SELECT version, checksum FROM memory_schema_migrations"))
        applied_versions: list[str] = []
        for path in sorted(self.directory.glob("*.sql")):
            version = path.stem
            checksum = hashlib.sha256(path.read_bytes()).hexdigest()
            if version in applied:
                if applied[version] != checksum:
                    raise RuntimeError(f"migration checksum mismatch: {version}")
                continue
            script = path.read_text(encoding="utf-8")
            with self.connection:
                self.connection.executescript(script)
                self.connection.execute(
                    "INSERT INTO memory_schema_migrations(version, checksum, applied_at) VALUES (?, ?, ?)",
                    (version, checksum, datetime.now(UTC).isoformat()),
                )
            applied_versions.append(version)
        return applied_versions
