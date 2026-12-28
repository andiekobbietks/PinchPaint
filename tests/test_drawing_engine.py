"""Drawing engine tests. A pinch is a point; a released pinch is None."""

import numpy as np
import pytest

from src.config import BRUSH_SMOOTHING
from src.drawing_engine import DrawingEngine

WIDTH, HEIGHT = 200, 100


@pytest.fixture
def engine() -> DrawingEngine:
    return DrawingEngine(WIDTH, HEIGHT)


def draw_stroke(engine: DrawingEngine, *points: tuple[float, float]) -> None:
    for point in points:
        engine.update(point)
    engine.update(None)


def test_canvas_starts_empty(engine):
    assert not engine.ink_mask.any()


def test_moving_without_pinching_draws_nothing(engine):
    engine.update(None)
    assert engine.strokes == []
    assert not engine.ink_mask.any()


def test_stroke_starts_exactly_at_the_pinch(engine):
    engine.update((50, 40))
    assert engine.strokes == [[(50, 40)]]
    assert engine.ink_mask[40, 50] == 255  # Images are indexed [y, x].


def test_separate_strokes_are_not_connected(engine):
    draw_stroke(engine, (20, 50), (40, 50))
    draw_stroke(engine, (160, 50), (180, 50))
    assert len(engine.strokes) == 2
    assert not engine.ink_mask[:, 60:140].any()


def test_smoothing_moves_part_of_the_way_to_the_hand(engine):
    engine.update((0, 50))
    engine.update((100, 50))
    x, y = engine.strokes[0][-1]
    assert x == pytest.approx(100 * BRUSH_SMOOTHING)
    assert y == pytest.approx(50)


def test_brush_catches_up_when_the_hand_stops(engine):
    engine.update((0, 50))
    for _ in range(10):
        engine.update((100, 50))
    assert engine.strokes[0][-1] == pytest.approx((100, 50), abs=0.1)


def test_undo_restores_the_exact_previous_drawing(engine):
    draw_stroke(engine, (20, 20), (60, 70), (90, 30))
    before = engine.ink_mask.copy()
    draw_stroke(engine, (10, 80), (190, 10))
    engine.undo()
    assert np.array_equal(engine.ink_mask, before)


def test_undo_after_clear_brings_the_drawing_back(engine):
    draw_stroke(engine, (20, 20), (60, 70))
    before = engine.ink_mask.copy()
    engine.clear()
    assert not engine.ink_mask.any()
    engine.undo()
    assert np.array_equal(engine.ink_mask, before)


def test_undo_on_an_empty_canvas_is_safe(engine):
    engine.undo()
    assert not engine.ink_mask.any()


def test_ink_mask_cannot_be_changed_from_outside(engine):
    with pytest.raises(ValueError):
        engine.ink_mask[0, 0] = 255


def test_overlay_paints_only_the_ink_onto_the_video(engine):
    engine.update((50, 40))
    frame = np.full((HEIGHT, WIDTH, 3), 90, dtype=np.uint8)
    engine.overlay(frame)
    assert (frame[40, 50] == 255).all()
    assert (frame[0, 0] == 90).all()
