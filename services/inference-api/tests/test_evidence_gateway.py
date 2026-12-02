from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "packages" / "tracking" / "src"))
sys.path.insert(0, str(ROOT / "services" / "inference-api"))

from services.gateway import SplitVlmRealtimeEngine


class EvidenceGatewayTests(unittest.TestCase):
    def test_policy_uses_task_values_and_runtime_override(self):
        engine = SplitVlmRealtimeEngine.__new__(SplitVlmRealtimeEngine)
        with patch.dict("os.environ", {"EVIDENCE_MIN_FRAME_INTERVAL": "7"}, clear=False):
            engine._task = {"max_evidence_images": 3, "evidence_interval_frames": 4}
            from football_tracking.evidence import EvidencePolicy
            policy = EvidencePolicy.from_task(engine._task, environ=__import__("os").environ)
        self.assertEqual(policy.max_evidence_per_track, 3)
        self.assertEqual(policy.min_frame_interval, 7)

    def test_semantic_callback_drops_stale_revision(self):
        engine = SplitVlmRealtimeEngine.__new__(SplitVlmRealtimeEngine)
        engine.generation = 0
        engine.session_id = "s"
        import threading
        engine.lock = threading.RLock()
        engine.semantic_cache = {"s:t1": {"label_revision": 2, "frame_id": 4, "timestamp": "2026-01-01T00:00:02+00:00"}}
        engine.pending = {"s:t1"}
        engine.worker_model_id = None
        engine.worker_quantization = None
        engine.last_worker_status = "processing"
        class Future:
            def result(self):
                return {"session_id": "s", "label_revision": 1, "frame_id": 5, "timestamp": "2026-01-01T00:00:03+00:00"}
        engine._semantic_done("s:t1", 5, Future(), 0)
        self.assertEqual(engine.semantic_cache["s:t1"]["label_revision"], 2)


if __name__ == "__main__":
    unittest.main()
