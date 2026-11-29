"""Tests for the video point tracker on synthetic clips (needs the video extra)."""
import sys

import numpy as np
import pytest

from flycastsim.fem.tracks import load_tracks
from flycastsim.video import scale_from_clicks, track_points, write_tracks
from flycastsim.video.tracker import video_info

pytest.importorskip("cv2")
import cv2


def _dot_frames(xs, y=120, shape=(240, 320), radius=6):
    """Greyscale frames with a bright dot at ``(xs[i], y)`` in frame ``i``."""
    for x in xs:
        frame = np.zeros(shape, np.uint8)
        cv2.circle(frame, (int(x), y), radius, 255, -1)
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
    again = np.array([[xs[30], 120.0], [xs[30], 120.0]])
    base = track_points(frames, {0: first})
    res = track_points(frames, {0: first, 30: again})
    assert np.array_equal(res.points[:30], base.points[:30], equal_nan=True)
    assert np.allclose(res.points[30], again)
    assert not res.lost.any()


def test_first_keyframe_must_be_frame_zero():
    frames = list(_dot_frames([40, 43]))
    with pytest.raises(ValueError, match="frame 0"):
        track_points(frames, {1: np.zeros((2, 2))})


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


def test_missing_opencv_message(monkeypatch):
    monkeypatch.setitem(sys.modules, "cv2", None)
    with pytest.raises(ImportError, match="uv sync --extra video"):
        track_points(list(_dot_frames([40])), {0: np.zeros((2, 2))})
