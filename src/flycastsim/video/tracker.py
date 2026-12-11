"""Track rod points through a video with optical flow.

Each point is followed frame to frame with pyramidal Lucas-Kanade flow, both
forward and backward in time from every frame where the user placed it.  A
forward-backward check (track one frame on, then back) marks a point as
lost when it does not return within :data:`FB_THRESHOLD_PX` of where it
started.  A point whose patch is too flat to follow (grey-level standard
deviation below :data:`FLAT_STD`) is lost too, since flow on a flat patch
returns to its start and would pass the check.  A lost point stays lost until
the run from another placement reaches it, so no position is ever guessed.
Where the runs from two placements disagree by more than :data:`DISAGREE_PX`
the point is marked suspect.
"""
from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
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

#: Distance [px] between the runs from two placements above which a point is
#: suspect.
# shortcut: fixed, not yet set on real footage; tune on m1 (design.md open questions)
DISAGREE_PX = 3.0

#: Frames read at once, so a long clip is never held whole (m1: 200 MB).
BLOCK_FRAMES = 200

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
        lost: ``(N, K)`` booleans, True where the point has no position.
        suspect: ``(N, K)`` booleans, True where the runs from two placements
            both reach the frame and differ by more than :data:`DISAGREE_PX`.
    """

    names: tuple[str, ...]
    points: np.ndarray
    lost: np.ndarray
    suspect: np.ndarray


class ClipFrames:
    """Greyscale frames of a video or image folder, read a block at a time.

    Only slices are supported: ``clip[a:b]`` reads frames ``a`` to ``b - 1``
    (a seek, then a forward read), so the tracker never holds the whole clip.
    ``transform`` (for example :func:`enhance`) is applied to each frame read.
    """

    def __init__(self, path, fps: float | None = None, transform=None):
        self.path = Path(path)
        self.transform = transform
        self._n = video_info(self.path, fps)[1]

    def __len__(self) -> int:
        return self._n

    def __getitem__(self, index: slice) -> list[np.ndarray]:
        lo, hi, step = index.indices(self._n)
        if step != 1:
            raise ValueError("ClipFrames reads forward slices only")
        frames = grey_frames(self.path, lo, hi)
        return [self.transform(g) for g in frames] if self.transform else list(frames)


def track_named(frames: Sequence[np.ndarray],
                starts: dict[str, dict[int, Sequence[float]]]) -> TrackedPoints:
    """Track named points through greyscale frames, both ways in time.

    Args:
        frames: Greyscale ``uint8`` images, frame 0 first: a list, or a
            :class:`ClipFrames`.  Read by slices of :data:`BLOCK_FRAMES`.
        starts: Point name -> {frame index: (x, y) pixel position}.  From each
            placement the point is tracked forward and backward until it is
            lost or reaches another placement.  Each frame takes the run from
            the nearer placement (the earlier on a tie), or the other run
            where the nearer one lost the point.

    Returns:
        The :class:`TrackedPoints` for every frame.
    """
    if not starts:
        raise ValueError("give at least one point")
    names = tuple(starts)
    placed = [{int(i): np.asarray(xy, dtype=np.float64)
               for i, xy in starts[name].items()} for name in names]
    cv2 = _cv2()
    fwd = _sweep(cv2, frames, placed, reverse=False)
    bwd = _sweep(cv2, frames, placed, reverse=True)
    n = len(fwd)
    idx = np.arange(n)
    points = np.full_like(fwd, np.nan)
    suspect = np.zeros((n, len(names)), dtype=bool)
    for k, at in enumerate(placed):
        if not at:
            continue
        keys = np.array(sorted(at))
        prev_i = np.searchsorted(keys, idx, side="right") - 1
        next_i = np.searchsorted(keys, idx, side="left")
        before = np.where(prev_i >= 0, idx - keys[np.maximum(prev_i, 0)], np.inf)
        after = np.where(next_i < keys.size,
                         keys[np.minimum(next_i, keys.size - 1)] - idx, np.inf)
        f, b = fwd[:, k], bwd[:, k]
        f_ok, b_ok = np.isfinite(f).all(axis=1), np.isfinite(b).all(axis=1)
        use_f = f_ok & ((before <= after) | ~b_ok)
        points[:, k] = np.where(use_f[:, None], f, b)
        suspect[:, k] = f_ok & b_ok & (np.hypot(*(f - b).T) > DISAGREE_PX)
    return TrackedPoints(names=names, points=points,
                         lost=~np.isfinite(points).all(axis=2), suspect=suspect)


def _sweep(cv2, frames, placed: list[dict], *, reverse: bool) -> np.ndarray:
    """``(N, K, 2)`` positions tracked one way in time; NaN where no run reaches.

    Each point restarts at each of its placements and runs until lost.  The
    frames are read in blocks of :data:`BLOCK_FRAMES`, stepped in reverse for
    a backward run.
    """
    n = len(frames)
    out = np.full((n, len(placed), 2), np.nan)
    pts = np.full((len(placed), 2), np.nan)
    prev = None
    lows = range(0, n, BLOCK_FRAMES)
    for lo in reversed(lows) if reverse else lows:
        block = frames[lo:min(lo + BLOCK_FRAMES, n)]
        for j in range(len(block) - 1, -1, -1) if reverse else range(len(block)):
            i, img = lo + j, block[j]
            here = np.array([i in at for at in placed], dtype=bool)
            running = np.isfinite(pts[:, 0]) & ~here
            if prev is not None and running.any():
                new_pts, ok = _step(cv2, prev, img, pts[running])
                pts[running] = np.where(ok[:, None], new_pts, np.nan)
            for k in np.flatnonzero(here):
                pts[k] = placed[k][i]
            out[i] = pts
            prev = img
        del block                   # free it before the next block is read
    return out


def track_points(frames: Sequence[np.ndarray],
                 keyframes: dict[int, np.ndarray]) -> TrackedPoints:
    """Track the two points ``butt`` and ``rod`` through greyscale frames.

    Args:
        frames: Greyscale ``uint8`` images, frame 0 first (see
            :func:`track_named`).
        keyframes: Frame index -> ``(2, 2)`` array with the ``butt`` and ``rod``
            pixel positions on that frame.  Any frame may be a key frame; each
            is tracked both ways in time.
    """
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


def grey_frames(path, start: int = 0, stop: int | None = None) -> Iterator[np.ndarray]:
    """Greyscale frames ``start`` to ``stop - 1`` (default: all) of the video or image folder."""
    path = Path(path)
    if path.is_dir():
        cv2 = _cv2()
        for file in _image_files(path)[start:stop]:
            yield _read_image(cv2, file, cv2.IMREAD_GRAYSCALE)
        return
    cv2, cap = _open(path)
    try:
        if start:
            cap.set(cv2.CAP_PROP_POS_FRAMES, start)
        i = start
        while stop is None or i < stop:
            ok, frame = cap.read()
            if not ok:
                return
            yield cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            i += 1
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
                 casting_direction: str = "auto", butt: str = "butt",
                 rod: str = "rod") -> Path:
    """Write the tracks as a stroke track folder (``tracks.json`` + ``tracks.csv``).

    Points ``butt`` and ``rod`` make the stroke; rows where either has no
    position are left out.  Every other point is written as extra columns.
    RSP is ``rsp_frame`` if given, else the first frame.  The casting
    direction defaults to ``"auto"``: found from the cast through the RSP.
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
