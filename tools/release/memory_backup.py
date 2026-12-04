"""Offline-safe SQLite backup and restore verification helpers."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def backup_sqlite(source: str | Path, destination: str | Path) -> dict[str, Any]:
    """Use SQLite's online backup API, including WAL state safely."""

    source_path, destination_path = Path(source), Path(destination)
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(source_path) as source_db, sqlite3.connect(destination_path) as target_db:
        source_db.backup(target_db)
        target_db.commit()
    manifest = {
        "schema_version": "sqlite_backup.v1",
        "source": str(source_path),
        "backup": str(destination_path),
        "sha256": sha256_file(destination_path),
        "integrity": _integrity(destination_path),
    }
    return manifest


def verify_backup(backup: str | Path, manifest: dict[str, Any]) -> tuple[bool, str]:
    path = Path(backup)
    if manifest.get("schema_version") != "sqlite_backup.v1" or not path.is_file():
        return False, "backup or manifest is missing"
    if manifest.get("sha256") != sha256_file(path):
        return False, "backup sha256 does not match manifest"
    if manifest.get("integrity") != _integrity(path):
        return False, "backup integrity check does not match manifest"
    return True, "verified"


def restore_sqlite(backup: str | Path, destination: str | Path, manifest: dict[str, Any]) -> dict[str, Any]:
    """Verify before atomically replacing a clean destination."""

    valid, reason = verify_backup(backup, manifest)
    if not valid:
        return {"status": "FAIL", "reason": reason, "destination_unchanged": True}
    backup_path, destination_path = Path(backup), Path(destination)
    temporary = destination_path.with_suffix(destination_path.suffix + ".restore.tmp")
    try:
        source_db = sqlite3.connect(backup_path)
        target_db = sqlite3.connect(temporary)
        try:
            source_db.backup(target_db)
            target_db.commit()
        finally:
            target_db.close()
            source_db.close()
        temporary.replace(destination_path)
    finally:
        temporary.unlink(missing_ok=True)
    return {"status": "DRY_RUN_PASS", "reason": "verified restore completed", "sha256": sha256_file(destination_path)}


def _integrity(path: Path) -> str:
    with sqlite3.connect(path) as connection:
        return str(connection.execute("PRAGMA integrity_check").fetchone()[0])


def write_manifest(path: str | Path, manifest: dict[str, Any]) -> None:
    Path(path).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
