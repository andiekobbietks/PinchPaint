# PinchPaint

Draw in the air with your hand. Pinch your thumb and index finger to paint, and open them to stop. All you need is a webcam.

PinchPaint tracks your hand in real time and shows two synchronized views: the live camera with your drawing on top, and the drawing alone on a black canvas.

<!-- Demo: save a recording as docs/demo.gif, then replace this comment with:
![Drawing in the air with PinchPaint](docs/demo.gif)
-->

## Features

- **Pinch to draw** at any distance from the camera
- **Steady lines** that survive hand tilts and brief tracking dropouts
- **Undo**, which also brings back a cleared drawing
- **PNG export** with a transparent background
- **Live FPS** and a per-stage timing report when you quit

## Getting started

You need Python 3.11 or newer, a webcam, and Linux or Ubuntu on Windows (WSL).

```bash
sudo apt update && sudo apt install -y python3-venv libgl1 libegl1 libgles2 v4l-utils
git clone https://github.com/skoba23/PinchPaint.git
cd PinchPaint
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./run.sh
```

### Extra step on WSL

WSL cannot see the webcam by itself, so install [usbipd-win](https://github.com/dorssel/usbipd-win). Then share the camera once, in PowerShell **as administrator**:

```powershell
winget install usbipd
usbipd list
usbipd bind --busid <BUSID>
```

After that, `./run.sh` attaches the camera on every start and returns it to Windows when you quit. If it picks the wrong device, choose one with `PINCHPAINT_BUSID=<BUSID> ./run.sh`.

## Controls

Click the app window first so that it receives the keys.

| Input | Action |
| --- | --- |
| Pinch thumb and index finger | Draw |
| `Z` | Undo the last stroke or clear |
| `C` | Clear the canvas |
| `S` | Save the drawing to `outputs/` |
| `D` | Show or hide hand landmarks and FPS |
| `Q` or `Esc` | Quit |

Saved drawings are white on a transparent background, so view them on a dark page.

## How it works

```mermaid
flowchart LR
    A[Webcam frame] --> B[Hand tracker<br/>21 landmarks]
    B --> C[Gesture detector<br/>pinch and brush position]
    C --> D[Drawing engine<br/>strokes and ink]
    D --> E[Camera view]
    D --> F[Canvas view]
    A --> E
```

| File | Responsibility |
| --- | --- |
| `main.py` | Camera, main loop and keyboard |
| `src/hand_tracker.py` | Finds the hand with MediaPipe's pretrained model |
| `src/gesture_detector.py` | Decides when a pinch starts and ends |
| `src/drawing_engine.py` | Stores strokes, smooths the brush and handles undo |
| `src/canvas_renderer.py` | Builds the two views and exports PNGs |
| `src/frame_timer.py` | Measures FPS and time per stage |
| `src/config.py` | Thresholds and brush settings |

### Design decisions

**Distance does not matter.** The fingertip gap is divided by the palm size, so a pinch looks the same near the camera or far from it. Palm size is the larger of palm length and scaled palm width, because tilting the hand usually shortens only one of them.

**Two thresholds prevent flicker.** Drawing starts when the ratio falls below 0.25 and stops when it rises above 0.35. With a single threshold, tiny tracking errors would switch the brush on and off.

**Short dropouts do not break lines.** If tracking loses the hand, the stroke stays open for up to five frames.

**Drawings are strokes, not just pixels.** Each stroke is a list of points, which makes undo possible. Both views use the same ink image, so they cannot drift apart.

**Smoothing is a trade-off.** Each frame, the brush moves 65% of the way to the hand. Lower values look smoother but lag behind: at 30 FPS and a steady speed, 65% costs about 18 ms, while 20% costs about 130 ms.

## Performance

The first version ran at only 13 FPS on my laptop. Timing each stage showed that the app was mostly waiting for the camera, not computing:

| Stage | Before | After |
| --- | ---: | ---: |
| Waiting for the camera | 52.9 ms | 11.5 ms |
| Hand model | 11.0 ms | 9.5 ms |
| Drawing | 5.4 ms | 5.4 ms |
| Combining the two views | 1.5 ms | 1.4 ms |
| Window | 4.8 ms | 5.6 ms |
| **Frame rate** | **13.2 FPS** | **29.8 FPS** |

Many webcams lower their frame rate in dim light. `run.sh` turns that behavior off when the camera supports it.

## Tests

The tests use simulated hands and a fake clock, so they need no camera.

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

## Ideas for later

- Colors and brush sizes
- Redo and an eraser
- On-screen buttons controlled by pinching
- Running directly on Windows

## Built with

[MediaPipe](https://github.com/google-ai-edge/mediapipe), [OpenCV](https://opencv.org) and [NumPy](https://numpy.org).
