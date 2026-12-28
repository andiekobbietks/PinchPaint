from dataclasses import dataclass
from math import hypot

from .config import (
    INDEX_TIP,
    MIDDLE_FINGER_MCP,
    PINCH_OFF,
    PINCH_ON,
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

    def update(
        self,
        landmarks: list[tuple[float, float]],
        width: int,
        height: int,
    ) -> PinchState:
        if len(landmarks) <= MIDDLE_FINGER_MCP:
            self.drawing = False
            return PinchState(drawing=False)

        thumb_x, thumb_y = landmarks[THUMB_TIP]
        index_x, index_y = landmarks[INDEX_TIP]
        wrist_x, wrist_y = landmarks[WRIST]
        middle_x, middle_y = landmarks[MIDDLE_FINGER_MCP]

        palm_size = hypot(
            (middle_x - wrist_x) * width,
            (middle_y - wrist_y) * height,
        )
        if palm_size < 1.0:
            self.drawing = False
            return PinchState(drawing=False)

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