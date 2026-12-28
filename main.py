from pathlib import Path
from time import monotonic_ns

import cv2

from src.hand_tracker import create_landmarker, detect_landmarks
from src.config import INDEX_TIP, THUMB_TIP
from src.gesture_detector import PinchDetector
from src.drawing_engine import DrawingEngine
from src.frame_timer import FrameTimer
from src.canvas_renderer import compose_views, save_artwork

CAMERA_INDEX = 0
CAMERA_WIDTH, CAMERA_HEIGHT = 640, 480
MODEL_PATH = Path(__file__).resolve().parent / "models" / "hand_landmarker.task"
OUTPUT_DIR = Path(__file__).resolve().parent / "outputs"
WINDOW_NAME = "VRPaint - Hand Tracking"


def window_is_open() -> bool:
    try:
        return cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) >= 1
    except cv2.error:  # Qt raises this once the last window has been closed.
        return False


def main() -> int:
    if not MODEL_PATH.is_file():
        print(f"Model file missing: {MODEL_PATH}")
        return 1

    camera = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_V4L2)
    timer: FrameTimer | None = None

    try:
        if not camera.isOpened():
            print(f"Could not open camera {CAMERA_INDEX}.")
            return 1

        camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
        camera.set(cv2.CAP_PROP_FPS, 30)

        last_timestamp_ms = -1
        pinch_detector = PinchDetector()
        drawing: DrawingEngine | None = None
        show_landmarks = True
        wait_for_release = False
        cv2.namedWindow(
            WINDOW_NAME,
            cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO | cv2.WINDOW_GUI_NORMAL,
        )
        with create_landmarker(MODEL_PATH) as landmarker:
            timer = FrameTimer()
            while True:
                ok, frame = camera.read()
                if not ok or frame is None:
                    print("The camera opened but did not return a frame.")
                    return 1
                timer.mark("camera")

                timestamp_ms = max(monotonic_ns() // 1_000_000, last_timestamp_ms + 1)
                last_timestamp_ms = timestamp_ms

                mirrored = cv2.flip(frame, 1)
                landmarks = detect_landmarks(landmarker, mirrored, timestamp_ms)
                timer.mark("hand model")
                height, width = mirrored.shape[:2]
                pinch = pinch_detector.update(landmarks, width, height)
                if drawing is None:
                    drawing = DrawingEngine(width, height)

                if not pinch.drawing:
                    wait_for_release = False

                drawing_enabled = pinch.drawing and not wait_for_release
                if not drawing_enabled:
                    drawing.update(None)
                elif pinch.midpoint is not None:
                    drawing.update(pinch.midpoint)
                # Otherwise the hand was lost for a moment: keep the stroke open.
                drawing.overlay(mirrored)

                for index, (x, y) in enumerate(landmarks if show_landmarks else []):
                    pixel_x = min(width - 1, max(0, int(x * width)))
                    pixel_y = min(height - 1, max(0, int(y * height)))
                    is_fingertip = index in (THUMB_TIP, INDEX_TIP)
                    color = (0, 220, 255) if is_fingertip else (0, 220, 0)

                    cv2.circle(
                        mirrored, (pixel_x, pixel_y),
                        6 if is_fingertip else 3, color, -1, cv2.LINE_AA,
                    )
                label = "DRAWING" if drawing_enabled else "IDLE"
                if pinch.ratio is not None:
                    label += f"  gap: {pinch.ratio:.2f}"
                if show_landmarks:
                    label += f"  FPS: {timer.fps:.0f}"

                status_color = (0, 220, 0) if drawing_enabled else (240, 240, 240)
                cv2.putText(
                    mirrored, label, (12, 28),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, status_color, 2, cv2.LINE_AA,
                )
                if pinch.midpoint is not None:
                    x, y = pinch.midpoint
                    cursor_color = (0, 220, 0) if drawing_enabled else (230, 230, 230)
                    cv2.circle(
                        mirrored, (round(x), round(y)),
                        7, cursor_color, 2, cv2.LINE_AA,
                    )

                timer.mark("drawing")
                display = compose_views(mirrored, drawing.ink_mask)
                timer.mark("two panels")
                cv2.imshow(WINDOW_NAME, display)
                key = chr(cv2.waitKey(1) & 0xFF).lower()
                timer.mark("window")
                timer.end_frame()

                if key in ("q", "\x1b"):
                    return 0
                if not window_is_open():
                    return 0
                if key == "c":
                    drawing.clear()
                    wait_for_release = pinch.drawing
                elif key == "z":
                    drawing.undo()
                    wait_for_release = pinch.drawing
                elif key == "s":
                    try:
                        path = save_artwork(drawing.ink_mask, OUTPUT_DIR)
                        print(f"Saved artwork to {path}")
                    except (OSError, cv2.error) as error:
                        print(f"Could not save artwork: {error}")
                elif key == "d":
                    show_landmarks = not show_landmarks
    finally:
        camera.release()
        cv2.destroyAllWindows()
        if timer is not None:
            print(timer.summary())


if __name__ == "__main__":
    raise SystemExit(main())