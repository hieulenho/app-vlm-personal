from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from football_tracking.experiments.experiment_config import load_compare_trackers_config
from football_tracking.experiments.experiment_runner import _load_completed_sequence
from football_tracking.tracking.sequence_runner import SequenceSource


def test_experiment_resume_loads_compatible_sequence(tmp_path: Path) -> None:
    fixture_config = Path(__file__).parent / "fixtures" / "configs" / "cached_tracking.yaml"
    fixture_root = tmp_path / "mot_fixture"
    (fixture_root / "seqmaps").mkdir(parents=True)
    (fixture_root / "seqmaps" / "all.txt").write_text("name\nsequence_01\n", encoding="utf-8")
    fixture_config = tmp_path / "cached_tracking.yaml"
    fixture_config.write_text(
        """
experiment:
  name: fixture_resume
  seed: 42
  split: all
dataset:
  mot_root: MOT_ROOT
  seqmap: MOT_ROOT/seqmaps/all.txt
detections:
  cache_config: configs/legacy/football/detection_cache_yolo26m_all.yaml
  cache_root: outputs/detections/cache/fixture
  confidence_threshold: 0.10
trackers:
  - name: bytetrack
    config: configs/trackers/bytetrack_fast.yaml
evaluation:
  metrics: [HOTA]
output:
  root: outputs/fixture
  tracks_root: outputs/fixture/tracks
  metrics_root: outputs/fixture/metrics
  figures_root: outputs/fixture/figures
  videos_root: outputs/fixture/videos
runtime:
  resume: true
""".replace("MOT_ROOT", fixture_root.as_posix()),
        encoding="utf-8",
    )
    config = load_compare_trackers_config(
        fixture_config,
        overrides={"resume": True},
    )
    assert config.resume is True
    assert config.mot_root.is_dir()
    assert config.seqmap is not None and config.seqmap.is_file()
    spec = config.trackers[0]
    config = replace(
        config,
        tracks_root=tmp_path / "tracks",
        detection_cache_root=tmp_path / "cache",
    )
    source = SequenceSource(
        name="sequence_01",
        source_path=tmp_path / "sequence_01",
        source_type="mot",
        fps=30.0,
        width=640,
        height=480,
        frame_count=2,
    )
    cache_dir = config.detection_cache_root / config.split / source.name
    mot_path = config.tracks_root / spec.name / config.split / f"{source.name}.txt"
    metadata_path = mot_path.with_suffix(".metadata.json")
    mot_path.parent.mkdir(parents=True)
    mot_path.write_text(
        "1,7,10.000000,20.000000,30.000000,40.000000,0.900000,1,1.000000\n"
        "2,7,11.000000,20.000000,30.000000,40.000000,0.910000,1,1.000000\n",
        encoding="utf-8",
    )
    metadata_path.write_text(
        json.dumps(
            {
                "sequence": source.name,
                "tracker": spec.name,
                "tracker_config": str(spec.config),
                "cache_dir": str(cache_dir),
                "confidence_threshold": config.confidence_threshold,
                "frame_count": 2,
                "detection_count": 2,
                "emitted_track_count": 2,
                "tracker_seconds": 0.2,
                "frame_read_seconds": 0.1,
                "cache_read_seconds": 0.05,
                "mot_write_seconds": 0.01,
                "total_seconds": 0.36,
                "partial_sequence": False,
            }
        ),
        encoding="utf-8",
    )

    resumed = _load_completed_sequence(
        config,
        spec,
        source,
        cache_dir,
        mot_path,
        metadata_path,
    )

    assert resumed is not None
    summary, validation = resumed
    assert not validation.has_errors
    assert summary["resumed"] is True
    assert summary["track_ids"] == [7]
    assert summary["mot_write_seconds"] == 0.01
