import os
import unittest
from unittest.mock import patch

from app.utils.image_utils import read_image_from_bytes
from app.utils.source_validation import validate_capture_source, validate_stream_source


class Rc1SecurityHelperTests(unittest.TestCase):
    def test_stream_rejects_file_and_metadata_sources(self):
        for value in ("file:///etc/passwd", "/etc/passwd", "http://169.254.169.254/latest"):
            with self.assertRaises(ValueError):
                validate_stream_source(value)

    def test_stream_requires_explicit_allowlist_for_private_hosts(self):
        with self.assertRaises(ValueError):
            validate_stream_source("http://example.test/live")
        with patch.dict(os.environ, {"VLM_STREAM_ALLOWED_HOSTS": "example.test"}):
            self.assertEqual(validate_stream_source("https://example.test/live"), "https://example.test/live")

    def test_capture_accepts_bounded_camera_indices(self):
        self.assertEqual(validate_capture_source("0"), 0)
        with self.assertRaises(ValueError):
            validate_capture_source("10")

    def test_image_byte_limit_is_enforced_before_decode(self):
        with self.assertRaises(ValueError):
            read_image_from_bytes(b"not-an-image", max_bytes=2)


if __name__ == "__main__":
    unittest.main()
