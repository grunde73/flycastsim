"""Tests for the video point tracker on synthetic clips (needs the video extra)."""
import dataclasses
import sys

import numpy as np
import pytest

from flycastsim.fem.tracks import load_tracks
from flycastsim.video import scale_from_clicks, track_points, write_tracks
from flycastsim.video.tracker import video_info

pytest.importorskip("cv2")
import cv2


def _dot_frames(xs, y=120, shape=(240, 320), radius=6):
    """Greyscale frames with a bright dot at ``(xs[i], y)`` in frame ``i`` (none if NaN)."""
    for x in xs:
        frame = np.zeros(shape, np.uint8)
        if np.isfinite(x):
            cv2.circle(frame, (int(x), y), radius, 255, -1)
        yield frame


def _two_dot_frames(xs):
    """Frames with two dots moving together, at ``y`` 80 and 160."""
    for x in xs:
        frame = np.zeros((240, 320), np.uint8)
        for y in (80, 160):
            cv2.circle(frame, (int(x), y), 6, 255, -1)
        yield frame


def test_tracks_moving_dot():
    xs = 40 + 3 * np.arange(60)
    frames = list(_dot_frames(xs))
    start = np.array([[xs[0], 120.0], [xs[0], 120.0]])
    res = track_points(frames, {0: start})
    assert res.points.shape == (60, 2, 2)
    assert not res.lost.any()
    assert np.all(np.abs(res.points[:, :, 0] - xs[:, None]) < 1.0)
    assert np.all(np.abs(res.points[:, :, 1] - 120.0) < 1.0)


def test_lost_point_left_blank():
    # The dot leaves the right edge of the frame at about frame 70.
    xs = 40 + 4 * np.arange(100)
    frames = list(_dot_frames(xs))
    start = np.array([[xs[0], 120.0], [xs[0], 120.0]])
    res = track_points(frames, {0: start})
    first_lost = int(np.argmax(res.lost[:, 0]))
    assert 60 < first_lost < 80
    assert np.all(res.lost[first_lost:, 0])
    assert np.all(np.isnan(res.points[first_lost:, 0, :]))
    assert not np.any(np.isnan(res.points[:first_lost, 0, :]))


def test_flat_patch_is_lost():
    # Point 2 sits on empty background, where flow would pass the check.
    xs = 40 + 3 * np.arange(20)
    start = np.array([[xs[0], 120.0], [30.0, 60.0]])
    res = track_points(list(_dot_frames(xs)), {0: start})
    assert not res.lost[:, 0].any()
    assert not res.lost[0, 1]
    assert res.lost[1:, 1].all()
    assert np.all(np.isnan(res.points[1:, 1, :]))


def test_reclick_restarts_from_frame():
    xs = 40 + 3 * np.arange(60)
    frames = list(_dot_frames(xs))
    first = np.array([[xs[0], 120.0], [xs[0], 120.0]])
    again = np.array([[xs[30], 121.0], [xs[30], 121.0]])
    base = track_points(frames, {0: first})
    only = track_points(frames, {30: again})
    res = track_points(frames, {0: first, 30: again})
    # Frames 0-15 are nearer frame 0 (15 is a tie: the earlier wins).
    assert np.array_equal(res.points[:16], base.points[:16], equal_nan=True)
    assert np.array_equal(res.points[16:], only.points[16:], equal_nan=True)
    assert np.allclose(res.points[30], again)
    assert not res.lost.any()


def test_keyframe_on_any_frame():
    xs = 40 + 3 * np.arange(20)
    start = np.array([[xs[5], 120.0], [xs[5], 120.0]])
    res = track_points(list(_dot_frames(xs)), {5: start})
    assert not res.lost.any()
    assert np.all(np.abs(res.points[:, :, 0] - xs[:, None]) < 1.0)


def test_tracks_both_ways():
    from flycastsim.video import track_named

    xs = 40 + 3 * np.arange(60)
    res = track_named(list(_dot_frames(xs)), {"p": {30: [xs[30], 120.0]}})
    assert not res.lost.any() and not res.suspect.any()
    assert np.all(np.abs(res.points[:, 0, 0] - xs) < 1.0)
    assert np.all(np.abs(res.points[:, 0, 1] - 120.0) < 1.0)


def test_nearer_placement_wins():
    from flycastsim.video import track_named

    xs = 40 + 3 * np.arange(50)
    # Placed on the upper dot on frame 10, on the lower dot on frame 40.
    res = track_named(list(_two_dot_frames(xs)),
                      {"p": {10: [xs[10], 80.0], 40: [xs[40], 160.0]}})
    y = res.points[:, 0, 1]
    assert np.all(np.abs(y[:26] - 80.0) < 1.0)      # 0-9 only from 10; 25 is a tie
    assert np.all(np.abs(y[26:] - 160.0) < 1.0)


