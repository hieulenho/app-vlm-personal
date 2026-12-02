from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "packages" / "tracking" / "src"))
sys.path.insert(0, str(ROOT / "services" / "inference-api"))

from football_tracking.contracts import EventStatus, semantic_update_is_newer
from services.contracts import SCHEMA_VERSION, decode_frame, encode_frame


class ContractTests(unittest.TestCase):
    def test_legacy_transport_version_remains_available(self):
        self.assertEqual(SCHEMA_VERSION, "vlm.split.v1")

    def test_unknown_is_a_valid_status(self):
        self.assertEqual(EventStatus.UNKNOWN.value, "unknown")

    def test_stale_revision_cannot_replace_newer_result(self):
        newer = {"label_revision": 2, "frame_id": 4, "timestamp": "2026-12-02T00:00:02+00:00"}
        older = {"label_revision": 1, "frame_id": 5, "timestamp": "2026-12-02T00:00:03+00:00"}
        self.assertFalse(semantic_update_is_newer(older, newer))

    def test_frame_codec_round_trip(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy unavailable")
        image = np.zeros((2, 2, 3), dtype=np.uint8)
        decoded = decode_frame(encode_frame(image))
        self.assertEqual(decoded.shape, image.shape)


if __name__ == "__main__":
    unittest.main()
