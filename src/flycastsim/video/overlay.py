"""Draw the tracked points on a video frame (used by the window and the app)."""
from __future__ import annotations

import numpy as np

from flycastsim.video.tracker import TrackedPoints, _cv2, enhance

#: BGR colours, cycled over the points in column order (butt, rod first).
POINT_COLOURS = [(0, 255, 0), (255, 128, 0), (255, 0, 255), (0, 128, 255),
                 (128, 255, 128), (255, 255, 0)]
KEY_COLOUR = (0, 255, 255)
LOST_COLOUR = (0, 0, 255)
SUSPECT_COLOUR = (0, 0, 255)  # red dot: runs from two placements disagree


def draw_tracks(frame: np.ndarray, result: TrackedPoints | None, index: int,
                keys: dict[int, np.ndarray]) -> np.ndarray:
    """Copy of BGR ``frame`` with the points of frame ``index`` drawn on it.

    ``keys[index]`` is an ``(m, 2)`` array of points placed on this frame; they
    are drawn as yellow rings.  Tracked points are filled dots in their colour,
    named after their point; a suspect point is red with a "?"; a lost point
    is marked "lost".  ``result`` may be
    ``None`` before tracking.
    """
    cv2 = _cv2()
    canvas = frame.copy()
    if index in keys:
        for x, y in np.atleast_2d(keys[index]):
            cv2.circle(canvas, (int(x), int(y)), 5, KEY_COLOUR, 2)
    if result is not None:
        for k, name in enumerate(result.names):
            colour = POINT_COLOURS[k % len(POINT_COLOURS)]
            if result.lost[index, k]:
                cv2.putText(canvas, f"{name} lost", (10, 60 + 30 * k),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, LOST_COLOUR, 2)
            elif np.isfinite(result.points[index, k]).all():
                x, y = result.points[index, k]
                label = name
                if result.suspect[index, k]:
                    colour, label = SUSPECT_COLOUR, f"{name}?"
                cv2.circle(canvas, (int(x), int(y)), 4, colour, -1)
                cv2.putText(canvas, label, (int(x) + 8, int(y) - 6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, colour, 1)
    return canvas


def enhanced_bgr(frame: np.ndarray, background: np.ndarray | None = None, *,
                 subtract: bool = False, stretch: bool = False,
                 clahe: bool = False) -> np.ndarray:
    """BGR ``frame`` as the tracker sees it: greyscale, enhanced, shown in grey."""
    if not (subtract or stretch or clahe):
        return frame
    cv2 = _cv2()
    grey = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    out = enhance(grey, background, subtract=subtract, stretch=stretch, clahe=clahe)
    return cv2.cvtColor(out, cv2.COLOR_GRAY2BGR)


def crop_around(frame: np.ndarray, centre, half: int) -> tuple[np.ndarray, tuple[int, int]]:
    """Square crop of side ``2 * half`` around ``centre``, kept inside the frame.

    Returns the crop and its origin ``(x0, y0)`` in frame pixels, so a point at
    ``(cx, cy)`` in the crop is at ``(x0 + cx, y0 + cy)`` in the frame.
    """
    h, w = frame.shape[:2]
    size = min(2 * half, h, w)
    cx, cy = int(np.round(centre[0])), int(np.round(centre[1]))
    x0 = min(max(cx - half, 0), w - size)
    y0 = min(max(cy - half, 0), h - size)
    return frame[y0:y0 + size, x0:x0 + size], (x0, y0)
