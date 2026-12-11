# Design

## Context

The stroke pipeline already reads two tracked rod points per frame from
`tracks.csv` + `tracks.json` (`flycastsim.fem.tracks`, see
`stroke-extraction`). Nothing in the repo reads video. Tracking today happens in
an external program. Checked on this Mac (arm64, Python 3.12, scratch venv):
`opencv-python` 5.1.0 installs, `cv2.VideoWriter` (mp4v) and `VideoCapture`
round-trip a 240 fps clip, and `cv2.calcOpticalFlowPyrLK` follows a synthetic
dot within 0.003 px. Real footage is not yet available.

## Goals / Non-Goals

**Goals:**
- Two points tracked per frame with a click UI, output loadable by `load_tracks`.
- OpenCV only in an optional extra, so the core stays light.

**Non-Goals:**
- Automatic marker detection or tracking without user clicks.
- Reading Tracker/Kinovea exports (noted as a later format target).
- Calibration, `scale`, `rsp` or stroke extraction inside the tracker. Those
  stay in `stroke_from_tracks`, and the user edits the JSON.
- Tracking more than two points.

## Decisions

**Optical flow (LK) over CSRT or template matching.** LK with pyramids tracks a
point directly, costs one call per frame, and matched the synthetic dot. CSRT
gives more robustness against blur and drift but adds per-point state and more
code. Start with LK, and add CSRT only if real footage shows drift. Alternative
rejected: template matching, which needs a fixed template size that changes
as the rod foreshortens.

**Re-track from the click, not a predicted position.** When a point is lost,
the user re-clicks it on that frame and tracking restarts there. No prediction
or interpolation, so a wrong click is visible in the output rather than hidden
in a guess. This is the "lost points are not guessed" requirement.

**Lost detection.** A point is lost when LK reports status 0, its forward-
backward error exceeds `FB_THRESHOLD_PX` (a forward pass then a backward pass
should return to the start point), or its patch is too flat to follow (grey-
level standard deviation below `FLAT_STD`). Forward-backward catches drift onto
background texture that LK status alone misses. It cannot catch a flat patch,
where flow returns to its start, so the flatness check is needed too. Both
constants are named and set on real footage.

**UI: OpenCV highgui.** Mouse callback for two clicks on frame 0, a key to
advance and a key to re-click. No new GUI dependency. The window logic is kept
in one small class so the tracking core runs headless and is tested without a
window.

**Package layout: `flycastsim.video` subpackage, optional extra.** The user chose
this (over a loose example script) so the tool ships with the package. Imports
of `cv2` happen inside the functions that need it, so `import flycastsim` never
touches OpenCV. `pyproject.toml` gets `video = ["opencv-python"]`. The tracking
core (`video/tracker.py`) takes frames as numpy arrays and does not import
`cv2` at module level except through a single guarded import.

**Output via `save_tracks`.** The writer builds a `StrokeTracks` and calls the
existing `save_tracks`, so the format is defined in one place. No new
writer code.

**Example script.** `examples/track_video.py` wraps the subpackage: video in,
track folder out, with `--point` options for a pre-clicked start when re-running.

## Extension: points, enhancement, zoom, playback

**Points as a mapping.** `track_points(frames, starts)` takes
`starts: dict[str, dict[int, (x, y)]]`: for each point name, the frames where it
was placed and where. A point is tracked from its first placed frame, and
restarts at each later placed frame. The result holds `(N, K, 2)` positions and
`(N, K)` lost flags, with point names in order. The two-point call (`butt`,
`rod`) is a wrapper over it. Rejected: a list of points per frame, which makes
re-clicks awkward.

**Enhancement in front of the tracker.** `enhance(grey, background, *, subtract,
stretch, clahe)` works on one frame. The page passes `map(enhance, ...)` to the
tracker. Rejected: writing enhanced frames to disk; it costs space and the
enhancement must not be saved. The background is the median of up to 50 evenly
spaced frames, or a frame the user picks. The flat-patch check runs on the
enhanced frame, so `FLAT_STD` may need retuning per enhancement.

**Playback.** The page advances the frame at a chosen rate (default 25 fps, so
500 fps footage plays 20 times slower). Stop-on-failure checks the lost flags of
the frame shown.

**Zoom.** A click on the full frame picks a centre; a crop around it is shown
enlarged, and a click in the crop places a point. `crop_around` returns the crop
and its origin, so the click maps back to a full-frame pixel. The same approach
is used in `rod_profile_pages.py`.

**Export.** The stroke `butt` and `rod` are chosen when writing (defaults: the
first two names). The others are written as extra columns.

**Both directions of time.** Each placement starts two runs of the same
`_step`: forward over frames in order, backward over frames in reverse. A run
stops when the point is lost or reaches the next placement of that point in
its direction. Per frame, the position comes from the nearer placement (earlier
one on a tie). Where both runs reach a frame and differ by more than
`DISAGREE_PX` (default 3 px, to tune on m1), the point is suspect there. This is
the drift check the forward-backward test lacks: a point locked to background
texture passes that test frame by frame, but its run disagrees with the run
from a later re-click. Suspect points are written, not dropped: one of the two
runs is right, and the user decides by placing again.

**Backward reading in blocks.** The m1 clip is 4855 frames of 1 MB, about 5 GB
grey, so the clip cannot be held. Backward runs read blocks of `BLOCK_FRAMES`
(default 200, about 200 MB) in file order, from the end of the range toward
the start, and step through each block in reverse, carrying the last point
over to the next block. A block read is a seek plus a forward read; an image
folder seeks for free, a video seeks to the nearest key frame. Alternative:
decode the whole clip to a memory-mapped temp file; rejected, it costs 5 GB of
disk and a full pass before the first result.

**Window tool.** `track_points` drops the "frame 0 must be a key frame" rule,
since a point placed on any frame is tracked back to the start.

## Risks / Trade-offs

- **[Background lock-on] → forward-backward check and the re-click key.** Also
  the existing moving-end and coarse-step warnings in `stroke_from_tracks` catch
  some bad tracks downstream.
- **[Motion blur on a fast rod tip] → lower point count per frame, not more code.**
  If the tip blurs too much, track the butt end and a point further up the rod;
  the format already allows that.
- **[Frame timing] → use the video's reported frame rate, check it on the
  first footage.** Some phone exports are variable-rate; a warning is out of
  scope until seen on real footage.
- **[OpenCV wheel size] → optional extra only.** The core install is unchanged.

## Migration Plan

None. New subpackage and extra; no existing behaviour changes. Rollback is
deleting the subpackage, the example and the extra.

## Open Questions

- Forward-backward threshold value. Set on real footage, after the first clip
  is supplied; the tests use the synthetic clip.
- Whether variable frame rate phone video needs handling. Decide when the first
  real clip is tracked.
