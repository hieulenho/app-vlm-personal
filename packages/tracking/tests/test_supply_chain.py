import importlib.util
from pathlib import Path


_spec = importlib.util.spec_from_file_location(
    "check_supply_chain", Path(__file__).parents[3] / "tools" / "release" / "check_supply_chain.py"
)
_module = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_module)
check_supply_chain = _module.check_supply_chain


def test_missing_scanners_is_tooling_required():
    result = check_supply_chain(tools={name: None for name in ("syft", "trivy", "pip-audit", "cyclonedx-py")})
    assert result["status"] == "TOOLING_REQUIRED"
    assert result["missing_tools"] == ["cyclonedx-py", "pip-audit", "syft", "trivy"]
    assert result["artifacts"] == []


def test_available_scanners_still_require_license_approval():
    tools = {name: f"/bin/{name}" for name in ("syft", "trivy", "pip-audit", "cyclonedx-py")}
    assert check_supply_chain(tools=tools)["status"] == "LICENSE_REVIEW_REQUIRED"


def test_approved_tooling_boundary_is_pass_without_fake_artifacts(tmp_path):
    tools = {name: f"/bin/{name}" for name in ("syft", "trivy", "pip-audit", "cyclonedx-py")}
    result = check_supply_chain(tools=tools, license_approved=True, output_dir=tmp_path)
    assert result["status"] == "PASS"
    assert result["artifacts"] == []
