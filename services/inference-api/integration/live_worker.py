"""Persistent, warmed Qwen worker with a bounded, fresh queue and cancellation."""
import argparse
from contextlib import nullcontext
from dataclasses import replace
import json
import os
from pathlib import Path
import sys
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from integration.files import read_json, write_json
from integration.compact_labels import compact_jobs, expand_answers
from integration import live_policy


class InferenceCancelled(BaseException):
    pass


class ObsoleteBatch(BaseException):
    """Stop generation without caching or publishing an incomplete answer."""


class ActiveBatchGuard:
    """Cancel only when every member has departed for a short grace period.

    Missing/temporarily unreadable snapshots are not proof of departure. The
    grace period also tolerates a short detection gap or publication race.
    """

    def __init__(self, directory, track_ids, *, clock=time.monotonic, reader=read_json,
                 poll_seconds=.2, grace_seconds=2., cut_grace_seconds=.2):
        self.directory, self.track_ids = directory, set(track_ids)
        self.clock, self.reader = clock, reader
        self.poll_seconds, self.grace_seconds = poll_seconds, grace_seconds
        self.cut_grace_seconds = cut_grace_seconds
        self.next_poll = 0.
        self.missing_since = None
        self.cancelled = False
        self.scene = None

    def obsolete(self):
        now = self.clock()
        if not self.track_ids or now < self.next_poll:
            return self.cancelled
        self.next_poll = now + self.poll_seconds
        state = self.reader(self.directory / "tracks.json")
        if not state or "detections" not in state:
            self.missing_since = None
            return False
        # A paused/unresponsive producer must not cancel a batch from stale data.
        updated = state.get("updated_at")
        if updated is not None and time.time() - updated > 1.:
            self.missing_since = None
            return False
        active = {row["track_id"] for row in state["detections"]}
        scenes = {row.get("metadata", {}).get("shot_index") for row in state["detections"]}
        scenes.discard(None)
        if self.scene is None and len(scenes) == 1:
            self.scene = next(iter(scenes))
        scene_changed = bool(scenes and self.scene is not None and self.scene not in scenes)
        if self.track_ids & active:
            self.missing_since = None
        elif self.missing_since is None:
            self.missing_since = now
        elif now - self.missing_since >= (self.cut_grace_seconds if scene_changed else self.grace_seconds):
            self.cancelled = True
        return self.cancelled


def expire_obsolete_claims(directory):
    """The one worker owns processing; the producer only owns pending."""
    expired = directory / "semantic_queue/expired"
    expired.mkdir(parents=True, exist_ok=True)
    count = 0
    for path in (directory / "semantic_queue/processing").glob("*.json"):
        event = read_json(path)
        event["inference_cancel_reason"] = "all_batch_tracks_departed"
        write_json(path, event)
        path.replace(expired / path.name)
        count += 1
    return count


def prune_pending(directory, *, now=None, max_age=6., claim_lock=None):
    """Producer and worker may race: tolerate a producer claiming/replacing a file."""
    now = time.time() if now is None else now
    state = read_json(directory / "tracks.json")
    frame = state.get("frame_id", 0)
    fps = state.get("source_fps") or 30  # Scheduling fallback; never report it as a measured source FPS.
    # Spend GPU work on visible identities. A brief grace period tolerates one
    # missed detection, while avoiding a whole second of already-departed jobs.
    grace = max(1, round(fps * .2)) if "detections" in state else max(1, fps)
    active = {row["track_id"] for row in state.get("history", [])
              if frame - row.get("frame_index", 0) <= grace}
    active.update(row["track_id"] for row in state.get("detections", []))
    expired = directory / "semantic_queue/expired"
    expired.mkdir(parents=True, exist_ok=True)
    for path in (directory / "semantic_queue/pending").glob("*.json"):
        # Expiration competes with producer refresh just like a worker claim.
        # Use the same native ownership lock around both read and rename.
        with claim_lock(path) if claim_lock else nullcontext(True) as acquired:
            if not acquired:
                continue
            event = read_json(path)
            if not event:
                continue
            if event.get("track_id") not in active or now - event.get("created_unix_seconds", 0) > max_age:
                try:
                    path.replace(expired / path.name)
                except (FileNotFoundError, PermissionError):
                    pass


