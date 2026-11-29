import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.inference_config import configured_model_ids, profile_for_request, resolve_profile


class InferenceConfigTests(unittest.TestCase):
    def test_existing_variants_resolve_provider_settings(self):
        two_b = resolve_profile("vlm_qwen2b")
        four_b = resolve_profile("vlm_qwen4b")
        self.assertEqual(two_b.model_id, "Qwen/Qwen3-VL-2B-Instruct")
        self.assertEqual(two_b.quantization, "none")
        self.assertEqual(four_b.model_id, "Qwen/Qwen3-VL-4B-Instruct")
        self.assertEqual(four_b.quantization, "8bit")

    def test_deployment_can_replace_checkpoint_without_code_changes(self):
        with patch.dict(
            os.environ,
            {
                "VLM_MODEL_ID_4B": "some/provider-model",
                "VLM_QUANTIZATION_4B": "none",
                "VLM_TORCH_DTYPE_4B": "bfloat16",
            },
            clear=False,
        ):
            profile = profile_for_request({"variant": "vlm_qwen4b"})
            self.assertEqual(profile.model_id, "some/provider-model")
            self.assertEqual(profile.quantization, "none")
            self.assertEqual(profile.torch_dtype, "bfloat16")

    def test_legacy_model_id_is_only_an_alias_for_configured_profile(self):
        profile = profile_for_request({"model_id": "Qwen/Qwen3-VL-4B-Instruct"})
        self.assertEqual(profile.variant, "vlm_qwen4b")
        with self.assertRaises(ValueError):
            profile_for_request({"model_id": "unconfigured/model"})

    def test_initializer_sees_both_profile_checkpoints(self):
        self.assertEqual(
            configured_model_ids(),
            ["Qwen/Qwen3-VL-2B-Instruct", "Qwen/Qwen3-VL-4B-Instruct"],
        )


if __name__ == "__main__":
    unittest.main()
