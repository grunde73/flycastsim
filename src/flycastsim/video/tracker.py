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

import re
from collections.abc import Iterable, Iterator, Sequence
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
    """Positions of the tracked points in every frame.

    Attributes:
        names: Point names, in column order.  The two-point call uses
            ``("butt", "rod")``.
        points: ``(N, K, 2)`` pixel positions, ``[frame, point, x/y]``.  NaN
            where the point has no position: not yet placed, or lost.
        lost: ``(N, K)`` booleans, True from the first lost frame of a point
            until its next placement.
    """

    names: tuple[str, ...]
    points: np.ndarray
    lost: np.ndarray


def track_named(frames: Iterable[np.ndarray],
                starts: dict[str, dict[int, Sequence[float]]]) -> TrackedPoints:
    """Track named points through greyscale frames.

    Args:
        frames: Greyscale ``uint8`` images in order, frame 0 first.  Read once,
            only the previous frame is kept.
        starts: Point name -> {frame index: (x, y) pixel position}.  A point is
            tracked from each frame where it is placed; a later placement is a
            re-click and restarts it there.  A point has no position before its
            first placement.

    Returns:
        The :class:`TrackedPoints` for every frame read.
    """
    if not starts:
        raise ValueError("give at least one point")
    names = tuple(starts)
    n_points = len(names)
    cv2 = _cv2()
    pts = np.full((n_points, 2), np.nan)
    placed = np.zeros(n_points, dtype=bool)
    lost = np.zeros(n_points, dtype=bool)
    rows, lost_rows = [], []
    prev = None
    for i, img in enumerate(frames):
        here = np.array([i in starts[name] for name in names], dtype=bool)
        for k in np.flatnonzero(here):
            pts[k] = np.asarray(starts[names[k]][i], dtype=np.float64)
        placed |= here
        lost &= ~here
        running = placed & ~lost & ~here
        if prev is not None and running.any():
            new_pts, ok = _step(cv2, prev, img, pts[running])
            pts[running] = new_pts
            lost[running] = ~ok
        prev = img
        has_pos = placed & ~lost
        rows.append(np.where(has_pos[:, None], pts, np.nan))
        lost_rows.append(lost.copy())
    return TrackedPoints(names=names,
                         points=np.array(rows, dtype=np.float64).reshape(-1, n_points, 2),
                         lost=np.array(lost_rows, dtype=bool).reshape(-1, n_points))


def track_points(frames: Iterable[np.ndarray],
                 keyframes: dict[int, np.ndarray]) -> TrackedPoints:
    """Track the two points ``butt`` and ``rod`` through greyscale frames.

    Args:
        frames: Greyscale ``uint8`` images in order, frame 0 first.
        keyframes: Frame index -> ``(2, 2)`` array with the ``butt`` and ``rod``
            pixel positions on that frame.  Frame 0 must be a key frame.  A
            later key frame is a re-click: it resets both points there.

    Raises:
        ValueError: If there is no key frame at frame 0.
    """
    if 0 not in keyframes:
        raise ValueError("the first key frame must be frame 0")
    starts: dict[str, dict[int, Sequence[float]]] = {"butt": {}, "rod": {}}
    for frame, xy in keyframes.items():
        xy = np.asarray(xy, dtype=np.float64).reshape(2, 2)
        starts["butt"][frame] = xy[0]
        starts["rod"][frame] = xy[1]
    return track_named(frames, starts)


def _flat(prev: np.ndarray, pts: np.ndarray) -> np.ndarray:
    """True for each point whose patch in ``prev`` is too flat to follow."""
    half = LK_WINDOW[0] // 2
    out = []
    for x, y in np.round(pts).astype(int):
        patch = prev[max(0, y - half):y + half + 1, max(0, x - half):x + half + 1]
        out.append(patch.size == 0 or float(patch.std()) < FLAT_STD)
    return np.array(out, dtype=bool)


def _step(cv2, prev, img, pts):
    """Advance the points ``(K, 2)`` one frame; return new positions and ``ok`` flags."""
    p0 = pts.reshape(-1, 1, 2).astype(np.float32)
    p1, st1, _ = cv2.calcOpticalFlowPyrLK(prev, img, p0, None,
                                          winSize=LK_WINDOW, maxLevel=LK_LEVELS)
    p2, st2, _ = cv2.calcOpticalFlowPyrLK(img, prev, p1, None,
                                          winSize=LK_WINDOW, maxLevel=LK_LEVELS)
    back_err = np.hypot(*(p2 - p0).reshape(-1, 2).T)
    ok = (st1.ravel() == 1) & (st2.ravel() == 1) & (back_err <= FB_THRESHOLD_PX)
    ok &= ~_flat(prev, pts)
    return p1.reshape(-1, 2).astype(np.float64), ok


#: Still-image suffixes read as frames when the source is a folder.
IMAGE_SUFFIXES = {".tif", ".tiff", ".png", ".jpg", ".jpeg", ".bmp"}


def _natural_key(path: Path) -> list:
    """Sort key that orders ``img2`` before ``img10``."""
    return [int(part) if part.isdigit() else part.lower()
            for part in re.split(r"(\d+)", path.name)]


