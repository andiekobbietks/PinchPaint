"""Frame timer tests. A fake clock makes the timings exact and instant."""

import pytest

from src.frame_timer import WARMUP_FRAMES, FrameTimer


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def run_frames(timer: FrameTimer, clock: FakeClock, count: int, scale: float = 1) -> None:
    for _ in range(count):
        clock.now += 0.030 * scale
        timer.mark("camera")
        clock.now += 0.010 * scale
        timer.mark("hand model")
        timer.end_frame()


def test_fps():
    clock = FakeClock()
    timer = FrameTimer(clock)
    run_frames(timer, clock, 5)
    assert timer.fps == pytest.approx(25)


def test_summary_splits_time_by_stage_and_ignores_slow_startup():
    clock = FakeClock()
    timer = FrameTimer(clock)
    run_frames(timer, clock, WARMUP_FRAMES, scale=50)
    run_frames(timer, clock, 20)
    summary = " ".join(timer.summary().split())
    assert summary == (
        "Average over 20 frames: 25.0 FPS "
        "camera 30.0 ms hand model 10.0 ms total 40.0 ms"
    )


def test_quitting_immediately_is_safe():
    timer = FrameTimer(FakeClock())
    assert timer.fps == 0
    assert "Not enough frames" in timer.summary()
