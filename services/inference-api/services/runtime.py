"""Runtime construction shared by the split detector and tracker services."""

from __future__ import annotations

import os
from pathlib import Path
import sys
from typing import Any


def tracking_root() -> Path:
    candidates = [
        os.environ.get("FOOTBALL_TRACKING_ROOT"),
        os.environ.get("TRACKING_ROOT"),
        "/opt/tracking",
    ]
    # The source tree is /app in split images and has no repository-level
    # packages/tracking parent. Compute the development fallback lazily.
    runtime_file = Path(__file__).resolve()
    if len(runtime_file.parents) > 3:
        source_fallback = runtime_file.parents[3] / "packages" / "tracking"
        if source_fallback.is_dir():
            candidates.append(str(source_fallback))
    for value in candidates:
        if not value:
            continue
        root = Path(value)
        if (root / "src" / "football_tracking").is_dir() and (root / "configs" / "tasks").is_dir():
            root = root.resolve()
            src = str(root / "src")
            if src not in sys.path:
                sys.path.insert(0, src)
            os.environ["FOOTBALL_TRACKING_ROOT"] = str(root)
            return root
    raise RuntimeError("Could not locate the football-tracking runtime")


def build_tracking_config(profile_name: str | None = None) -> tuple[Any, Any, Path]:
    profile_name = profile_name or os.environ.get("VLM_PROFILE", "traffic_realtime.yaml")
    """Create the same resolved task/tracking config used by the legacy engine."""
    root = tracking_root()
    from football_tracking.task_pipeline.builder import write_task_runtime
    from football_tracking.task_pipeline.config import load_task_pipeline_config
    from football_tracking.tracking.pipeline import load_tracking_config

    profile = root / "configs" / "tasks" / profile_name
    task = load_task_pipeline_config(profile)
    output_dir = Path(os.environ.get("SPLIT_RUNTIME_DIR", "/app/data/split-runtime"))
    output_dir.mkdir(parents=True, exist_ok=True)
    generated = write_task_runtime(
        config=task,
        output_dir=output_dir,
        output_video=output_dir / "split-tracking.mp4",
        device=os.environ.get("VLM_DEVICE", "auto"),
        overwrite=True,
    )
    config = load_tracking_config(generated["tracking_config"])
    return task, config, root


def resolve_checkpoint(config: Any, root: Path) -> tuple[Path | str, str]:
    from football_tracking.tracking.checkpoint_resolver import (
        identify_checkpoint_type,
        resolve_detector_checkpoint,
    )

    model = config.model
    filename = Path(str(model.get("checkpoint", "yolo26n.pt"))).name
    candidates = [
        Path(os.environ.get("YOLO_MODELS_DIR", "/models/yolo")) / filename,
        root / filename,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve(), identify_checkpoint_type(candidate)
    checkpoint = resolve_detector_checkpoint(model, config.project_root)
    return checkpoint.checkpoint, checkpoint.checkpoint_type