def test_disagreement_marks_suspect():
    from flycastsim.video import track_named

    xs = 40 + 3 * np.arange(60)
    res = track_named(list(_two_dot_frames(xs)),
                      {"p": {0: [xs[0], 80.0], 40: [xs[40], 160.0]}})
    # Both runs reach frames 1-39 and are 80 px apart there; frames 0 and 40
    # are placements, and after 40 only the forward run reaches.
    assert res.suspect[1:40, 0].all()
    assert not res.suspect[0, 0] and not res.suspect[40:, 0].any()


def test_backward_blocks_match_in_memory(monkeypatch):
    from flycastsim.video import track_named, tracker

    sizes = []

    class Counted(list):
        def __getitem__(self, index):
            if isinstance(index, slice):
                sizes.append(len(range(*index.indices(len(self)))))
            return super().__getitem__(index)

    xs = 40 + 3 * np.arange(30)
    frames = list(_dot_frames(xs))
    # Reference: one run forward over the frames reversed, all in memory.
    ref = track_named(frames[::-1], {"p": {0: [xs[-1], 120.0]}})
    monkeypatch.setattr(tracker, "BLOCK_FRAMES", 7)
    counted = Counted(frames)
    res = track_named(counted, {"p": {29: [xs[-1], 120.0]}})
    assert max(sizes) <= 7 and len(sizes) > 2
    assert np.array_equal(res.points, ref.points[::-1], equal_nan=True)


def test_clip_frames_reads_a_block(tmp_path):
    from flycastsim.video import ClipFrames

    xs = 40 + 3 * np.arange(30)
    clip = ClipFrames(_write_clip(tmp_path / "clip.mp4", xs))
    assert len(clip) == 30
    block = clip[10:17]
    assert len(block) == 7
    assert abs(int(np.argmax(block[0][120])) - xs[10]) <= 6


def _write_clip(path, xs, fps=240.0):
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"),
                             fps, (320, 240))
    for frame in _dot_frames(xs):
        writer.write(cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR))
    writer.release()
    return path


def test_fps_from_video(tmp_path):
    clip = _write_clip(tmp_path / "clip.mp4", 40 + 3 * np.arange(30))
    fps, n_frames = video_info(clip)
    assert fps == pytest.approx(240.0, rel=1e-3)
    assert n_frames == 30


def test_written_folder_loads(tmp_path):
    xs = 40 + 3 * np.arange(60)
    start = np.array([[xs[0], 120.0], [xs[0], 120.0]])
    res = track_points(list(_dot_frames(xs)), {0: start})
    dest = write_tracks(res, 240.0, tmp_path, name="clip", m_per_px=0.003,
                        rsp_frame=10)
    tracks = load_tracks(dest)
    assert np.allclose(tracks.butt[:, 0], xs)
    assert tracks.units == "px"
    assert tracks.fps == 240.0
    assert tracks.m_per_unit == pytest.approx(0.003)
    assert tracks.rsp_t == pytest.approx(10 / 240.0)


def test_lost_frames_left_out_of_table(tmp_path):
    xs = 40 + 4 * np.arange(100)
    start = np.array([[xs[0], 120.0], [xs[0], 120.0]])
    res = track_points(list(_dot_frames(xs)), {0: start})
    kept = int((~res.lost.any(axis=1)).sum())
    assert kept < 100
    tracks = load_tracks(write_tracks(res, 240.0, tmp_path, name="c", m_per_px=0.003))
    assert len(tracks.t) == kept


def test_auto_direction_written_and_converts(tmp_path):
    from flycastsim.fem import load_stroke
    from flycastsim.fem.tracks import stroke_from_tracks, tracks_from_stroke
    from flycastsim.video import TrackedPoints

    tr = tracks_from_stroke(load_stroke("cast1"), m_per_px=0.003)
    pts = np.stack([tr.butt, tr.rod], axis=1)
    no = np.zeros(pts.shape[:2], bool)
    res = TrackedPoints(names=("butt", "rod"), points=pts, lost=no, suspect=no)
    rsp = int(np.argmin(np.abs(tr.t - tr.rsp_t)))
    loaded = load_tracks(write_tracks(res, tr.fps, tmp_path, name="c",
                                      m_per_px=0.003, rsp_frame=rsp))
    assert loaded.casting_direction == "auto"
    stroke = stroke_from_tracks(loaded, smoothing=False).stroke
    assert stroke.meta["source"]["casting_direction"] == "right"


def test_scale_from_known_length():
    assert scale_from_clicks((100, 100), (400, 100), 0.5) == pytest.approx(0.5 / 300)


def test_rsp_defaults_to_first_frame(tmp_path):
    xs = 40 + 3 * np.arange(60)
    start = np.array([[xs[0], 120.0], [xs[0], 120.0]])
    res = track_points(list(_dot_frames(xs)), {0: start})
    tracks = load_tracks(write_tracks(res, 240.0, tmp_path, name="c", m_per_px=0.003))
    assert tracks.rsp_t == pytest.approx(0.0)


