"""Bounded, candidate-only asynchronous memory writes."""
from __future__ import annotations

from dataclasses import dataclass
import queue
import threading
import time
from typing import Callable


@dataclass(frozen=True)
class WriteReceipt:
    accepted: bool
    status: str
    idempotency_key: str


class AsyncMemoryWriteQueue:
    def __init__(self, writer: Callable[[object], None], *, maxsize: int = 64, max_retries: int = 2, backoff: float = 0.05) -> None:
        self._writer = writer
        self._queue: queue.Queue[tuple[str, object] | None] = queue.Queue(maxsize=maxsize)
        self._max_retries = max_retries
        self._backoff = backoff
        self._seen: set[str] = set()
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self.dropped_queue_full_count = 0
        self.failed_write_count = 0
        self.dead_letter_count = 0
        self._thread = threading.Thread(target=self._run, name="memory-writer", daemon=True)
        self._thread.start()

    def enqueue(self, operation: object, *, idempotency_key: str, verification_status: str = "unverified") -> WriteReceipt:
        if verification_status == "verified":
            return WriteReceipt(False, "verified_write_rejected", idempotency_key)
        with self._lock:
            if idempotency_key in self._seen:
                return WriteReceipt(False, "duplicate", idempotency_key)
            try:
                self._queue.put_nowait((idempotency_key, operation))
            except queue.Full:
                self.dropped_queue_full_count += 1
                return WriteReceipt(False, "dropped_queue_full", idempotency_key)
            self._seen.add(idempotency_key)
        return WriteReceipt(True, "queued", idempotency_key)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                item = self._queue.get(timeout=0.05)
            except queue.Empty:
                continue
            if item is None:
                self._queue.task_done()
                return
            key, operation = item
            success = False
            for attempt in range(self._max_retries + 1):
                try:
                    self._writer(operation)
                    success = True
                    break
                except Exception:
                    self.failed_write_count += 1
                    if attempt < self._max_retries:
                        time.sleep(self._backoff * (2**attempt))
            if not success:
                self.dead_letter_count += 1
            self._queue.task_done()

    def flush(self, timeout: float = 1.0) -> bool:
        deadline = time.monotonic() + timeout
        while self._queue.unfinished_tasks and time.monotonic() < deadline:
            time.sleep(0.005)
        return self._queue.unfinished_tasks == 0

    def close(self) -> None:
        self.flush()
        self._stop.set()
        try:
            self._queue.put_nowait(None)
        except queue.Full:
            return
        self._thread.join(timeout=1.0)
