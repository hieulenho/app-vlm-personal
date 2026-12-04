import json
from pathlib import Path

from football_tracking.release.manifest import canonical_sha256, validate_manifest


def _manifest(**overrides):
    payload = {
        "schema_version": "release_manifest.v1",
        "status": "READY_FOR_V1.0",
        "release_images": {
            name: {
                "repository": f"example/{name}",
                "tag": "v1.0.0",
                "digest": "a" * 64,
                "base_digest": "b" * 64,
            }
            for name in ("gateway", "yolo", "tracking", "qwen")
        },
        "model_revisions": [{
            "model_id": "example/model",
            "revision": "0123456789abcdef",
            "checkpoint_hash": "c" * 64,
            "tokenizer_version": "tokenizer.v1",
        }],
        "dependency_manifest_hash": "d" * 64,
        "compose_config_hash": "e" * 64,
        "config_hash": "f" * 64,
        "taxonomy_version": "taxonomy.v1",
        "prompt_version": "prompt.v1",
        "embedding_version": "embedding.v1",
        "git_commit": "0" * 40,
        "license_manifest": "LICENSE_MANIFEST.md",
        "sbom_reference": "external://sbom.json",
    }
    payload.update(overrides)
    return payload


def test_valid_strict_manifest_passes():
    result = validate_manifest(_manifest(), strict=True, expected_commit="0" * 40)
    assert result.status == "PASS"
    assert result.valid


def test_candidate_manifest_is_pending_not_pass(tmp_path: Path):
    manifest = json.loads(
        (Path(__file__).parents[3] / "docs" / "deployment" / "RELEASE_MANIFEST.json").read_text()
    )
    result = validate_manifest(manifest)
    assert result.status == "PRODUCTION_PENDING"
    assert result.warnings


def test_strict_manifest_rejects_latest_and_missing_hash():
    manifest = _manifest()
    manifest["release_images"]["gateway"]["tag"] = "latest"
    manifest["dependency_manifest_hash"] = None
    result = validate_manifest(manifest, strict=True)
    assert result.status == "FAIL"
    assert any("gateway.tag" in error for error in result.errors)
    assert any("dependency_manifest_hash" in error for error in result.errors)


def test_canonical_hash_is_deterministic():
    assert canonical_sha256({"b": 2, "a": 1}) == canonical_sha256({"a": 1, "b": 2})