def test_overlay_marks_points():
    from flycastsim.video import draw_tracks

    frame = np.zeros((60, 80, 3), np.uint8)
    start = np.array([[40.0, 30.0], [40.0, 30.0]])
    res = track_points(list(_dot_frames(40 + 3 * np.arange(10), y=30)), {0: start})
    out = draw_tracks(frame, res, 0, {0: start})
    assert frame.sum() == 0             # input untouched
    assert out[30, 40].any()            # points drawn at their position
    from flycastsim.video.overlay import SUSPECT_COLOUR

    marked = dataclasses.replace(res, suspect=np.ones_like(res.suspect))
    assert tuple(draw_tracks(frame, marked, 1, {})[30, 43]) == SUSPECT_COLOUR


def test_folder_natural_order(tmp_path):
    from flycastsim.video import grey_frames
    from flycastsim.video.tracker import video_info

    # Written out of order on purpose; img10 must come after img2.
    for name, x in (("img10.png", 100), ("img2.png", 40)):
        frame = np.zeros((60, 160), np.uint8)
        cv2.circle(frame, (x, 30), 4, 255, -1)
        cv2.imwrite(str(tmp_path / name), frame)
    (tmp_path / "Thumbs.db").write_bytes(b"x")          # not a frame: ignored
    frames = list(grey_frames(tmp_path))
    assert len(frames) == 2
    assert frames[0][30, 40] > 0 and frames[1][30, 100] > 0
    assert video_info(tmp_path, fps=500.0) == (500.0, 2)


def test_folder_needs_fps(tmp_path):
    from flycastsim.video import run_tracker

    cv2.imwrite(str(tmp_path / "img1.png"), np.zeros((20, 20), np.uint8))
    with pytest.raises(ValueError, match="fps"):
        run_tracker(tmp_path, tmp_path / "out", name="c", m_per_px=0.003)


def test_point_starts_later():
    from flycastsim.video import track_named

    xs = 40 + 3 * np.arange(40.0)
    xs[:12] = np.nan                    # the dot shows from frame 12
    frames = list(_dot_frames(xs))
    starts = {"butt": {20: [xs[20], 120.0]},
              "tip": {20: [xs[20], 120.0]}}
    res = track_named(frames, starts)
    assert res.names == ("butt", "tip")
    assert np.all(np.isnan(res.points[:12, 1])) and res.lost[:12, 1].all()
    assert not res.lost[12:, 1].any()
    assert np.all(np.abs(res.points[12:, 1, 0] - xs[12:]) < 1.0)


def test_background_subtraction():
    from flycastsim.video import enhance

    background = np.full((60, 80), 50, np.uint8)
    frame = background.copy()
    cv2.circle(frame, (40, 30), 5, 255, -1)
    out = enhance(frame, background, subtract=True)
    assert out[30, 40] > 150          # the dot remains
    assert out[5, 5] == 0             # the background is removed


def test_enhancement_off_is_identity():
    from flycastsim.video import enhance

    frame = np.random.default_rng(0).integers(0, 255, (60, 80), dtype=np.uint8)
    assert np.array_equal(enhance(frame), frame)


def test_background_median_has_no_moving_dot(tmp_path):
    from flycastsim.video import background_median

    clip = _write_clip(tmp_path / "clip.mp4", 40 + 3 * np.arange(30))
    background = background_median(clip, n=50)
    assert background.max() < 128     # the dot is at each pixel for only a frame or two


def test_extra_point_written(tmp_path):
    from flycastsim.fem.tracks import load_tracks
    from flycastsim.video import track_named, write_tracks

    xs = 40 + 3 * np.arange(40)
    frames = list(_dot_frames(xs))
    starts = {"butt": {0: [xs[0], 120.0]}, "rod": {0: [xs[0], 120.0]},
              "tip": {0: [xs[0], 120.0]}}
    res = track_named(frames, starts)
    tracks = load_tracks(write_tracks(res, 240.0, tmp_path, name="c",
                                      m_per_px=0.003))
    assert "tip" in tracks.extra
    assert tracks.butt.shape == (40, 2)


def test_crop_maps_to_frame():
    from flycastsim.video import crop_around

    frame = np.zeros((100, 120), np.uint8)
    frame[7, 5] = 255
    crop, (x0, y0) = crop_around(frame, (2, 3), 10)     # near the corner
    assert (x0, y0) == (0, 0)
    cy, cx = np.argwhere(crop == 255)[0]
    assert (x0 + cx, y0 + cy) == (5, 7)
    crop, (x0, y0) = crop_around(frame, (60, 50), 10)   # interior
    assert crop.shape == (20, 20) and (x0, y0) == (50, 40)


def test_missing_opencv_message(monkeypatch):
    monkeypatch.setitem(sys.modules, "cv2", None)
    with pytest.raises(ImportError, match="uv sync --extra video"):
        track_points(list(_dot_frames([40])), {0: np.zeros((2, 2))})
