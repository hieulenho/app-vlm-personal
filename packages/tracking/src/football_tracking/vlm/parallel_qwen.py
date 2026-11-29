"""Bounded tensor batches: each tracked object has its own prompt and images."""

import time
from pathlib import Path

from football_tracking.vlm.model_loader import first_model_device
from football_tracking.vlm.quantization import normalize_quantization


def _generate(session, config, jobs):
    import torch

    from football_tracking.vlm.qwen_runner import _build_user_content

    started = time.perf_counter()
    messages = [
        [
            {
                "role": "user",
                "content": _build_user_content(
                    job["prompt"],
                    [Path(p) for p in job["image_paths"]],
                    job.get("image_labels", []),
                    image_min_pixels=config.image_min_pixels,
                    image_max_pixels=config.image_max_pixels,
                ),
            }
        ]
        for job in jobs
    ]
    processor = session.processor
    original_padding = processor.tokenizer.padding_side
    inputs = generated = trimmed = None
    try:
        processor.tokenizer.padding_side = "left"
        texts = [
            processor.apply_chat_template(row, tokenize=False, add_generation_prompt=True)
            for row in messages
        ]
        images, videos = session.process_vision_info(messages, image_patch_size=16)
        inputs = processor(
            text=texts,
            images=images,
            videos=videos,
            padding=True,
            do_resize=False,
            return_tensors="pt",
        ).to(first_model_device(session.model))
        kwargs = {"max_new_tokens": config.max_new_tokens, "do_sample": config.do_sample}
        if config.do_sample:
            kwargs["temperature"] = config.temperature
        with torch.inference_mode():
            generated = session.model.generate(**inputs, **kwargs)
        trimmed = [
            output[len(source) :]
            for source, output in zip(inputs.input_ids, generated, strict=True)
        ]
        answers = processor.batch_decode(
            trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
        )
    finally:
        processor.tokenizer.padding_side = original_padding
        del inputs, generated, trimmed
    elapsed = time.perf_counter() - started
    return [
        {
            "status": "ok",
            "batch_id": job["batch_id"],
            "model_id": config.model_id,
            "quantization": normalize_quantization(config.quantization),
            "torch_dtype": config.torch_dtype,
            "image_count": len(job["image_paths"]),
            "image_labels": job.get("image_labels", []),
            "inference_seconds": elapsed,
            "tensor_batch_size": len(jobs),
            "answer": answer,
        }
        for job, answer in zip(jobs, answers, strict=True)
    ]


def run_parallel(session, config, jobs, *, max_batch_size=4):
    """Keep identity, ordering and checkpoints independent across batch members."""
    import torch

    from football_tracking.vlm.qwen_runner import (
        QwenRunnerError,
        _job_fingerprint,
        _model_signature,
        _peak_cuda_memory,
        _read_cached_batch,
        _safe_batch_id,
        _write_cached_batch,
    )

    if not jobs or not 1 <= max_batch_size <= 8:
        raise QwenRunnerError("Provide jobs and a tensor batch size in [1, 8].")
    if session.model is None or _model_signature(config) != _model_signature(session.config):
        raise QwenRunnerError("Open a matching Qwen session before inference.")
    started = time.perf_counter()
    cache_dir = Path(config.output_dir) / "model_batch_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    results, pending, resumed, calls = [None] * len(jobs), [], 0, 0
    for index, job in enumerate(jobs):
        if not str(job.get("prompt", "")).strip() or not job.get("batch_id"):
            raise QwenRunnerError("Each job needs a prompt and batch_id.")
        paths = [Path(p) for p in job.get("image_paths", [])]
        labels = job.get("image_labels", [])
        if labels and len(labels) != len(paths):
            raise QwenRunnerError("image_labels must match image_paths.")
        fingerprint = _job_fingerprint(
            config,
            prompt=job["prompt"],
            image_paths=paths,
            image_labels=labels,
            batch_id=job["batch_id"],
        )
        path = cache_dir / f"{_safe_batch_id(job['batch_id'])}.json"
        cached = _read_cached_batch(path, fingerprint)
        if cached is not None:
            results[index] = cached
            resumed += 1
        else:
            pending.append((index, job, path, fingerprint))

    def infer(chunk):
        nonlocal calls
        try:
            rows = _generate(session, config, [item[1] for item in chunk])
            calls += 1
        except torch.cuda.OutOfMemoryError:
            if len(chunk) == 1:
                raise
            rows = None
        # Leave the exception handler before retrying: its traceback can hold
        # failed CUDA tensors alive even after empty_cache().
        if rows is None:
            torch.cuda.empty_cache()
            middle = len(chunk) // 2
            infer(chunk[:middle])
            infer(chunk[middle:])
            return
        for (index, _job, path, fingerprint), row in zip(chunk, rows, strict=True):
            results[index] = row
            _write_cached_batch(path, fingerprint, row)

    for start in range(0, len(pending), max_batch_size):
        infer(pending[start : start + max_batch_size])
    session.call_count += 1
    return {
        "status": "ok",
        "model_id": config.model_id,
        "quantization": config.quantization,
        "torch_dtype": config.torch_dtype,
        "batch_count": len(results),
        "resumed_batch_count": resumed,
        "generation_call_count": calls,
        "image_count": sum(row["image_count"] for row in results),
        "timing": {
            "inference_seconds": time.perf_counter() - started,
            "session_call_index": session.call_count,
        },
        "cuda_memory": _peak_cuda_memory(),
        "batches": results,
    }
