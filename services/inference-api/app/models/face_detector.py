"""Compatibility wrapper for the shared YOLO object detector.

Face-specific detection is not part of the traffic inference API.  This module
remains importable for older integrations while using the same generic detector
implementation as the rest of the service.
"""

from .object_detector import YoloObjectDetector


class FaceDetector(YoloObjectDetector):
    """Legacy import wrapper around :class:`YoloObjectDetector`."""

    pass
