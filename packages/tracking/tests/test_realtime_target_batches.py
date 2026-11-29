from types import SimpleNamespace

import cv2
import numpy as np
import torch
from transformers import BatchEncoding

from football_tracking.adaptive_tracking.fast_semantics import _overlap_score
from football_tracking.adaptive_tracking.semantic_queue import (
    _build_evidence_panel,
    _semantic_detail_label,
)
from football_tracking.data.schemas import BoundingBoxXYXY
from football_tracking.vlm.parallel_qwen import run_parallel


def test_target_panel_excludes_unrelated_scene(tmp_path):
    scene = np.full((200, 400, 3), (0, 0, 255), np.uint8)
    crop = np.full((100, 80, 3), (255, 0, 0), np.uint8)
    path = tmp_path / "target.png"
    cv2.imwrite(str(path), crop)
    panel = _build_evidence_panel(
        scene, None, [{"crop_path": str(path)}], width=512, height=256, context_fraction=0
    )
    assert panel.shape == (256, 512, 3)
    assert (panel[:, :, 0] > 200).any()
    assert not ((panel[:, :, 2] > 200) & (panel[:, :, 0] < 20)).any()


def test_qwen_unknown_subtype_never_inherits_unverified_yoloe_or_color():
    label = _semantic_detail_label(
        {"class_label": "car", "fine_label": "unknown", "fine_accepted": False, "attributes": {}},
        base_label="blue SUV",
        fast_label="SUV",
        fast_color="blue",
    )
    assert label == "car"


def test_small_contained_neighbour_does_not_inherit_large_object_proposal():
    small = BoundingBoxXYXY(30, 30, 45, 45)
    big = BoundingBoxXYXY(0, 0, 100, 100)
    assert _overlap_score(small, big) < 0.1
    assert _overlap_score(big, big) == 1.0


def test_tensor_batch_preserves_identity_and_cached_member_order(tmp_path, monkeypatch):
    import football_tracking.vlm.qwen_runner as runner
    from football_tracking.vlm import parallel_qwen

    monkeypatch.setattr(parallel_qwen, "first_model_device", lambda _: torch.device("cpu"))
    monkeypatch.setattr(runner, "_peak_cuda_memory", lambda: {})
    calls = []

    class Processor:
        tokenizer = SimpleNamespace(padding_side="right")

        def apply_chat_template(self, messages, **kwargs):
            return messages[0]["content"][-1]["text"]

        def __call__(self, **kwargs):
            assert self.tokenizer.padding_side == "left"
            assert kwargs["text"] == ["target 17", "target 35"]
            return BatchEncoding(
                {
                    "input_ids": torch.tensor([[0, 17], [1, 35]]),
                    "attention_mask": torch.tensor([[0, 1], [1, 1]]),
                }
            )

        def batch_decode(self, rows, **kwargs):
            return [str(row.tolist()[0]) for row in rows]

    class Model:
        def generate(self, **kwargs):
            calls.append(1)
            return torch.cat([kwargs["input_ids"], torch.tensor([[117], [135]])], dim=1)

    config = SimpleNamespace(
        model_id="test",
        device="cpu",
        torch_dtype="float32",
        quantization="none",
        output_dir=tmp_path,
        max_new_tokens=10,
        image_min_pixels=100,
        image_max_pixels=1000,
        temperature=0.0,
        do_sample=False,
    )
    session = SimpleNamespace(
        config=config,
        model=Model(),
        processor=Processor(),
        call_count=0,
        process_vision_info=lambda messages, **kwargs: ([], None),
    )
    jobs = [{"batch_id": f"id{n}", "prompt": f"target {n}", "image_paths": []} for n in [17, 35]]
    result = run_parallel(session, config, jobs)
    assert [(b["batch_id"], b["answer"]) for b in result["batches"]] == [
        ("id17", "117"),
        ("id35", "135"),
    ]
    assert result["generation_call_count"] == 1
    assert session.processor.tokenizer.padding_side == "right"
    result = run_parallel(session, config, list(reversed(jobs)))
    assert [b["batch_id"] for b in result["batches"]] == ["id35", "id17"]
    assert result["resumed_batch_count"] == 2
    assert calls == [1]


    # A failed GPU batch must split without crossing object identities.
    config.output_dir = tmp_path / "oom-retry"
    attempts = []

    def limited_generate(session, config, chunk):
        attempts.append(len(chunk))
        if len(chunk) > 1:
            raise torch.cuda.OutOfMemoryError("simulated batch capacity")
        return [{"batch_id": chunk[0]["batch_id"], "answer": chunk[0]["prompt"],
                 "image_count": 0}]

    monkeypatch.setattr(parallel_qwen, "_generate", limited_generate)
    monkeypatch.setattr(torch.cuda, "empty_cache", lambda: None)
    result = run_parallel(session, config, jobs)
    assert attempts == [2, 1, 1]
    assert result["generation_call_count"] == 2
    assert [row["answer"] for row in result["batches"]] == ["target 17", "target 35"]
