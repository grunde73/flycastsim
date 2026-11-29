"""Streamlit page *Stroke from video*: track the rod points in a local video.

Only layout lives here; the tracking, drawing and writing are in
:mod:`flycastsim.video`.  The page needs OpenCV (the ``video`` extra) and is
offered only when ``FLYCASTSIM_SHOW_VIDEO`` is on (see ``rod_profile_pages``).
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import streamlit as st
from PIL import Image, ImageDraw
from streamlit_image_coordinates import streamlit_image_coordinates

from flycastsim.video import (
    colour_frame,
    draw_tracks,
    grey_frames,
    scale_from_clicks,
    track_points,
    video_info,
    write_tracks,
)

INSTALL_HINT = (
    "Video tracking needs OpenCV. Install it with `uv sync --extra video`, then "
    "start the app with `FLYCASTSIM_SHOW_VIDEO=1 uv run --extra video "
    "streamlit run streamlit_app.py`.")

POINTS = "Points: butt, then rod"
SCALE_ENDS = "Scale: the two ends of a known length"
#: Clicks needed for each target.
NEEDED = {POINTS: 2, SCALE_ENDS: 2}


def _opencv_available() -> bool:
    return importlib.util.find_spec("cv2") is not None


@st.cache_data(max_entries=32, show_spinner=False)
def _frame(path: str, index: int) -> np.ndarray:
    return colour_frame(path, index)


@st.cache_data(show_spinner=False)
def _info(path: str) -> tuple[float, int]:
    return video_info(path)


def _state(path: str) -> dict:
    """Tracking state for ``path``; reset when the user picks another file."""
    store = st.session_state.get("vid")
    if store is None or store["path"] != path:
        store = {"path": path, "keys": {}, "result": None, "m_per_px": None,
                 "length_m": 0.5, "pending": None, "last_click": None}
        st.session_state["vid"] = store
    return store


def _pending(state: dict, target: str, frame: int) -> list:
    """Clicks given so far for ``target`` on ``frame``."""
    pend = state["pending"]
    if pend is None or pend["target"] != target or pend["frame"] != frame:
        pend = {"target": target, "frame": frame, "pts": []}
        state["pending"] = pend
    return pend["pts"]


def _finish(state: dict, target: str, frame: int) -> None:
    """Use the clicks once the target has all its points."""
    pts = state["pending"]["pts"]
    if target == POINTS:
        state["keys"][frame] = np.array(pts, dtype=np.float64)
        state["result"] = None
    else:
        state["m_per_px"] = scale_from_clicks(pts[0], pts[1], state["length_m"])
    pts.clear()


def _scale_controls(state: dict) -> str:
    """Scale inputs; returns the mode chosen."""
    mode = st.radio("Scale", ["Typed metres per pixel", "From a known length"],
                    horizontal=True, key="vid_scale_mode")
    if mode == "Typed metres per pixel":
        state["m_per_px"] = st.number_input(
            "Metres per pixel", min_value=1e-6, value=state["m_per_px"] or 0.003,
            format="%.6f", key="vid_m_per_px")
    else:
        state["length_m"] = st.number_input(
            "Known length [m]", min_value=0.01, value=state["length_m"],
            key="vid_length")
        if state["m_per_px"]:
            st.caption(f"Scale: {state['m_per_px']:.6g} m per pixel")
        else:
            st.caption("No scale yet: use the click target *Scale* on a frame.")
    return mode


def video_tracking_page() -> None:
    """Render the *Stroke from video* section."""
    st.write("""
    # Stroke from video
    Track the **butt** and **rod** points on the rod in a video of a cast, then
    save the track folder.  Set the points on frame 0 (click the butt, then the
    rod), step through the clip, and track.  Lost points are not guessed: set
    them again on a later frame and track again.  The folder feeds
    *stroke_from_tracks*.
    """)
    if not _opencv_available():
        st.info(INSTALL_HINT)
        return

    path_text = st.text_input("Video file (path on this computer)",
                              key="vid_path").strip()
    if not path_text:
        return
    path = Path(path_text).expanduser()
    if not path.is_file():
        st.error(f"No file at {path}")
        return
    try:
        fps, n_frames = _info(str(path))
    except ValueError as exc:
        st.error(str(exc))
        return
    if n_frames < 1:
        st.error(f"{path} has no frames")
        return
    state = _state(str(path))
    st.caption(f"{fps:.4g} frames per second, {n_frames} frames")

    frame_i = st.slider("Frame", 0, n_frames - 1, 0, key="vid_frame")
    mode = _scale_controls(state)
    targets = [POINTS] + ([SCALE_ENDS] if mode == "From a known length" else [])
    target = st.radio("Clicks on the frame set", targets, horizontal=True,
                      key="vid_target")

    frame = _frame(str(path), frame_i)
    overlay = draw_tracks(frame, state["result"], frame_i, state["keys"])
    shown = Image.fromarray(np.ascontiguousarray(overlay[:, :, ::-1]))
    pts = _pending(state, target, frame_i)
    draw = ImageDraw.Draw(shown)
    for x, y in pts:
        draw.ellipse((x - 5, y - 5, x + 5, y + 5), outline=(255, 255, 0), width=2)
    click = streamlit_image_coordinates(shown, width="stretch",
                                        image_format="JPEG", key="vid_click")
    if click and click != state["last_click"]:
        state["last_click"] = click
        scale = frame.shape[1] / click["width"]    # frame px per display px
        pts.append((click["x"] * scale, click["y"] * scale))
        if len(pts) == NEEDED[target]:
            _finish(state, target, frame_i)
        st.rerun()
    if pts:
        st.caption(f"Click {len(pts) + 1} of {NEEDED[target]} for {target.lower()}.")

    if st.button("Track clip", type="primary"):
        if 0 not in state["keys"]:
            st.warning("Set the points on frame 0 first.")
        else:
            with st.spinner("Tracking..."):
                state["result"] = track_points(grey_frames(path), state["keys"])
            st.rerun()
    result = state["result"]
    if result is not None:
        st.caption(f"Lost frames: butt {int(result.lost[:, 0].sum())}, "
                   f"rod {int(result.lost[:, 1].sum())}")

    _save_section(state, path, fps, n_frames, result)


def _save_section(state, path, fps, n_frames, result) -> None:
    st.subheader("Save the track folder")
    rsp = st.number_input("RSP frame (0 = first frame)", min_value=0,
                          max_value=n_frames - 1, value=0, key="vid_rsp")
    casting = st.selectbox("The cast goes to", ["right", "left"],
                           key="vid_casting")
    name = st.text_input("Name", value=path.stem, key="vid_name")
    dest = st.text_input("Folder", value=str(path.parent / f"{path.stem}_tracks"),
                         key="vid_dest")
    ready = result is not None and state["m_per_px"] is not None
    if not ready:
        st.caption("Track the clip and set a scale before saving.")
    if st.button("Save", disabled=not ready):
        written = write_tracks(result, fps, Path(dest).expanduser(), name=name,
                               m_per_px=state["m_per_px"],
                               rsp_frame=rsp or None, casting_direction=casting)
        st.success(f"Wrote {written}")
    if ready and Path(dest).expanduser().joinpath("tracks.json").is_file():
        folder = Path(dest).expanduser()
        for fname in ("tracks.json", "tracks.csv"):
            st.download_button(f"Download {fname}",
                               data=(folder / fname).read_bytes(), file_name=fname,
                               key=f"vid_dl_{fname}")
