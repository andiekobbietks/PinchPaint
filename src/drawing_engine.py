from itertools import pairwise

import cv2
import numpy as np
from numpy.typing import NDArray

from .config import BRUSH_SMOOTHING, BRUSH_THICKNESS

Point = tuple[float, float]


def to_pixel(point: Point) -> tuple[int, int]:
    return round(point[0]), round(point[1])


class DrawingEngine:
    def __init__(self, width: int, height: int) -> None:
        self.strokes: list[list[Point]] = []
        self._cleared: list[list[list[Point]]] = []
        self._active_stroke: list[Point] | None = None
        self._ink = np.zeros((height, width), dtype=np.uint8)

    @property
    def ink_mask(self) -> NDArray[np.uint8]:
        mask = self._ink.view()
        mask.flags.writeable = False
        return mask

    def _draw_dot(self, point: Point) -> None:
        cv2.circle(
            self._ink, to_pixel(point), BRUSH_THICKNESS // 2, 255,
            thickness=-1, lineType=cv2.LINE_AA,
        )

    def _draw_segment(self, start: Point, end: Point) -> None:
        cv2.line(
            self._ink, to_pixel(start), to_pixel(end), 255,
            thickness=BRUSH_THICKNESS, lineType=cv2.LINE_AA,
        )

    def update(self, midpoint: Point | None) -> None:
        if midpoint is None:
            self._active_stroke = None
            return

        if self._active_stroke is None:
            self._active_stroke = [midpoint]
            self.strokes.append(self._active_stroke)
            self._draw_dot(midpoint)
            return

        previous = self._active_stroke[-1]
        smoothed = (
            previous[0] + BRUSH_SMOOTHING * (midpoint[0] - previous[0]),
            previous[1] + BRUSH_SMOOTHING * (midpoint[1] - previous[1]),
        )

        self._draw_segment(previous, smoothed)
        self._active_stroke.append(smoothed)

    def clear(self) -> None:
        self._active_stroke = None
        if self.strokes:
            self._cleared.append(self.strokes)
            self.strokes = []
        self._ink.fill(0)

    def undo(self) -> None:
        if self.strokes:
            self.strokes.pop()
        elif self._cleared:
            self.strokes = self._cleared.pop()
        else:
            return

        self._active_stroke = None
        self._ink.fill(0)

        for stroke in self.strokes:
            self._draw_dot(stroke[0])
            for start, end in pairwise(stroke):
                self._draw_segment(start, end)

    def overlay(self, frame: NDArray[np.uint8]) -> None:
        alpha = self._ink.astype(np.float32)[..., None] / 255.0
        frame[:] = frame + (255.0 - frame) * alpha