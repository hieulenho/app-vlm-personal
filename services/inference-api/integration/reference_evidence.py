"""Apply reference batching only to worker-owned, in-memory event dictionaries."""
from contextlib import contextmanager
from functools import wraps


def prepare_reference_event(event: dict) -> bool:
    """Exclude an already-untrusted hint without touching the producer's files."""
    proposal = event.get("fast_semantic_proposal") or {}
    threshold = float((event.get("semantic_task") or {}).get("fast_label_hint_threshold", .65))
    if (proposal.get("class_label") not in {None, "", "unknown"}
            and 0 < float(proposal.get("confidence", 0)) < threshold):
        event["reference_batching"] = {"policy": "grouped_without_weak_hint", "original_proposal": proposal}
        event["fast_semantic_proposal"] = {**proposal, "class_label": None}
        return True
    return False


@contextmanager
def reference_batching(queue_module):
    """Normalize local events after the upstream worker has claimed its files.

    Never rename/rewrite pending or processing files: the producer reads and
    replaces them concurrently. Its extra claim was the source of WinError 32.
    The worker persists the audit copy in its normal processed-event output.
    """
    names = ("_requires_focused_qwen_inference", "_qwen_job", "_qwen_group_job")
    originals = {name: getattr(queue_module, name) for name in names}

    def wrap(function, grouped):
        @wraps(function)
        def normalized(event_or_events, *args, **kwargs):
            for event in event_or_events if grouped else [event_or_events]:
                prepare_reference_event(event)
            return function(event_or_events, *args, **kwargs)
        return normalized

    try:
        for name, function in originals.items():
            setattr(queue_module, name, wrap(function, name == "_qwen_group_job"))
        yield
    finally:
        for name, function in originals.items():
            setattr(queue_module, name, function)
