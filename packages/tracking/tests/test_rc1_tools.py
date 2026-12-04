import importlib.util
import sqlite3
from pathlib import Path


def _load(name: str):
    root = Path(__file__).parents[3]
    path = root / "tools" / "release" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


hardware = _load("hardware_benchmark")
backup_tools = _load("memory_backup")
rollback = _load("rollback_dry_run")


def test_hardware_without_target_is_required():
    result = hardware.benchmark_readiness()
    assert result["status"] == "HARDWARE_REQUIRED"
    assert result["metrics"] == {}


def test_sqlite_backup_restore_and_tamper(tmp_path):
    source = tmp_path / "source.db"
    backup = tmp_path / "backup.db"
    restored = tmp_path / "restored.db"
    with sqlite3.connect(source) as db:
        db.execute("create table sample (value text)")
        db.execute("insert into sample values ('ok')")
    manifest = backup_tools.backup_sqlite(source, backup)
    assert backup_tools.verify_backup(backup, manifest) == (True, "verified")
    assert backup_tools.restore_sqlite(backup, restored, manifest)["status"] == "DRY_RUN_PASS"
    with sqlite3.connect(restored) as db:
        assert db.execute("select value from sample").fetchone() == ("ok",)
    backup.write_bytes(backup.read_bytes() + b"tamper")
    result = backup_tools.restore_sqlite(backup, tmp_path / "untouched.db", manifest)
    assert result["status"] == "FAIL"
    assert result["destination_unchanged"] is True


def test_rollback_preserves_current_without_immutable_target():
    result = rollback.rollback_dry_run({"release_id": "current"}, {"release_id": "old"})
    assert result["status"] == "PRODUCTION_PENDING"
    assert result["current_preserved"] is True


def test_rollback_requires_explicit_audit_fields():
    target = {
        "release_id": "old",
        "image_digest": "sha256:" + "a" * 64,
        "model_revision": "rev",
        "config_hash": "b" * 64,
        "taxonomy_version": "taxonomy.v1",
    }
    result = rollback.rollback_dry_run({}, target, apply=True)
    assert result["status"] == "FAIL"
    assert result["current_preserved"] is True
