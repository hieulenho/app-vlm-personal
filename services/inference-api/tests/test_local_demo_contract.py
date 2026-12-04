import json
from pathlib import Path
import unittest

import yaml


ROOT = Path(__file__).parents[3]


class LocalDemoContractTests(unittest.TestCase):
    def test_compose_has_core_and_optional_qwen_services(self):
        compose = yaml.safe_load((ROOT / "deploy" / "docker-compose.local.yml").read_text())
        services = compose["services"]
        self.assertTrue({"vlm-model-init", "vlm-yolo", "vlm-tracking", "vlm-inference-api", "vlm-web"} <= services.keys())
        self.assertEqual(services["vlm-inference-api"]["depends_on"].keys(), {"vlm-yolo", "vlm-tracking"})
        self.assertEqual(services["vlm-qwen"]["profiles"], ["qwen"])
        self.assertEqual(services["vlm-model-init-qwen"]["profiles"], ["qwen"])
        self.assertEqual(services["vlm-model-init"]["environment"]["SKIP_VLM_DOWNLOAD"], "1")

    def test_local_env_is_template_only(self):
        env = (ROOT / ".env.local.example").read_text()
        self.assertIn("VLM_MEMORY_ENABLED=false", env)
        self.assertIn("VLM_STRICT_LOCAL_WEIGHTS=true", env)
        self.assertNotIn("password=", env.lower())

    def test_audit_declares_hardware_boundary(self):
        audit = (ROOT / "docs" / "local" / "LOCAL_DEMO_AUDIT.md").read_text()
        self.assertIn("HARDWARE_REQUIRED", audit)
        self.assertIn("getDisplayMedia", audit)


if __name__ == "__main__":
    unittest.main()
