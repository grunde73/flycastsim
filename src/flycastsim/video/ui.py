"""Click-to-select window for the video tracker (OpenCV highgui).

Keys:
  n / p   next / previous frame
  k       set the two points on this frame (click butt, then rod); a later key
          press on the same frame replaces them (re-click)
  t       track the whole clip with the current key frames and draw the result
  q       track, write the folder and quit (needs a key frame on frame 0)
  Esc     quit without writing (or cancel a click sequence)
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from flycastsim.video.overlay import draw_tracks
from flycastsim.video.tracker import (
    _cv2,
    colour_frame,
    grey_frames,
    track_points,
    video_info,
    write_tracks,
)

WINDOW = "flycastsim tracker"
_ESC = 27


class _Cancelled(Exception):
    """The user pressed Esc during a click sequence."""


def scale_from_clicks(a, b, length_m: float) -> float:
    """Metres per pixel from two clicked pixel points ``a``, ``b`` a known length apart."""
    return length_m / float(np.hypot(*(np.asarray(b) - np.asarray(a))))


def _clicks(cv2, img: np.ndarray, labels: list[str]) -> np.ndarray:
    """Collect one click per label on ``img``; return them as ``(n, 2)`` pixels."""
    pts: list[tuple[int, int]] = []

    def on_mouse(event, x, y, _flags, _param):
        if event == cv2.EVENT_LBUTTONDOWN and len(pts) < len(labels):
            pts.append((x, y))

    cv2.setMouseCallback(WINDOW, on_mouse)
    while len(pts) < len(labels):
        canvas = img.copy()
        for x, y in pts:
            cv2.circle(canvas, (x, y), 4, (0, 255, 255), -1)
        cv2.putText(canvas, f"click: {labels[len(pts)]} (Esc cancels)",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        cv2.imshow(WINDOW, canvas)
        if cv2.waitKey(20) == _ESC:
            raise _Cancelled
    cv2.setMouseCallback(WINDOW, lambda *args: None)
    return np.array(pts, dtype=np.float64)


def _overlay(cv2, img: np.ndarray, i: int, keys: dict, result, status: str):
    canvas = draw_tracks(img, result, i, keys)
    cv2.putText(canvas, f"frame {i}  key frames {sorted(keys)}  {status}",
                (10, canvas.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (255, 255, 255), 2)
    return canvas


def run_tracker(video, dest, *, name: str, m_per_px: float | None = None,
                length_m: float | None = None, rsp_frame: int | None = None,
                casting_direction: str = "right",
                fps: float | None = None) -> Path | None:
    """Open the tracker window on ``video``; write the folder on ``q``.

    ``video`` is a video file or an image folder; a folder needs ``fps``.  Give
    exactly one of ``m_per_px`` (typed) or ``length_m`` (two clicks on frame 0
    across a known length).  Returns the written ``tracks.json`` path, or
    ``None`` when the user quit with Esc.
    """
    if (m_per_px is None) == (length_m is None):
        raise ValueError("give exactly one of m_per_px or length_m")
    cv2 = _cv2()
    fps, n_frames = video_info(video, fps)
    if n_frames < 1:
        raise ValueError(f"video {video} has no frames")
    keys: dict[int, np.ndarray] = {}
    result = None
    i = 0
    cv2.namedWindow(WINDOW)
    try:
        if length_m is not None:
            a, b = _clicks(cv2, colour_frame(video, 0),
                           ["one end of the known length", "the other end"])
            m_per_px = scale_from_clicks(a, b, length_m)
            print(f"scale: {m_per_px:.6g} m/px")
        status = "n/p step  k set points  t track  q write  Esc quit"
        while True:
            img = colour_frame(video, i)
            cv2.imshow(WINDOW, _overlay(cv2, img, i, keys, result, status))
            key = cv2.waitKey(0) & 0xFF
            if key == ord("n"):
                i = min(i + 1, n_frames - 1)
            elif key == ord("p"):
                i = max(i - 1, 0)
            elif key == ord("k"):
                try:
                    keys[i] = _clicks(cv2, img, ["butt", "rod"])
                    result = None
                except _Cancelled:
                    pass
            elif key == ord("t"):
                if 0 not in keys:
                    status = "set points on frame 0 first (k)"
                    continue
                result = track_points(grey_frames(video), keys)
                status = f"lost frames: butt {int(result.lost[:, 0].sum())}, rod {int(result.lost[:, 1].sum())}"
            elif key == _ESC:
                return None
            elif key == ord("q"):
                if 0 not in keys:
                    status = "set points on frame 0 first (k)"
                    continue
                result = track_points(grey_frames(video), keys)
                return write_tracks(result, fps, dest, name=name,
                                    m_per_px=m_per_px, rsp_frame=rsp_frame,
                                    casting_direction=casting_direction)
    finally:
        cv2.destroyWindow(WINDOW)
