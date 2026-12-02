"""Bounded asynchronous semantic orchestration."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor, Future
import threading
import time
from typing import Callable
from .contracts import SemanticProviderRequest, SemanticProviderResult, ReasonCode
from .router import HybridSemanticRouter

class AsyncSemanticOrchestrator:
    def __init__(self, router: HybridSemanticRouter, max_in_flight: int = 2):
        self.router=router; self.max_in_flight=max_in_flight; self.lock=threading.RLock(); self.executor=ThreadPoolExecutor(max_workers=1); self.pending={}; self.cache={}; self.generation_id=0; self.submitted_count=0; self.dropped_queue_full_count=0; self.dropped_stale_count=0
    def submit(self, request: SemanticProviderRequest, callback: Callable[[SemanticProviderResult],None]|None=None) -> Future|None:
        with self.lock:
            if len(self.pending) >= self.max_in_flight or request.canonical_track_id in self.pending:
                self.dropped_queue_full_count+=1; return None
            future=self.executor.submit(self.router.execute, request); self.pending[request.canonical_track_id]=future; self.submitted_count+=1
            def done(completed):
                with self.lock:
                    self.pending.pop(request.canonical_track_id,None)
                    if request.generation_id != self.generation_id: self.dropped_stale_count+=1; return
                    try: result=completed.result()
                    except Exception: return
                    self.cache[request.canonical_track_id]=result
                if callback: callback(result)
            future.add_done_callback(done); return future
    def reset(self):
        with self.lock:
            self.generation_id+=1; self.pending.clear(); self.cache.clear(); self.executor.shutdown(wait=False,cancel_futures=True); self.executor=ThreadPoolExecutor(max_workers=1)
    def close(self): self.executor.shutdown(wait=False,cancel_futures=True)
