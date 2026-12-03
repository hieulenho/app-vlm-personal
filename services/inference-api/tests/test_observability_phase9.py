from __future__ import annotations

import os
import unittest

from football_tracking.api_contracts import ReviewMutation, sanitize_id
from services.observability import bind_request, redact, request_headers


class ObservabilityPhase9Tests(unittest.TestCase):
    def test_ids_are_sanitized_and_propagated(self):
        correlation, request = bind_request(correlation_id="corr-123", request_id="req-123")
        self.assertEqual("corr-123", correlation)
        self.assertEqual("req-123", request)
        self.assertEqual("corr-123", request_headers()["X-Correlation-ID"])
        self.assertNotEqual("bad value", sanitize_id("bad value", prefix="corr"))

    def test_redaction_drops_payload_secrets(self):
        payload = redact({"image_data": "base64", "token": "secret", "safe": "ok"})
        self.assertEqual("[REDACTED]", payload["image_data"])
        self.assertEqual("[REDACTED]", payload["token"])
        self.assertEqual("ok", payload["safe"])

    def test_review_mutation_requires_evidence_for_verification(self):
        with self.assertRaises(ValueError):
            ReviewMutation("r", "verify", "reviewer", "confirm", 1, idempotency_key="i")


if __name__ == "__main__":
    unittest.main()
