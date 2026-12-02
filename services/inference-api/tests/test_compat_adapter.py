from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "services" / "inference-api"))

from services.compat_adapter import adapt_frame_result, legacy_semantic_status


class CompatibilityAdapterTests(unittest.TestCase):
    def test_status_mapping_never_promotes_unverified_to_accepted(self):
        self.assertEqual(legacy_semantic_status("verified"), "accepted")
        for status in ("pending", "candidate", "rejected", "unknown", "stale"):
            self.assertNotEqual(legacy_semantic_status(status), "accepted")

    def test_legacy_fields_and_new_identity_fields_are_preserved(self):
        result = adapt_frame_result({
            "frame_id": 2,
            "detections": [{
                "track_id": 3,
                "raw_track_id": 8,
                "canonical_track_id": "s:t1",
                "class_id": 2,
                "class_name": "car",
                "semantic_state": "candidate",
            }],
            "all_tracks": [],
            "timing": {"total_ms": 4},
            "worker": {"status": "processing"},
        })
        row = result["detections"][0]
        self.assertEqual(row["semantic_status"], "waiting")
        self.assertFalse(row["accepted"])
        self.assertEqual(row["canonical_track_id"], "s:t1")
        self.assertEqual(result["timing"]["total_ms"], 4)


if __name__ == "__main__":
    unittest.main()
