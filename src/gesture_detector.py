from dataclasses import dataclass
from math import hypot

from .config import (
    INDEX_FINGER_MCP,
    INDEX_TIP,
    MAX_LOST_FRAMES,
    MIDDLE_FINGER_MCP,
    PALM_LENGTH_TO_WIDTH,
    PINCH_OFF,
    PINCH_ON,
    PINKY_MCP,
    THUMB_TIP,
    WRIST,
)


@dataclass(frozen=True)
class PinchState:
    drawing: bool
    ratio: float | None = None
    midpoint: tuple[float, float] | None = None


class PinchDetector:
    def __init__(self) -> None:
        self.drawing = False
        self._lost_frames = 0

    def _hand_lost(self) -> PinchState:
        self._lost_frames += 1
        if self._lost_frames > MAX_LOST_FRAMES:
            self.drawing = False
        return PinchState(self.drawing)

    def update(
        self,
        landmarks: list[tuple[float, float]],
        width: int,
        height: int,
    ) -> PinchState:
        if len(landmarks) <= PINKY_MCP:
            return self._hand_lost()

        thumb_x, thumb_y = landmarks[THUMB_TIP]
        index_x, index_y = landmarks[INDEX_TIP]
        wrist_x, wrist_y = landmarks[WRIST]
        middle_x, middle_y = landmarks[MIDDLE_FINGER_MCP]
        knuckle_x, knuckle_y = landmarks[INDEX_FINGER_MCP]
        pinky_x, pinky_y = landmarks[PINKY_MCP]

        palm_length = hypot(
            (middle_x - wrist_x) * width,
            (middle_y - wrist_y) * height,
        )
        palm_width = hypot(
            (pinky_x - knuckle_x) * width,
            (pinky_y - knuckle_y) * height,
        )
        # Tilting the hand shortens one of these on screen but not the other.
        palm_size = max(palm_length, palm_width * PALM_LENGTH_TO_WIDTH)
        if palm_size < 1.0:
            return self._hand_lost()
        self._lost_frames = 0

        tip_gap = hypot(
            (index_x - thumb_x) * width,
            (index_y - thumb_y) * height,
        )
        ratio = tip_gap / palm_size

        if self.drawing:
            if ratio > PINCH_OFF:
                self.drawing = False
        elif ratio < PINCH_ON:
            self.drawing = True

        midpoint = (
            (thumb_x + index_x) * width / 2,
            (thumb_y + index_y) * height / 2,
        )
        return PinchState(self.drawing, ratio, midpoint)