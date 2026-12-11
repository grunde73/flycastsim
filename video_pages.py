"""Streamlit page *Stroke from video*: track rod points in a local video.

Only layout lives here; tracking, enhancement, drawing and writing are in
:mod:`flycastsim.video`.  The page needs OpenCV (the ``video`` extra) and is
offered only when ``FLYCASTSIM_SHOW_VIDEO`` is on (see ``rod_profile_pages``).
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np
import streamlit as st
from PIL import Image, ImageDraw
from streamlit_image_coordinates import streamlit_image_coordinates

from flycastsim.video import (
    ClipFrames,
    background_median,
    colour_frame,
    crop_around,
    draw_tracks,
    enhance,
    enhanced_bgr,
    grey_frame,
    scale_from_clicks,
    track_named,
    video_info,
    write_tracks,
)

INSTALL_HINT = (
    "Video tracking needs OpenCV. Install it with `uv sync --extra video`, then "
    "start the app with `FLYCASTSIM_SHOW_VIDEO=1 uv run --extra video "
    "streamlit run streamlit_app.py`.")

DEFAULT_POINTS = ["butt", "rod"]
SCALE_END = "Scale end (known length)"
ZOOM_FACTOR = 3          # the zoomed crop is shown at this multiple of frame pixels
SAMPLE_FRAMES = 50       # background median over this many evenly spaced frames

# Tk dialog run as its own process: Tk on macOS must own the main thread.
_PICK = """
import sys, tkinter as tk
from tkinter import filedialog
root = tk.Tk(); root.withdraw(); root.attributes("-topmost", True)
pick = filedialog.askdirectory if sys.argv[1] == "folder" else filedialog.askopenfilename
print(pick(initialdir=sys.argv[2]) or "")
"""


def _browse(kind: str) -> None:
    """Pick a ``file`` or ``folder`` in the system dialog; put it in the path field."""
    start = Path(st.session_state.get("vid_path") or "~").expanduser()
    start = start if start.is_dir() else start.parent
    if not start.is_dir():
        start = Path.home()
    if sys.platform == "darwin":
        # Tk window from a background process opens behind the browser; osascript comes to front.
        what = "folder" if kind == "folder" else "file"
        cmd = ["osascript", "-e", "on run argv", "-e", "activate", "-e",
               f"POSIX path of (choose {what} default location (POSIX file (item 1 of argv)))",
               "-e", "end run", str(start)]
    else:
        cmd = [sys.executable, "-c", _PICK, kind, str(start)]
    out = subprocess.run(cmd, capture_output=True, text=True, check=False)  # noqa: S603  fixed script, local app
    if "(-128)" in out.stderr:   # user pressed Cancel
        return
    if out.returncode != 0:
        st.session_state["vid_browse_error"] = out.stderr.strip().splitlines()[-1:]
    elif out.stdout.strip():
        st.session_state["vid_path"] = out.stdout.strip()


def _opencv_available() -> bool:
    return importlib.util.find_spec("cv2") is not None


@st.cache_data(max_entries=32, show_spinner=False)
def _frame(path: str, index: int) -> np.ndarray:
    return colour_frame(path, index)


@st.cache_data(show_spinner=False)
def _info(path: str, fps: float | None) -> tuple[float, int]:
    return video_info(path, fps)


@st.cache_data(show_spinner=False)
def _background(path: str, fps: float | None, mode: str, index: int) -> np.ndarray:
    if mode == "Median of clip":
        return background_median(path, fps, SAMPLE_FRAMES)
    return grey_frame(path, index)


def _state(path: str) -> dict:
    """Tracking state for ``path``; reset when the user picks another file."""
    store = st.session_state.get("vid")
    if store is None or store["path"] != path:
        store = {"path": path, "names": list(DEFAULT_POINTS),
                 "starts": {name: {} for name in DEFAULT_POINTS},
                 "result": None, "result_opts": None, "m_per_px": None,
                 "length_m": 0.5, "pending": [], "last_click": None,
                 "last_pan": None, "zoom_centre": None, "playing": False}
        st.session_state["vid"] = store
        st.session_state["vid_frame"] = 0
    return store


def _enhancement(n_frames: int) -> dict:
    """Enhancement widgets; returns the options used for tracking and display."""
    with st.expander("Image enhancement before tracking"):
        subtract = st.checkbox("Subtract background", key="vid_sub")
        bg_mode = st.radio("Background", ["Median of clip", "Frame"], horizontal=True,
                           key="vid_bgmode", disabled=not subtract)
        bg_frame = st.number_input("Background frame", 0, n_frames - 1, 0,
                                   key="vid_bgframe",
                                   disabled=not (subtract and bg_mode == "Frame"))
        stretch = st.checkbox("Stretch contrast", key="vid_stretch")
        clahe = st.checkbox("Local contrast (CLAHE)", key="vid_clahe")
    return {"subtract": subtract, "bg_mode": bg_mode, "bg_frame": int(bg_frame),
            "stretch": stretch, "clahe": clahe}


def _background_for(path: str, fps: float | None, opts: dict):
    if not opts["subtract"]:
        return None
    return _background(path, fps, opts["bg_mode"], opts["bg_frame"])


def _to_full(click: dict, origin: tuple[int, int], crop_px: int) -> tuple[float, float]:
    """Full-frame pixel for a click on the displayed (possibly zoomed) image."""
    scale = crop_px / click["width"]          # crop pixels per displayed pixel
    return origin[0] + click["x"] * scale, origin[1] + click["y"] * scale


def _viewer(ctx: dict) -> None:
    """Frame view, playback and point placement (a fragment while playing)."""
    path, fps, n_frames = ctx["path"], ctx["fps"], ctx["n_frames"]
    state, opts = ctx["state"], ctx["opts"]
    names = state["names"]
    if state["playing"]:
        nxt = min(st.session_state.get("vid_frame", 0) + 1, n_frames - 1)
        st.session_state["vid_frame"] = nxt
        result = state["result"]
        failed = result is not None and bool((result.lost[nxt] | result.suspect[nxt]).any())
        if nxt >= n_frames - 1 or (ctx["stop_on_fail"] and failed):
            state["playing"] = False
            st.rerun(scope="app")
    i = st.slider("Frame", 0, n_frames - 1, key="vid_frame")

    frame = _frame(path, i)
    bg = _background_for(path, fps, opts)
    view = enhanced_bgr(frame, bg, subtract=opts["subtract"],
                        stretch=opts["stretch"], clahe=opts["clahe"])
    placed_here = {name: np.array([state["starts"][name][i]])
                   for name in names if i in state["starts"][name]}
    keys = {i: np.vstack(list(placed_here.values()))} if placed_here else {}
    drawn = draw_tracks(view, state["result"], i, keys)
    height, width = drawn.shape[:2]

    targets = names + ([SCALE_END] if ctx["scale_mode"] == "From a known length" else [])
    target = st.radio("A click places", targets, horizontal=True, key="vid_target")
    full = Image.fromarray(np.ascontiguousarray(drawn[:, :, ::-1]))
    if ctx["zoom"]:
        if state["zoom_centre"] is None:
            state["zoom_centre"] = (width / 2, height / 2)
        size = min(2 * ctx["half"], height, width)
        _, origin = crop_around(drawn, state["zoom_centre"], ctx["half"])
        image = full.crop((origin[0], origin[1], origin[0] + size, origin[1] + size))
        image = image.resize((size * ZOOM_FACTOR, size * ZOOM_FACTOR))
        crop_px = size
        overview = full.copy()
        ImageDraw.Draw(overview).rectangle(
            (origin[0], origin[1], origin[0] + size, origin[1] + size),
            outline=(255, 255, 0), width=max(2, width // 300))
        st.caption("Full frame: click to move the zoom")
        pan = streamlit_image_coordinates(overview, width="stretch",
                                          image_format="JPEG", key="vid_overview")
        if pan and pan != state["last_pan"]:
            state["last_pan"] = pan
            state["zoom_centre"] = _to_full(pan, (0, 0), width)
            st.rerun(scope="app")
    else:
        image, origin, crop_px = full, (0, 0), width

    if target == SCALE_END:
        draw = ImageDraw.Draw(image)
        for x, y in state["pending"]:
            cx = (x - origin[0]) * image.width / crop_px
            cy = (y - origin[1]) * image.height / crop_px
            draw.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), outline=(255, 255, 0), width=2)

    if ctx["zoom"]:
        st.caption(f"Zoom x{ZOOM_FACTOR}: click to place {target}")
    # Zoom shown at its own size, so a full-width square crop does not overflow the screen.
    click = streamlit_image_coordinates(image, width=image.width if ctx["zoom"] else "stretch",
                                        image_format="JPEG", key="vid_click")
    if click and click != state["last_click"]:
        state["last_click"] = click
        xy = _to_full(click, origin, crop_px)
        if target == SCALE_END:
            state["pending"].append(xy)
            if len(state["pending"]) == 2:
                state["m_per_px"] = scale_from_clicks(*state["pending"], state["length_m"])
                state["pending"].clear()
        else:
            state["starts"][target][i] = xy
            state["result"] = None
        st.rerun(scope="app")

    if st.button("Clear points on this frame"):
        for name in names:
            state["starts"][name].pop(i, None)
        state["result"] = None
        st.rerun(scope="app")
    result = state["result"]
    if result is not None:
        lost = ", ".join(f"{name} {int(result.lost[:, k].sum())}"
                         for k, name in enumerate(result.names))
        suspect = ", ".join(f"{name} {int(result.suspect[:, k].sum())}"
                            for k, name in enumerate(result.names))
        here = ("lost" if result.lost[i].any()
                else "suspect" if result.suspect[i].any() else "ok")
        st.caption(f"Lost frames: {lost}.  Suspect frames (red): {suspect}.  "
                   f"Frame {i}: {here}.")


def _points_controls(state: dict) -> None:
    col_name, col_add = st.columns([2, 1], vertical_alignment="bottom")
    new = col_name.text_input("New point name", key="vid_newname")
    if col_add.button("Add point") and new.strip() and new.strip() not in state["names"]:
        state["names"].append(new.strip())
        state["starts"][new.strip()] = {}
        st.rerun()


def _tracking(state: dict, path: str, fps: float | None, opts: dict) -> None:
    if st.button("Track clip", type="primary"):
        starts = {name: dict(placed) for name, placed in state["starts"].items() if placed}
        if not starts:
            st.warning("Place at least one point first.")
            return
        bg = _background_for(path, fps, opts)
        frames = ClipFrames(path, fps, transform=lambda g: enhance(
            g, bg, subtract=opts["subtract"], stretch=opts["stretch"], clahe=opts["clahe"]))
        with st.spinner("Tracking..."):
            state["result"] = track_named(frames, starts)
        state["result_opts"] = dict(opts)
        st.rerun()
    if state["result"] is not None and state["result_opts"] != opts:
        st.info("The enhancement changed since the last tracking: track again.")


def _save_section(state: dict, path: Path, fps: float, n_frames: int) -> None:
    st.subheader("Save the track folder")
    result = state["result"]
    tracked = [name for name in state["names"] if state["starts"][name]]
    butt = st.selectbox("Stroke butt point", tracked, key="vid_butt") if tracked else None
    rod_options = [name for name in tracked if name != butt]
    rod = st.selectbox("Stroke rod point", rod_options, key="vid_rod") if rod_options else None
    rsp = st.number_input("RSP frame (0 = first frame)", min_value=0,
                          max_value=n_frames - 1, value=0, key="vid_rsp")
    casting = st.selectbox("The cast goes to", ["auto", "right", "left"], key="vid_casting",
                           help="auto: found from the cast through the RSP frame")
    name = st.text_input("Name", value=path.stem, key="vid_name")
    dest = st.text_input("Folder", value=str(path.parent / f"{path.stem}_tracks"),
                         key="vid_dest")
    ready = (result is not None and state["m_per_px"] is not None
             and butt is not None and rod is not None)
    if not ready:
        st.caption("Track the clip, set a scale, and choose the butt and rod points.")
    folder = Path(dest).expanduser()
    if st.button("Save", disabled=not ready):
        written = write_tracks(result, fps, folder, name=name,
                               m_per_px=state["m_per_px"], rsp_frame=rsp or None,
                               casting_direction=casting, butt=butt, rod=rod)
        st.success(f"Wrote {written}")
    if ready and folder.joinpath("tracks.json").is_file():
        for fname in ("tracks.json", "tracks.csv"):
            st.download_button(f"Download {fname}", data=(folder / fname).read_bytes(),
                               file_name=fname, key=f"vid_dl_{fname}")


def video_tracking_page() -> None:
    """Render the *Stroke from video* section."""
    st.write("""
    # Stroke from video
    Place named points on the rod in a video of a cast.  A point may be placed
    on any frame and is tracked both ways in time; placing it again on another
    frame fixes the frames nearer that one.  Red points are suspect: the tracks
    from two placements disagree there.  Enhance the images if the rod is faint, zoom in to place points,
    play the clip to check the tracks, then save the track folder for the stroke.
    """)
    if not _opencv_available():
        st.info(INSTALL_HINT)
        return
    with st.sidebar:
        ctx = _controls()
    if ctx is None:
        st.info("Choose a video file or image folder in the sidebar.")
        return
    if ctx["state"]["playing"]:
        st.fragment(run_every=1.0 / ctx["rate"])(_viewer)(ctx)
    else:
        _viewer(ctx)
    _save_section(ctx["state"], Path(ctx["path"]), ctx["fps_used"], ctx["n_frames"])


def _controls() -> dict | None:
    """Setup controls (shown in the sidebar); None until a clip is loaded."""
    st.divider()
    path_text = st.text_input("Video file or image folder (path on this computer)",
                              key="vid_path").strip()
    left, right = st.columns(2)
    left.button("Browse file...", on_click=_browse, args=("file",))
    right.button("Browse folder...", on_click=_browse, args=("folder",))
    if err := st.session_state.pop("vid_browse_error", None):
        st.error(f"File dialog failed: {' '.join(err) or 'no message'}")
    if not path_text:
        return None
    path = Path(path_text).expanduser()
    if path.is_dir():
        frame_rate = st.number_input("Frame rate of the images [1/s]", min_value=0.0,
                                     value=500.0, key="vid_fps_folder") or None
    elif path.is_file():
        frame_rate = None
    else:
        st.error(f"No file or folder at {path}")
        return None
    try:
        fps, n_frames = _info(str(path), frame_rate)
    except ValueError as exc:
        st.error(str(exc))
        return None
    if n_frames < 1:
        st.error(f"{path} has no frames")
        return None
    state = _state(str(path))
    st.caption(f"{fps:.4g} frames per second, {n_frames} frames")

    opts = _enhancement(n_frames)
    _points_controls(state)
    zoom = st.checkbox("Zoom in to place points", key="vid_zoom")
    half = st.slider("Zoom half-size [frame px]", 20, 200, 60, key="vid_half") if zoom else 60
    scale_mode = st.radio("Scale", ["Typed metres per pixel", "From a known length"],
                          horizontal=True, key="vid_scale_mode")
    if scale_mode == "Typed metres per pixel":
        state["m_per_px"] = st.number_input("Metres per pixel", min_value=1e-6,
                                            value=state["m_per_px"] or 0.003,
                                            format="%.6f", key="vid_m_per_px")
    else:
        state["length_m"] = st.number_input("Known length [m]", min_value=0.01,
                                            value=state["length_m"], key="vid_length")
        st.caption(f"Scale: {state['m_per_px']:.6g} m per pixel"
                   if state["m_per_px"] else "No scale yet: click the two ends.")

    rate = st.number_input("Playback rate [frames per second]", min_value=1.0,
                           max_value=500.0, value=25.0, key="vid_rate")
    stop_on_fail = st.checkbox("Stop playback at a lost or suspect point", value=True,
                               key="vid_stop")
    if st.button("Pause" if state["playing"] else "Play"):
        state["playing"] = not state["playing"]
        st.rerun()

    _tracking(state, str(path), frame_rate, opts)
    return {"path": str(path), "fps": frame_rate, "fps_used": fps, "n_frames": n_frames,
            "state": state, "opts": opts, "zoom": zoom, "half": half,
            "scale_mode": scale_mode, "stop_on_fail": stop_on_fail, "rate": rate}