def _image_files(folder: Path) -> list[Path]:
    """Frame images in ``folder`` in natural filename order."""
    files = [p for p in folder.iterdir()
             if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES]
    return sorted(files, key=_natural_key)


def _read_image(cv2, path: Path, flag: int) -> np.ndarray:
    img = cv2.imread(str(path), flag)
    if img is None:
        raise ValueError(f"cannot read image {path}")
    return img


def _open(path):
    cv2 = _cv2()
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise ValueError(f"cannot open video {path}")
    return cv2, cap


def video_info(path, fps: float | None = None) -> tuple[float, int]:
    """Frame rate [1/s] and frame count of a video file or an image folder.

    A video reports its own frame rate, and ``fps`` is ignored.  An image folder
    has none, so ``fps`` is required for it.
    """
    path = Path(path)
    if path.is_dir():
        if fps is None or not fps > 0:
            raise ValueError("an image folder has no frame rate: give fps")
        return float(fps), len(_image_files(path))
    cv2, cap = _open(path)
    try:
        return float(cap.get(cv2.CAP_PROP_FPS)), int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    finally:
        cap.release()


def grey_frames(path) -> Iterator[np.ndarray]:
    """Greyscale frames of the video or image folder, first frame first."""
    path = Path(path)
    if path.is_dir():
        cv2 = _cv2()
        for file in _image_files(path):
            yield _read_image(cv2, file, cv2.IMREAD_GRAYSCALE)
        return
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
    path = Path(path)
    if path.is_dir():
        cv2 = _cv2()
        files = _image_files(path)
        if not 0 <= index < len(files):
            raise ValueError(f"no frame {index} in {path}")
        return _read_image(cv2, files[index], cv2.IMREAD_COLOR)
    cv2, cap = _open(path)
    try:
        cap.set(cv2.CAP_PROP_POS_FRAMES, index)
        ok, frame = cap.read()
        if not ok:
            raise ValueError(f"no frame {index} in {path}")
        return frame
    finally:
        cap.release()


def grey_frame(path, index: int) -> np.ndarray:
    """Greyscale frame ``index`` of a video or image folder."""
    return _cv2().cvtColor(colour_frame(path, index), _cv2().COLOR_BGR2GRAY)


def write_tracks(result: TrackedPoints, fps: float, dest, *, name: str,
                 m_per_px: float, rsp_frame: int | None = None,
                 casting_direction: str = "right", butt: str = "butt",
                 rod: str = "rod") -> Path:
    """Write the tracks as a stroke track folder (``tracks.json`` + ``tracks.csv``).

    Points ``butt`` and ``rod`` make the stroke; rows where either has no
    position are left out.  Every other point is written as extra columns.
    RSP is ``rsp_frame`` if given, else the first frame.
    """
    ib, ir = result.names.index(butt), result.names.index(rod)
    keep = np.isfinite(result.points[:, ib]).all(axis=1) & \
        np.isfinite(result.points[:, ir]).all(axis=1)
    t = np.flatnonzero(keep) / fps
    rsp_t = t[0] if rsp_frame is None else rsp_frame / fps
    extra = {point: result.points[keep, k] for k, point in enumerate(result.names)
             if point not in (butt, rod)}
    tracks = StrokeTracks(name=name, t=t, butt=result.points[keep, ib],
                          rod=result.points[keep, ir], rsp_t=float(rsp_t),
                          units="px", m_per_unit=m_per_px, y_axis="down",
                          casting_direction=casting_direction, fps=fps,
                          extra=extra)
    return save_tracks(tracks, dest)


def enhance(grey: np.ndarray, background: np.ndarray | None = None, *,
            subtract: bool = False, stretch: bool = False,
            clahe: bool = False) -> np.ndarray:
    """Enhance one greyscale frame before tracking; each step is optional.

    ``subtract`` removes ``background`` (clipped at zero, so bright features
    stay), ``stretch`` maps the 1st-99th percentile to 0-255, and ``clahe`` is
    local contrast equalisation.  With all off the frame is returned unchanged.
    """
    img = grey
    if subtract:
        if background is None:
            raise ValueError("subtracting needs a background frame")
        img = np.clip(img.astype(np.int16) - background.astype(np.int16),
                      0, 255).astype(np.uint8)
    if stretch:
        lo, hi = np.percentile(img, (1, 99))
        if hi > lo:
            img = np.clip((img.astype(np.float32) - lo) * 255.0 / (hi - lo),
                          0, 255).astype(np.uint8)
    if clahe:
        img = _cv2().createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(img)
    return img


def background_median(path, fps: float | None = None, n: int = 50) -> np.ndarray:
    """Median of up to ``n`` frames sampled evenly through the clip, as a background."""
    _, n_frames = video_info(path, fps)
    step = max(1, n_frames // n)
    sample = [img for i, img in enumerate(grey_frames(path))
              if i % step == 0][:n]
    return np.median(np.stack(sample), axis=0).astype(np.uint8)
