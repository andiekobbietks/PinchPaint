import cv2
import numpy as np
from numpy.typing import NDArray
from datetime import datetime
from pathlib import Path

HEADER_HEIGHT = 36
PANEL_GAP = 8


def compose_views(
    camera_frame: NDArray[np.uint8],
    ink_mask: NDArray[np.uint8],
) -> NDArray[np.uint8]:
    height, width = camera_frame.shape[:2]
    right_start = width + PANEL_GAP

    display = np.zeros(
        (height + HEADER_HEIGHT, width * 2 + PANEL_GAP, 3),
        dtype=np.uint8,
    )
    display[:HEADER_HEIGHT] = (28, 28, 28)
    display[:, width:right_start] = (16, 16, 16)

    display[HEADER_HEIGHT:, :width] = camera_frame
    display[HEADER_HEIGHT:, right_start:] = ink_mask[..., None]

    for title, x in (("Live Camera", 12), ("Drawing Canvas", right_start + 12)):
        cv2.putText(
            display, title, (x, 24),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (235, 235, 235), 1, cv2.LINE_AA,
        )

    return display

def save_artwork(ink_mask: NDArray[np.uint8], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    path = output_dir / f"pinchpaint_{timestamp}.png"

    # White everywhere; the ink mask becomes the transparency (alpha) channel.
    height, width = ink_mask.shape
    artwork = np.full((height, width, 4), 255, dtype=np.uint8)
    artwork[..., 3] = ink_mask

    if not cv2.imwrite(str(path), artwork):
        raise OSError(f"Could not write {path}")

    return path