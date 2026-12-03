from __future__ import annotations

import unittest

from football_tracking.contracts import EventStatus
from football_tracking.decision import (
    DecisionAction,
    DecisionPolicy,
    DecisionReasonCode,
    DecisionRequest,
    EvidenceSnapshot,
    RetrievalSnapshot,
    SemanticSnapshot,
    validate_transition,
)
from football_tracking.decision.orchestrator import DecisionOrchestrator


def request(**changes):
    values = dict(
        request_id="r1", correlation_id="c1", session_id="s1", raw_track_id=1,
        canonical_track_id="s1:t1", frame_id=10, generation_id=0,
        evidence=(EvidenceSnapshot("e1", quality_score=0.9),),
        semantic=SemanticSnapshot(status=EventStatus.CANDIDATE, class_label="car", confidence=0.9, uncertainty=0.1, provider="mock", model_id="fixture"),
        identity_confidence=0.9, current_generation_id=0,
    )
    values.update(changes)
    return DecisionRequest(**values)


class DecisionPhase7Tests(unittest.TestCase):
    def test_policy_requires_review_and_never_auto_verifies(self):
        result = DecisionPolicy(mode="enforce", require_human_review=True).evaluate(request())
        self.assertEqual(DecisionAction.ACCEPT, result.action)
        self.assertEqual(EventStatus.CANDIDATE, result.status)
        self.assertFalse(result.accepted)
        self.assertIn(DecisionReasonCode.HUMAN_REVIEW_REQUIRED, result.reason_codes)

    def test_policy_can_verify_only_when_explicit_review_requirement_disabled(self):
        result = DecisionPolicy(mode="enforce", require_human_review=False).evaluate(request())
        self.assertEqual(EventStatus.VERIFIED, result.status)
        self.assertTrue(result.accepted)
        self.assertTrue(result.evidence_refs)

    def test_insufficient_evidence_is_bounded(self):
        result = DecisionPolicy(mode="enforce", retry_limit=1).evaluate(request(evidence=()))
        self.assertEqual(DecisionAction.RETRY_EVIDENCE, result.action)
        self.assertEqual(EventStatus.CANDIDATE, result.status)
        self.assertIn(DecisionReasonCode.EVIDENCE_INSUFFICIENT, result.reason_codes)
        exhausted = DecisionPolicy(mode="enforce", retry_limit=1).evaluate(request(evidence=(), retry_count=1))
        self.assertEqual(EventStatus.UNKNOWN, exhausted.status)

    def test_retrieval_is_advisory_and_ambiguous(self):
        values = (RetrievalSnapshot("object-1", .8, "car", "traffic.vehicle.v1"), RetrievalSnapshot("object-2", .79, "car", "traffic.vehicle.v1"))
        result = DecisionPolicy(mode="enforce", require_human_review=False).evaluate(request(retrieval=values))
        self.assertEqual(EventStatus.CANDIDATE, result.status)
        self.assertIn(DecisionReasonCode.RETRIEVAL_AMBIGUOUS, result.reason_codes)
        self.assertEqual("s1:t1", result.canonical_track_id)
        self.assertIsNone(result.persistent_object_id)

    def test_stale_generation_and_state_machine(self):
        result = DecisionPolicy(mode="enforce").evaluate(request(current_generation_id=1))
        self.assertEqual(EventStatus.STALE, result.status)
        self.assertIn(DecisionReasonCode.STALE_GENERATION, result.reason_codes)
        validate_transition(EventStatus.PENDING, EventStatus.CANDIDATE)
        with self.assertRaises(ValueError):
            validate_transition(EventStatus.CANDIDATE, EventStatus.VERIFIED)

    def test_precedence_and_invalid_policy(self):
        policy = DecisionPolicy.from_task({"decision": {"accept_confidence": .9}}, environ={"DECISION_ACCEPT_CONFIDENCE": ".8"}, overrides={"accept_confidence": .7})
        self.assertEqual(.7, policy.accept_confidence)
        with self.assertRaises(ValueError):
            DecisionPolicy(accept_confidence=1.1)

    def test_orchestrator_bounds_and_generation_reset(self):
        class SlowPolicy(DecisionPolicy):
            def evaluate(self, decision_request):
                import time
                time.sleep(0.05)
                return super().evaluate(decision_request)

        orchestrator = DecisionOrchestrator(SlowPolicy(mode="enforce"), max_in_flight=1)
        first = orchestrator.submit(request(request_id="first"))
        self.assertIsNotNone(first)
        self.assertIsNone(orchestrator.submit(request(request_id="second")))
        first.result(timeout=1)
        orchestrator.reset()
        self.assertIsNone(orchestrator.submit(request(request_id="old", generation_id=0)))
        self.assertGreaterEqual(orchestrator.dropped_queue_full_count, 1)
        orchestrator.close()


if __name__ == "__main__":
    unittest.main()
