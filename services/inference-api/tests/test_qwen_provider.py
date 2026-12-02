from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "packages" / "tracking" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from football_tracking.semantic import SemanticProviderRequest
from football_tracking.semantic.contracts import ReasonCode
from services.qwen_provider import QwenProvider


class Backend:
    model_loaded = None
    def prepare(self, profile): self.model_loaded = profile.model_id
    def run(self, job): return {"answer": '{"track_predictions":[{"class_label":"unknown","confidence":0.1}]}' }
    def close(self): self.model_loaded = None


class QwenProviderTests(unittest.TestCase):
    def test_qwen_parse_unknown_does_not_claim_acceptance(self):
        result = QwenProvider(Backend()).infer(SemanticProviderRequest.from_wire_payload({"session_id":"s","frame_id":1,"track_id":1,"image":"x","evidence_refs":["e"],"evidence_frames":[1]}))
        self.assertFalse(result.accepted)
        self.assertEqual(result.class_label, "unknown")

    def test_provider_errors_are_normalized(self):
        class Broken(Backend):
            def prepare(self, profile): raise RuntimeError("unavailable")
        result = QwenProvider(Broken()).infer(SemanticProviderRequest.from_wire_payload({"session_id":"s","frame_id":1,"track_id":1,"image":"x","evidence_refs":["e"],"evidence_frames":[1]}))
        self.assertEqual(result.reason_code, ReasonCode.PROVIDER_ERROR)


if __name__ == "__main__":
    unittest.main()
