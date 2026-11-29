"""Detect similar-colour view changes without treating motion/lighting as cuts."""

import cv2
import numpy as np

from football_tracking.adaptive_tracking.shot_sampling import OnlineShotChangeDetector


def images():
    rng = np.random.default_rng(26)
    first = cv2.GaussianBlur(
        rng.integers(20, 225, (180, 320, 3), dtype=np.uint8),
        (3, 3),
        0,
    )
    independent = cv2.GaussianBlur(
        rng.integers(20, 225, (180, 320, 3), dtype=np.uint8),
        (3, 3),
        0,
    )
    return first, independent


def red_light(image, amount=30):
    result = image.astype(np.int16)
    result[:, :, 2] += amount
    return np.clip(result, 0, 255).astype(np.uint8)


def test_similar_colour_scene_cut_is_detected_below_histogram_threshold():
    first, different_scene = images()
    detector = OnlineShotChangeDetector(min_gap_frames=1)
    assert detector.update(1, first) == (False, 0.0)
    cut, score = detector.update(7, red_light(different_scene))
    assert 0.25 < score < detector.threshold
    assert cut  # Different spatial content despite a similar colour distribution.


def test_lighting_change_keeps_spatial_identity():
    first, _different = images()
    detector = OnlineShotChangeDetector(min_gap_frames=1)
    detector.update(1, first)
    cut, score = detector.update(7, red_light(first))
    assert 0.25 < score < detector.threshold
    assert not cut


def test_coherent_camera_motion_and_lighting_do_not_reset_scene():
    first, _different = images()
    moved = cv2.warpAffine(
        first, np.float32([[1, 0, 7], [0, 1, -4]]), (320, 180), borderMode=cv2.BORDER_REFLECT
    )
    detector = OnlineShotChangeDetector(min_gap_frames=1)
    detector.update(1, first)
    cut, score = detector.update(7, red_light(moved))
    assert 0.25 < score < detector.threshold
    assert not cut


def test_interval_follows_elapsed_frames_when_source_frames_are_dropped():
    first = np.zeros((90, 160, 3), np.uint8)
    second = np.full_like(first, (0, 0, 255))
    detector = OnlineShotChangeDetector(check_interval_frames=5, min_gap_frames=1)
    detector.update(2, first)
    assert detector.update(4, second) == (False, 0.0)
    # Neither 2 nor 8 lies on the old (frame - 1) % 5 == 0 schedule.
    cut, score = detector.update(8, second)
    assert cut
    assert score >= detector.threshold


def test_low_texture_moderate_histogram_change_is_inconclusive():
    first = np.full((90, 160, 3), (80, 100, 120), np.uint8)
    second = np.full_like(first, (90, 110, 130))
    assert OnlineShotChangeDetector._spatial_inlier_ratio(first, second) is None
