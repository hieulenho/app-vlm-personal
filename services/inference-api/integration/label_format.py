"""Filter generation tokens to the job's declared flat label-array contract."""
import json
import importlib.util
from pathlib import Path
import re
import sys


def _try_enable_local_enforcer() -> bool:
    candidates = [
        Path(__file__).resolve().parents[1] / ".tools/format-enforcer",
    ]
    for cand in candidates:
        if cand.is_dir() and str(cand) not in sys.path:
            sys.path.append(str(cand))
    return all(importlib.util.find_spec(name) is not None for name in ("lmformatenforcer", "interegular"))


def check_available():
    if not _try_enable_local_enforcer():
        raise ValueError("Thiếu thư viện định dạng nhãn (lm-format-enforcer).")


def _format_library():
    check_available()
    try:
        from lmformatenforcer import RegexParser
        from lmformatenforcer.integrations.transformers import (
            build_token_enforcer_tokenizer_data,
            build_transformers_prefix_allowed_tokens_fn,
        )
    except ImportError as exc:
        raise RuntimeError("Missing live label-format dependencies; install lm-format-enforcer.") from exc
    return RegexParser, build_token_enforcer_tokenizer_data, build_transformers_prefix_allowed_tokens_fn


class LabelFormatEnforcer:
    """Reuse tokenizer preprocessing, with independent parser states per generation."""

    def __init__(self, tokenizer):
        self._parser, build_data, self._build_prefix = _format_library()
        self._tokenizer_data = build_data(tokenizer)
        self._parsers = {}

    @staticmethod
    def choices_for_jobs(jobs):
        if not jobs:
            raise ValueError("Label formatting requires at least one job.")
        choices = {key: [] for key in ("bases", "subtypes", "colors")}
        for job in jobs:
            declared = job.get("label_choices")
            if not isinstance(declared, dict):
                raise ValueError("Each model job must declare its label choices.")
            for key in choices:
                labels = declared.get(key)
                if (not isinstance(labels, (list, tuple)) or not labels
                        or any(not isinstance(label, str) or not label for label in labels)):
                    raise ValueError(f"Invalid {key} choices for model job.")
                choices[key].extend(labels)
        return {key: list(dict.fromkeys(["unknown", *labels])) for key, labels in choices.items()}

    @staticmethod
    def pattern_for_jobs(jobs):
        choices = LabelFormatEnforcer.choices_for_jobs(jobs)
        def enum(labels):
            return "(" + "|".join(re.escape(json.dumps(label)) for label in labels) + ")"
        whitespace = r"[ \t\r\n]{0,2}"
        confidence = r"(0(\.[0-9]{1,2})?|1(\.0{1,2})?)"
        fields = [enum(choices[key]) for key in ("bases", "subtypes", "colors")]
        fields.extend([confidence, confidence])
        return whitespace + r"\[" + whitespace + (whitespace + "," + whitespace).join(fields) + whitespace + r"\]" + whitespace

    def prefix_for_jobs(self, jobs):
        pattern = self.pattern_for_jobs(jobs)
        parser = self._parsers.get(pattern)
        if parser is None:
            parser = self._parser(pattern)
            self._parsers[pattern] = parser
        return self._build_prefix(self._tokenizer_data, parser)
