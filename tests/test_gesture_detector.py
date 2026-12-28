"""Pinch detection tests. They use made-up hands, so no camera is needed."""

import pytest

from src.config import (
    INDEX_FINGER_MCP,
    INDEX_TIP,
    MAX_LOST_FRAMES,
    MIDDLE_FINGER_MCP,
    PINCH_OFF,
    PINCH_ON,
    PINKY_MCP,
    THUMB_TIP,
    WRIST,
)
from src.gesture_detector import PinchDetector, PinchState

WIDTH, HEIGHT = 640, 480
NO_HAND: list[tuple[float, float]] = []

CLOSED = PINCH_ON - 0.05
BETWEEN = (PINCH_ON + PINCH_OFF) / 2
OPEN = PINCH_OFF + 0.05


def make_hand(
    ratio: float, palm_length: float = 100, palm_width: float = 70, scale: float = 1
) -> list[tuple[float, float]]:
    """Build a hand whose fingertip gap is `ratio` times an upright 100 px palm."""
    pixels = {
        WRIST: (0, 0),
        MIDDLE_FINGER_MCP: (0, -palm_length),
        INDEX_FINGER_MCP: (-palm_width / 2, -palm_length),
        PINKY_MCP: (palm_width / 2, -palm_length),
        THUMB_TIP: (0, -150),
        INDEX_TIP: (ratio * 100, -150),
    }
    landmarks = [(0.0, 0.0)] * 21
    for index, (x, y) in pixels.items():
        # MediaPipe reports positions as fractions of the image size.
        landmarks[index] = ((300 + x * scale) / WIDTH, (400 + y * scale) / HEIGHT)
    return landmarks


def update(detector: PinchDetector, hand: list[tuple[float, float]]) -> PinchState:
    return detector.update(hand, WIDTH, HEIGHT)


def test_open_hand_does_not_draw():
    assert not update(PinchDetector(), make_hand(OPEN)).drawing


def test_pinch_starts_and_release_stops_drawing():
    detector = PinchDetector()
    assert update(detector, make_hand(CLOSED)).drawing
    assert not update(detector, make_hand(OPEN)).drawing


def test_gap_between_thresholds_keeps_the_current_state():
    detector = PinchDetector()
    assert not update(detector, make_hand(BETWEEN)).drawing
    update(detector, make_hand(CLOSED))
    assert update(detector, make_hand(BETWEEN)).drawing


@pytest.mark.parametrize("scale", [0.4, 1, 2])
def test_distance_from_camera_does_not_change_the_ratio(scale):
    state = update(PinchDetector(), make_hand(CLOSED, scale=scale))
    assert state.ratio == pytest.approx(CLOSED)


def test_brush_is_halfway_between_the_fingertips():
    state = update(PinchDetector(), make_hand(0.2))
    assert state.midpoint == pytest.approx((310, 250))


def test_tilting_the_hand_keeps_drawing():
    detector = PinchDetector()
    update(detector, make_hand(CLOSED))
    assert update(detector, make_hand(CLOSED, palm_length=40)).drawing


def test_briefly_losing_the_hand_keeps_drawing():
    detector = PinchDetector()
    update(detector, make_hand(CLOSED))
    for _ in range(MAX_LOST_FRAMES):
        assert update(detector, NO_HAND).drawing


def test_losing_the_hand_for_longer_stops_drawing():
    detector = PinchDetector()
    update(detector, make_hand(CLOSED))
    for _ in range(MAX_LOST_FRAMES + 1):
        state = update(detector, NO_HAND)
    assert not state.drawing
