"""Draw the tracked points on a video frame (used by the window and the app)."""
from __future__ import annotations

import numpy as np

from flycastsim.video.tracker import TrackedPoints, _cv2

#: BGR colours of the butt and rod markers.
BUTT_COLOUR = (0, 255, 0)
ROD_COLOUR = (255, 128, 0)
KEY_COLOUR = (0, 255, 255)
LOST_COLOUR = (0, 0, 255)


def draw_tracks(frame: np.ndarray, result: TrackedPoints | None, index: int,
                keys: dict[int, np.ndarray]) -> np.ndarray:
    """Copy of BGR ``frame`` with the points of frame ``index`` drawn on it.

    Key-frame points (``keys[index]``) are drawn as yellow rings; tracked points
    as filled dots, and a lost point as the word "lost".  ``result`` may be
    ``None`` before tracking.
    """
    cv2 = _cv2()
    canvas = frame.copy()
    if index in keys:
        for x, y in keys[index]:
            cv2.circle(canvas, (int(x), int(y)), 5, KEY_COLOUR, 2)
    if result is not None:
        for point, colour in ((0, BUTT_COLOUR), (1, ROD_COLOUR)):
            if result.lost[index, point]:
                cv2.putText(canvas, "lost", (10, 60 + 30 * point),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, LOST_COLOUR, 2)
            else:
                x, y = result.points[index, point]
                cv2.circle(canvas, (int(x), int(y)), 4, colour, -1)
    return canvas
