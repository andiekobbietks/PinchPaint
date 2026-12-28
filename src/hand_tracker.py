from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import vision
from numpy.typing import NDArray
import numpy as np


def create_landmarker(model_path: Path) -> vision.HandLandmarker:
    options = vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
    )
    return vision.HandLandmarker.create_from_options(options)


def detect_landmarks(
    landmarker: vision.HandLandmarker,
    frame_bgr: NDArray[np.uint8],
    timestamp_ms: int,
) -> list[tuple[float, float]]:
    frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
    result = landmarker.detect_for_video(image, timestamp_ms)

    if not result.hand_landmarks:
        return []

    return [(point.x, point.y) for point in result.hand_landmarks[0]]