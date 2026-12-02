from __future__ import annotations

from pathlib import Path

import pytest

from football_tracking.data.taxonomy import TaxonomyError, VehicleTaxonomy


TAXONOMY = Path(__file__).parents[1] / "configs" / "ontology" / "vehicle_taxonomy.v1.yaml"


def test_taxonomy_loads_and_canonicalizes_labels() -> None:
    taxonomy = VehicleTaxonomy.load(TAXONOMY)
    assert taxonomy.taxonomy_version == "traffic.vehicle.v1"
    assert taxonomy.canonicalize_parent("motorbike") == "motorcycle"
    assert taxonomy.canonicalize_subtype("car", "SUV") == "SUV"
    assert taxonomy.canonicalize_color("grey") == "gray"
    assert taxonomy.parent_for_subtype("box truck") == "truck"


def test_taxonomy_rejects_incompatible_labels() -> None:
    taxonomy = VehicleTaxonomy.load(TAXONOMY)
    errors = taxonomy.validate_labels("car", "box truck", "ultraviolet")
    assert len(errors) == 2


def test_taxonomy_requires_versioned_schema(tmp_path: Path) -> None:
    path = tmp_path / "bad.yaml"
    path.write_text("schema_version: 2\n", encoding="utf-8")
    with pytest.raises(TaxonomyError, match="schema_version"):
        VehicleTaxonomy.load(path)
