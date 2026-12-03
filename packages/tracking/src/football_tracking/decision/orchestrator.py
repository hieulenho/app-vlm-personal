"""Bounded asynchronous decision evaluation with generation fencing."""
from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import replace
import threading
import time
from typing import Callable

from .contracts import DecisionAction, DecisionReasonCode, DecisionRequest, DecisionResult
from .policy import DecisionPolicy


class DecisionOrchestrator:
    def __init__(self, policy: DecisionPolicy | None = None, *, max_in_flight: int = 2, callback: Callable[[DecisionResult], None] | None = None) -> None:
        if max_in_flight < 1:
            raise ValueError("max_in_flight must be positive")
        self.policy = policy or DecisionPolicy()
        self.max_in_flight = max_in_flight
        self.callback = callback
        self._lock = threading.RLock()
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="decision")
        self._pending: dict[str, tuple[Future[DecisionResult], float, int, str]] = {}
        self._cache: dict[str, DecisionResult] = {}
        self.generation_id = 0
        self.submitted_count = 0
        self.dropped_queue_full_count = 0
        self.dropped_stale_count = 0
        self.completed_count = 0

    def submit(self, request: DecisionRequest) -> Future[DecisionResult] | None:
        with self._lock:
            if request.generation_id != self.generation_id:
                self.dropped_stale_count += 1
                return None
            if request.canonical_track_id in self._pending or len(self._pending) >= self.max_in_flight:
                self.dropped_queue_full_count += 1
                return None
            if request.request_id in self._cache:
                return None
            submitted = time.monotonic()
            future = self._executor.submit(self._evaluate, request)
            self._pending[request.canonical_track_id] = (future, submitted, request.generation_id, request.session_id)
            self.submitted_count += 1
            future.add_done_callback(lambda completed: self._done(request, completed, submitted))
            return future

    def _evaluate(self, request: DecisionRequest) -> DecisionResult:
        try:
            return self.policy.evaluate(request)
        except Exception as exc:  # policy failures are safe traced unknowns
            return self._error_result(request, str(exc))

    def _error_result(self, request: DecisionRequest, detail: str) -> DecisionResult:
        return DecisionResult(
            decision_id=f"decision:error:{request.request_id}", request_id=request.request_id,
            session_id=request.session_id, canonical_track_id=request.canonical_track_id,
            generation_id=request.generation_id, frame_id=request.frame_id,
            label_revision=request.label_revision, action=DecisionAction.UNKNOWN,
            status=__import__("football_tracking.contracts", fromlist=["EventStatus"]).EventStatus.UNKNOWN,
            reason_codes=(DecisionReasonCode.INVALID_INPUT,), reason_detail=detail[:256],
            retry_count=request.retry_count,
        )

    def _done(self, request: DecisionRequest, future: Future[DecisionResult], submitted: float) -> None:
        with self._lock:
            self._pending.pop(request.canonical_track_id, None)
            if request.generation_id != self.generation_id:
                self.dropped_stale_count += 1
                return
            try:
                result = future.result()
            except Exception as exc:
                result = self._error_result(request, str(exc))
            previous = self._cache.get(request.canonical_track_id)
            if previous is not None and (previous.generation_id != result.generation_id or previous.frame_id > result.frame_id):
                self.dropped_stale_count += 1
                return
            self._cache[request.canonical_track_id] = result
            self.completed_count += 1
        if self.callback is not None:
            self.callback(result)

    def reset(self) -> None:
        with self._lock:
            self.generation_id += 1
            self._pending.clear()
            self._cache.clear()
            self._executor.shutdown(wait=False, cancel_futures=True)
            self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="decision")

    def get(self, canonical_track_id: str) -> DecisionResult | None:
        with self._lock:
            return self._cache.get(canonical_track_id)

    def diagnostics(self) -> dict[str, int]:
        with self._lock:
            return {"generation_id": self.generation_id, "pending": len(self._pending), "submitted_count": self.submitted_count, "completed_count": self.completed_count, "dropped_queue_full_count": self.dropped_queue_full_count, "dropped_stale_count": self.dropped_stale_count}

    def close(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
