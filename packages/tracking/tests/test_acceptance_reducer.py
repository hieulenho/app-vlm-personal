from football_tracking.release.acceptance import reduce_matrix


def test_matrix_with_external_limitations_is_blocked_without_fake_pass():
    result = reduce_matrix({"gates": [{"id": "B-01", "result": "PASS"}, {"id": "D-01", "result": "DATA_REQUIRED"}]})
    assert result["verdict"] == "BLOCKED"
    assert result["engineering_rc1_ready"] is True
    assert result["tag_created"] is False
    assert result["production_release_created"] is False


def test_matrix_with_code_failure_is_not_engineering_ready():
    result = reduce_matrix({"gates": [{"id": "SEC-01", "result": "FAIL"}]})
    assert result["verdict"] == "BLOCKED"
    assert result["engineering_rc1_ready"] is False
