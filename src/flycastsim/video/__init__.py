"""Point tracking in video of a cast (optional: needs the ``video`` extra)."""
from flycastsim.video.overlay import crop_around, draw_tracks, enhanced_bgr
from flycastsim.video.tracker import (
    BLOCK_FRAMES,
    DISAGREE_PX,
    FB_THRESHOLD_PX,
    FLAT_STD,
    ClipFrames,
    TrackedPoints,
    background_median,
    colour_frame,
    enhance,
    grey_frame,
    grey_frames,
    track_named,
    track_points,
    video_info,
    write_tracks,
)
from flycastsim.video.ui import run_tracker, scale_from_clicks

__all__ = [
    "BLOCK_FRAMES",
    "DISAGREE_PX",
    "FB_THRESHOLD_PX",
    "FLAT_STD",
    "ClipFrames",
    "TrackedPoints",
    "background_median",
    "colour_frame",
    "crop_around",
    "draw_tracks",
    "enhance",
    "enhanced_bgr",
    "grey_frame",
    "grey_frames",
    "run_tracker",
    "scale_from_clicks",
    "track_named",
    "track_points",
    "video_info",
    "write_tracks",
]
