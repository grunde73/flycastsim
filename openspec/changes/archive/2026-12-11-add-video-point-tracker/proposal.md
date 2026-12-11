# Proposal

## Why

Casting strokes from video need two points tracked on the rod in each frame.
Today the user must track them in another program (Tracker, Kinovea on Windows,
Dartfish) and convert the export by hand, because the library reads only its own
track format. Tracker is old and Intel-only on macOS, and Kinovea is Windows-only.
A small tracker inside the project removes the external tool and produces the
track files directly.

This is a new capability, so a proposal is required (`openspec/config.yaml`:
"new capabilities").

## What Changes

- New `flycastsim.video` subpackage: two-point tracking of a video with OpenCV
  optical flow (`cv2.calcOpticalFlowPyrLK`), a click-to-select UI for the first
  frame and a re-click key for a lost point, and a writer for `tracks.csv` +
  `tracks.json` in the existing `StrokeTracks` format.
- New optional dependency group `video` (`opencv-python`). The core package,
  the `fem` core and the Streamlit app do not require it.
- New example script `examples/track_video.py` that runs the tracker on a
  video file and writes a track folder for `stroke_from_tracks`.
- Tests: a synthetic moving-dot video checks the tracked positions, and an
  install check on macOS (arm64) verifies that the `video` extra imports.
- No change to the track file format, `stroke_from_tracks`, or any existing
  requirement.
- Added after the first GUI test (rod point slid off the rod; a dim rod is hard
  to follow): any number of named points, each placed on its own frame; image
  enhancement before tracking (background subtraction, contrast stretch, CLAHE);
  zoom for placing points; frame-by-frame playback with stop on the first lost
  point; the stroke `butt` and `rod` chosen at export, other points as extra
  columns.
- Added for clips with several casts (m1: 9.7 s of false casting): points
  placed on any frame are tracked both forward and backward in time; between
  two placements of a point the nearer one wins, and frames where the two
  tracks disagree are marked suspect. The casting direction may be left as
  `"auto"` (found from the RSP, change `auto-casting-direction`).
- **Future, not in this change:** reading standard tracking exports (Tracker,
  Kinovea) so tracks can come from other programs. Noted so the format choice
  here does not block it.

## Capabilities

### New Capabilities

- `video-point-tracking`: tracking two rod points through a video with
  optical flow and interactive correction, and writing the result as a
  `StrokeTracks` folder.

### Modified Capabilities

None. The `stroke-extraction` format and behaviour are unchanged.

## Impact

- **Code:** new `src/flycastsim/video/` (tracker, UI, writer), new
  `examples/track_video.py`, new tests under `tests/unit/`.
- **Packaging:** `pyproject.toml` gets a `video` optional dependency
  (`opencv-python`). `uv.lock` and `requirements.txt` change for the extra only;
  `requirements.txt` is generated from the `app` group, so it is not affected.
  Confirm this during implementation.
- **Constraints kept:** `flycastsim.fem` stays plotting-free and does not import
  `flycastsim.video`. The app does not import the video subpackage.
- **Risk:** optical flow can slide onto background texture when the rod blurs,
  giving a clean-looking but wrong track. The re-click key and the existing
  moving-end and coarse-step warnings in `stroke_from_tracks` are the guards.
  Real footage is still needed to judge this; none has been tested yet.
