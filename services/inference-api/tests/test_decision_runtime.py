from __future__ import annotations

import os
import unittest

from football_tracking.decision import DecisionPolicy, DecisionRequest, EvidenceSnapshot, SemanticSnapshot
from football_tracking.contracts import EventStatus
from services.decision_runtime import DecisionRuntime


class DecisionRuntimeTests(unittest.TestCase):
    def test_runtime_is_safe_off_by_default(self):
        previous = os.environ.pop("DECISION_MODE", None)
        try:
            runtime = DecisionRuntime()
            self.assertEqual("off", runtime.policy.mode)
            runtime.close()
        finally:
            if previous is not None:
                os.environ["DECISION_MODE"] = previous

    def test_policy_snapshot_is_candidate_when_review_required(self):
        request = DecisionRequest(
            request_id="r", correlation_id="c", session_id="s", raw_track_id=1,
            canonical_track_id="s:t1", frame_id=1, generation_id=0,
            evidence=(EvidenceSnapshot("e", quality_score=.9),),
            semantic=SemanticSnapshot(status=EventStatus.CANDIDATE, class_label="car", confidence=.9, uncertainty=.1),
            identity_confidence=.9, current_generation_id=0,
        )
        result = DecisionPolicy(mode="enforce", require_human_review=True).evaluate(request)
        self.assertEqual(EventStatus.CANDIDATE, result.status)
        self.assertFalse(result.accepted)


if __name__ == "__main__":
    unittest.main()
