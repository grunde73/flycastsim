"""Track two rod points through a video with optical flow.

Each point is followed frame to frame with pyramidal Lucas-Kanade flow.  A
forward-backward check (track one frame forward, then back) marks a point as
lost when it does not return within :data:`FB_THRESHOLD_PX` of where it
started.  A point whose patch is too flat to follow (grey-level standard
deviation below :data:`FLAT_STD`) is lost too, since flow on a flat patch
returns to its start and would pass the check.  A lost point stays lost until
the user re-clicks it, so no position is ever guessed.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from flycastsim.fem.tracks import StrokeTracks, save_tracks

#: Forward-backward error [px] above which a point is lost.
# shortcut: fixed, not yet set on real footage; tune on the first clip (design.md open questions)
FB_THRESHOLD_PX = 1.0

#: Grey-level standard deviation of the patch around a point below which the
#: point counts as lost.
# shortcut: fixed, not yet set on real footage; tune on the first clip (design.md open questions)
FLAT_STD = 4.0

LK_WINDOW = (21, 21)
LK_LEVELS = 3


def _cv2():
    """Import OpenCV, or say how to install it."""
    try:
        import cv2
    except ImportError as exc:
        raise ImportError(
            "video tracking needs OpenCV: run `uv sync --extra video`") from exc
    return cv2


@dataclass(frozen=True, eq=False)
class TrackedPoints:
    """Positions of the two points in every frame.

    Attributes:
        points: ``(N, 2, 2)`` pixel positions, ``[frame, point, x/y]`` with
            point 0 the ``butt`` and point 1 the ``rod``.  NaN where lost.
        lost: ``(N, 2)`` booleans, True from the first lost frame of a point
            until its next re-click.
    """

    points: np.ndarray
    lost: np.ndarray


def track_points(frames: Iterable[np.ndarray],
                 keyframes: dict[int, np.ndarray]) -> TrackedPoints:
    """Track two points through greyscale frames.

    Args:
        frames: Greyscale ``uint8`` images in order, frame 0 first.  Read once,
            only the previous frame is kept.
        keyframes: Frame index -> ``(2, 2)`` array with the ``butt`` and ``rod``
            pixel positions on that frame.  Frame 0 must be a key frame.  A
            later key frame is a re-click: it resets both points there.

    Returns:
        The :class:`TrackedPoints` for every frame read.

    Raises:
        ValueError: If there is no key frame at frame 0.
    """
    if 0 not in keyframes:
        raise ValueError("the first key frame must be frame 0")
    cv2 = _cv2()
    rows, lost_rows = [], []
    pts = lost = prev = None
    for i, img in enumerate(frames):
        if i in keyframes:
            pts = np.asarray(keyframes[i], dtype=np.float64).reshape(2, 2)
            lost = np.zeros(2, dtype=bool)
        elif prev is not None:
            pts, lost = _step(cv2, prev, img, pts, lost)
        if pts is not None:
            rows.append(np.where(lost[:, None], np.nan, pts))
            lost_rows.append(lost.copy())
        prev = img
    return TrackedPoints(points=np.array(rows, dtype=np.float64),
                         lost=np.array(lost_rows, dtype=bool))


def _flat(prev: np.ndarray, pts: np.ndarray) -> np.ndarray:
    """True for each point whose patch in ``prev`` is too flat to follow."""
    half = LK_WINDOW[0] // 2
    out = []
    for x, y in np.round(pts).astype(int):
        patch = prev[max(0, y - half):y + half + 1, max(0, x - half):x + half + 1]
        out.append(patch.size == 0 or float(patch.std()) < FLAT_STD)
    return np.array(out, dtype=bool)


def _step(cv2, prev, img, pts, lost):
    """Advance both points one frame; return the new positions and lost flags."""
    p0 = pts.reshape(2, 1, 2).astype(np.float32)
    p1, st1, _ = cv2.calcOpticalFlowPyrLK(prev, img, p0, None,
                                          winSize=LK_WINDOW, maxLevel=LK_LEVELS)
    p2, st2, _ = cv2.calcOpticalFlowPyrLK(img, prev, p1, None,
                                          winSize=LK_WINDOW, maxLevel=LK_LEVELS)
    back_err = np.hypot(*(p2 - p0).reshape(2, 2).T)
    ok = (st1.ravel() == 1) & (st2.ravel() == 1) & (back_err <= FB_THRESHOLD_PX)
    ok &= ~_flat(prev, pts)
    new_lost = lost | ~ok
    new_pts = np.where(new_lost[:, None], pts, p1.reshape(2, 2).astype(np.float64))
    return new_pts, new_lost


def _open(path):
    cv2 = _cv2()
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise ValueError(f"cannot open video {path}")
    return cv2, cap


def video_info(path) -> tuple[float, int]:
    """Frame rate [1/s] and frame count reported by the video file."""
    cv2, cap = _open(path)
    try:
        return float(cap.get(cv2.CAP_PROP_FPS)), int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    finally:
        cap.release()


def grey_frames(path) -> Iterator[np.ndarray]:
    """Greyscale frames of the video, first frame first."""
    cv2, cap = _open(path)
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                return
            yield cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    finally:
        cap.release()


def colour_frame(path, index: int) -> np.ndarray:
    """Colour frame ``index`` (BGR), for display.

    shortcut: seeks in the file on every call, slow on long-GOP video, fine for display; cache if the UI feels slow.
    """
    cv2, cap = _open(path)
    try:
        cap.set(cv2.CAP_PROP_POS_FRAMES, index)
        ok, frame = cap.read()
        if not ok:
            raise ValueError(f"no frame {index} in {path}")
        return frame
    finally:
        cap.release()


def write_tracks(result: TrackedPoints, fps: float, dest, *, name: str,
                 m_per_px: float, rsp_frame: int | None = None,
                 casting_direction: str = "right") -> Path:
    """Write the tracks as a stroke track folder (``tracks.json`` + ``tracks.csv``).

    Frames where either point is lost are left out.  RSP is ``rsp_frame`` if
    given, else the first frame.
    """
    keep = ~result.lost.any(axis=1)
    t = np.flatnonzero(keep) / fps
    rsp_t = t[0] if rsp_frame is None else rsp_frame / fps
    tracks = StrokeTracks(name=name, t=t, butt=result.points[keep, 0],
                          rod=result.points[keep, 1], rsp_t=float(rsp_t),
                          units="px", m_per_unit=m_per_px, y_axis="down",
                          casting_direction=casting_direction, fps=fps)
    return save_tracks(tracks, dest)
