import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "packages" / "tracking" / "src"))
sys.path.insert(0, str(ROOT / "services" / "inference-api"))

from football_tracking.data.schemas import BoundingBoxXYXY
from football_tracking.tracking.identity_resolver import IdentityResolver
from football_tracking.tracking.schemas import TrackOutput


def track(frame, raw_id, x1, y1, x2, y2, class_id=2, name="car"):
    return TrackOutput.from_xyxy(
        frame_index=frame,
        sequence_name="test",
        track_id=raw_id,
        bbox_xyxy=BoundingBoxXYXY(x1, y1, x2, y2),
        confidence=0.9,
        class_id=class_id,
        class_name=name,
        metadata={"raw_track_id": raw_id},
    )


class IdentityResolverTests(unittest.TestCase):
    def test_short_gap_reattaches_same_canonical_identity(self):
        resolver = IdentityResolver(reattach_window_frames=10, min_match_score=0.55)
        first = resolver.update([track(1, 7, 100, 100, 200, 200)], 1, image_width=1000, image_height=1000)
        self.assertEqual(first[0].track_id, 7)
        resolver.update([], 2, image_width=1000, image_height=1000)
        returned = resolver.update([track(3, 12, 105, 105, 205, 205)], 3, image_width=1000, image_height=1000)
        self.assertEqual(returned[0].track_id, 7)
        self.assertEqual(returned[0].metadata["raw_track_id"], 12)
        self.assertEqual(returned[0].metadata["identity_status"], "reattached")

    def test_distant_candidate_gets_new_identity(self):
        resolver = IdentityResolver(reattach_window_frames=10, min_match_score=0.55)
        resolver.update([track(1, 7, 100, 100, 200, 200)], 1, image_width=1000, image_height=1000)
        resolver.update([], 2, image_width=1000, image_height=1000)
        returned = resolver.update([track(3, 12, 800, 800, 900, 900)], 3, image_width=1000, image_height=1000)
        self.assertNotEqual(returned[0].track_id, 7)
        self.assertEqual(returned[0].metadata["identity_status"], "new")

    def test_vehicle_class_flips_are_compatible_but_person_is_not(self):
        resolver = IdentityResolver(reattach_window_frames=10, min_match_score=0.55)
        resolver.update([track(1, 7, 100, 100, 200, 200, 2, "car")], 1, image_width=1000, image_height=1000)
        resolver.update([], 2, image_width=1000, image_height=1000)
        bus = resolver.update([track(3, 12, 105, 105, 205, 205, 5, "bus")], 3, image_width=1000, image_height=1000)
        self.assertEqual(bus[0].track_id, 7)
        resolver.update([], 4, image_width=1000, image_height=1000)
        person = resolver.update([track(5, 20, 110, 110, 210, 210, 0, "person")], 5, image_width=1000, image_height=1000)
        self.assertNotEqual(person[0].track_id, 7)

    def test_raw_id_change_preserves_session_scoped_canonical_id(self):
        resolver = IdentityResolver(session_id="session-a", reattach_window_frames=10, min_match_score=0.55)
        first = resolver.update([track(1, 7, 100, 100, 200, 200)], 1, image_width=1000, image_height=1000)[0]
        resolver.update([], 2, image_width=1000, image_height=1000)
        returned = resolver.update([track(3, 12, 105, 105, 205, 205)], 3, image_width=1000, image_height=1000)[0]
        self.assertEqual(first.metadata["canonical_track_id"], returned.metadata["canonical_track_id"])
        self.assertEqual(returned.metadata["canonical_track_id"], "session-a:t1")
        self.assertIsNone(returned.metadata["persistent_object_id"])

    def test_sessions_have_distinct_canonical_namespaces(self):
        left = IdentityResolver(session_id="session-a")
        right = IdentityResolver(session_id="session-b")
        left_track = left.update([track(1, 1, 10, 10, 20, 20)], 1)[0]
        right_track = right.update([track(1, 1, 10, 10, 20, 20)], 1)[0]
        self.assertNotEqual(left_track.metadata["canonical_track_id"], right_track.metadata["canonical_track_id"])

    def test_reset_prevents_cross_scene_reattachment(self):
        resolver = IdentityResolver(reattach_window_frames=10, min_match_score=0.55)
        resolver.update([track(1, 7, 100, 100, 200, 200)], 1, image_width=1000, image_height=1000)
        resolver.reset()
        returned = resolver.update([track(2, 12, 105, 105, 205, 205)], 1, image_width=1000, image_height=1000)
        self.assertEqual(returned[0].metadata["identity_status"], "new")


if __name__ == "__main__":
    unittest.main()