def run(root, directory, parent_pid):
    sys.path.insert(0, str(root / "src"))
    os.environ["FOOTBALL_TRACKING_ROOT"] = str(root)
    import cv2
    import numpy as np
    import torch
    # Small CPU operations in autoregressive decoding should not compete with
    # the tracker through the default, large OpenMP thread pool.
    torch.set_num_threads(live_policy.CPU_THREADS)
    torch.set_num_interop_threads(1)
    cv2.setNumThreads(1)
    from transformers import StoppingCriteria, StoppingCriteriaList
    from football_tracking.adaptive_tracking import semantic_queue
    from football_tracking.vlm.config import load_vlm_tracking_config
    from football_tracking.vlm.qwen_runner import QwenVlmBatchSession
    from integration.reference_evidence import reference_batching
    import importlib.util
    spec = importlib.util.spec_from_file_location("tracking_worker_lifecycle", root / "scripts/runtime/run_realtime_semantic_worker.py")
    lifecycle = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lifecycle)
    request = read_json(directory / "request.json")
    import yaml
    qwen_yaml = directory / "qwen.yaml"
    if qwen_yaml.is_file():
        qwen_payload = yaml.safe_load(qwen_yaml.read_text(encoding="utf-8")) or {}
        qwen_payload.setdefault("model", {}).update(
            model_id=live_policy.MODEL_ID,
            quantization=live_policy.QUANTIZATION,
            torch_dtype=live_policy.TORCH_DTYPE,
            image_max_pixels=live_policy.IMAGE_MAX_PIXELS,
            max_new_tokens=live_policy.MAX_NEW_TOKENS,
        )
        qwen_yaml.write_text(yaml.safe_dump(qwen_payload, sort_keys=False), encoding="utf-8")
    config = load_vlm_tracking_config(qwen_yaml, overrides={"run_model": True,
                                       "model_id": live_policy.MODEL_ID,
                                       "quantization": live_policy.QUANTIZATION,
                                       "torch_dtype": live_policy.TORCH_DTYPE,
                                       "image_max_pixels": live_policy.IMAGE_MAX_PIXELS})
    started = time.monotonic()
    processed = failed = calls = obsolete_batches = obsolete_events = 0
    latency = None
    batch_seconds_total = 0.0
    batch_count = 0
    active_guard = None
    active_jobs = None

    def stopped():
        return ((directory / "semantic_stop").exists() or (directory / "stop").exists()
                or not lifecycle._process_is_alive(parent_pid))

    def status(value, **extra):
        write_json(directory / "worker_status.json", {"status": value, "pid": os.getpid(),
                   "updated_unix_seconds": time.time(), "processed_event_count": processed,
                   "last_inference_seconds": latency, "quantization": config.quantization,
                   "last_batch_seconds": latency,
                   "mean_batch_seconds": batch_seconds_total / batch_count if batch_count else None,
                   "batch_count": batch_count, "qwen_call_count": calls,
                   "cpu_threads": torch.get_num_threads(),
                   "model_id": config.model_id, "obsolete_batch_count": obsolete_batches,
                   "obsolete_event_count": obsolete_events,
                   "format_enforced": live_policy.CONSTRAIN_LABEL_FORMAT,
                   "tensor_batch_size": live_policy.TENSOR_BATCH_SIZE, **extra})

    class StopGeneration(StoppingCriteria):
        def __call__(self, input_ids, scores, **kwargs):
            return stopped() or (active_guard is not None and active_guard.obsolete())

    status("loading_qwen")
    try:
        with QwenVlmBatchSession(config) as session:
            enforcer = None
            if live_policy.CONSTRAIN_LABEL_FORMAT:
                try:
                    from integration.label_format import LabelFormatEnforcer
                    enforcer = LabelFormatEnforcer(session.processor.tokenizer)
                except Exception as enf_exc:
                    print(f"[live_worker] Format enforcer unavailable ({enf_exc}), continuing without token filter.", flush=True)
                    enforcer = None
            generate = session.model.generate
            def cancellable_generate(*args, **kwargs):
                kwargs["stopping_criteria"] = StoppingCriteriaList([*kwargs.get("stopping_criteria", []), StopGeneration()])
                if enforcer is not None and active_jobs:
                    kwargs["prefix_allowed_tokens_fn"] = enforcer.prefix_for_jobs(active_jobs)
                result = generate(*args, **kwargs)
                if stopped():
                    raise InferenceCancelled
                if active_guard is not None and active_guard.cancelled:
                    raise ObsoleteBatch
                return result
            session.model.generate = cancellable_generate

            def runner(batch_config, jobs):
                nonlocal active_guard, active_jobs
                if stopped():
                    raise InferenceCancelled
                warming = jobs[0].get("batch_id") == "warmup"
                # Native tensor batching keeps allocations between calls and
                # releases them only when needed for its OOM split/retry.
                active_guard = None if warming else ActiveBatchGuard(directory, [job["track_id"] for job in jobs])
                active_jobs = None if warming else jobs
                if active_guard is not None:
                    active_guard.obsolete()  # Establish the source scene before prefill.
                try:
                    result = session.run_parallel(replace(batch_config, max_new_tokens=3 if warming else live_policy.MAX_NEW_TOKENS,
                                                image_max_pixels=live_policy.IMAGE_MAX_PIXELS), jobs,
                                                max_batch_size=live_policy.TENSOR_BATCH_SIZE)
                finally:
                    active_guard = None
                    active_jobs = None
                if stopped():
                    raise InferenceCancelled
                if warming:
                    return result
                rows = []
                for batch, job in zip(result["batches"], jobs, strict=True):
                    try:
                        rows.extend(expand_answers({"batches": [batch]}, [job])["batches"])
                    except (ValueError, KeyError, TypeError) as exc:
                        # Reject only this ID, never discard valid neighbours in the batch.
                        rows.append({**batch, "raw_compact_answer": batch.get("answer"),
                                     "compact_error": str(exc), "answer": json.dumps({"track_predictions": []})})
                return {**result, "batches": rows}

            # Initialize GPU kernels and compile format-enforcer DFA before opening the stream.
            warmup = directory / "qwen_warmup.jpg"
            cv2.imwrite(str(warmup), np.full((live_policy.PANEL_HEIGHT, live_policy.PANEL_WIDTH, 3), 128, np.uint8))
            runner(replace(config, max_new_tokens=1), [{"batch_id": "warmup", "prompt": "Describe this image briefly.", "image_paths": [warmup]}])
            if enforcer is not None:
                try:
                    import yaml
                    task_cfg = yaml.safe_load((root / "configs/tasks" / request.get("profile", "traffic_realtime.yaml")).read_text(encoding="utf-8")).get("semantic", {})
                    with compact_jobs(semantic_queue):
                        dummy_job = semantic_queue._qwen_job({"event_id": "warmup_dfa", "track_id": 1, "frame_index": 1,
                                                              "crop_path": str(warmup), "semantic_task": task_cfg})
                    enforcer.prefix_for_jobs([dummy_job])
                except Exception:
                    pass
            (directory / "worker_ready").touch()
            status("ready", warmup_seconds=time.monotonic() - started)
            context = reference_batching(semantic_queue) if request["profile"] == "traffic_reference.yaml" else nullcontext()
            with context, compact_jobs(semantic_queue):
                while not stopped():
                    prune_pending(directory, claim_lock=semantic_queue._pending_event_lock)
                    if not any((directory / "semantic_queue/pending").glob("*.json")) or (directory / "pause").exists():
                        status("waiting_for_events")
                        time.sleep(.02)
                        continue
                    status("processing")
                    before = time.monotonic()
                    try:
                        result = semantic_queue.process_semantic_queue(
                            queue_dir=directory / "semantic_queue", vlm_config_path=directory / "qwen.yaml",
                            semantic_output=directory / "semantic_cache.json", memory_path=directory / "semantic_memory.json",
                            max_events=live_policy.TENSOR_BATCH_SIZE, group_events=False, max_group_images=1, runner=runner)
                    except ObsoleteBatch:
                        obsolete_batches += 1
                        obsolete_events += expire_obsolete_claims(directory)
                        continue
                    if result.get("qwen_call_count", 0):
                        latency = time.monotonic() - before
                        batch_seconds_total += latency
                        batch_count += 1
                    processed += result.get("processed_event_count", 0)
                    failed += result.get("failed_event_count", 0)
                    calls += result.get("qwen_call_count", 0)
                    if result.get("status") in {"idle", "waiting_for_evidence"}:
                        time.sleep(.02)
    except InferenceCancelled:
        pass
    finally:
        if stopped():
            cancelled = directory / "semantic_queue/cancelled"
            cancelled.mkdir(parents=True, exist_ok=True)
            for bucket in ("pending", "processing"):
                for path in (directory / "semantic_queue" / bucket).glob("*.json"):
                    try:
                        path.replace(cancelled / path.name)
                    except (FileNotFoundError, PermissionError):
                        pass
        status("stopped")
        write_json(directory / "worker_report.json", {"mode": "live", "quantization": config.quantization, "processed_event_count": processed,
                   "model_id": config.model_id, "obsolete_batch_count": obsolete_batches,
                   "obsolete_event_count": obsolete_events,
                   "format_enforced": live_policy.CONSTRAIN_LABEL_FORMAT,
                   "failed_event_count": failed, "qwen_call_count": calls, "elapsed_seconds": time.monotonic() - started,
                   "remaining_event_count": len(list((directory / "semantic_queue/pending").glob("*.json"))),
                   "last_inference_seconds": latency, "last_batch_seconds": latency,
                   "mean_batch_seconds": batch_seconds_total / batch_count if batch_count else None,
                   "batch_count": batch_count})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tracking-root", type=Path, required=True)
    parser.add_argument("--session-dir", type=Path, required=True)
    parser.add_argument("--parent-pid", type=int, required=True)
    args = parser.parse_args()
    try:
        run(args.tracking_root, args.session_dir, args.parent_pid)
    except Exception as exc:
        traceback.print_exc()
        write_json(args.session_dir / "status.json", {"status": "failed", "error": str(exc)})
        raise
