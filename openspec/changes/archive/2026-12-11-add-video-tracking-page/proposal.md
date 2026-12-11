# Proposal

## Why

The video tracker (`add-video-point-tracker`) runs in its own OpenCV window. The
Streamlit app is where the rest of the workflow already lives, and a browser
page is easier to use on a laptop: load a clip, click the two points on a
frame, see the tracked points, and download the track folder. It also lets
the user go on to the stroke in the same session.

This is a new capability, so a proposal is required (`openspec/config.yaml`:
"new capabilities"). It also changes the app's section list, which the
`app-navigation` spec fixes.

## What Changes

- New **"Stroke from video"** section in the app, offered only when the
  `FLYCASTSIM_SHOW_VIDEO` switch is on, following the pattern of
  `FLYCASTSIM_SHOW_CAST`. The switch is off by default, so the deployed app
  (which does not install OpenCV) is unchanged.
- The page loads a video from a local path, shows frames with a slider, takes
  the two points by clicking (as in the existing app image clicks), runs the
  tracker from `flycastsim.video`, overlays the result and lists lost frames.
  Scale is typed or from two clicks on a known length. RSP frame is optional.
- The page writes the track folder to a folder the user names and offers the
  `tracks.json` / `tracks.csv` for download. It does not run the stroke
  conversion; the existing workflow handles that.
- Computation stays in `flycastsim.video`. The page only calls the public API.
- **Local only.** The page is for running the app on the user's own machine
  with `uv run --extra video streamlit run streamlit_app.py`. It is not
  offered on the Streamlit Cloud deployment.

## Capabilities

### New Capabilities

- `video-tracking-page`: the app page that tracks two rod points in a local
  video, with clicks on the frame, a result overlay, and a track folder output.

### Modified Capabilities

- `app-navigation`: the default section list is extended by a switch for the
  video page; with both switches off, the list is unchanged.

## Impact

- **Code:** `rod_profile_pages.py` or a new `video_pages.py` (page logic, thin),
  `streamlit_app.py` (section list), `flycastsim/video` (a helper that returns
  overlay frames and a per-frame view model, so the page stays thin).
- **Dependencies:** `opencv-python` (from the existing `video` extra). The `app`
  group is unchanged, so `requirements.txt` does not change.
- **Tests:** unit test for the switch parsing and section list; the page itself
  is checked by hand, since Streamlit pages are not unit tested here.
- **Risk:** the page is only as good as the tracker. Until task 3.1 of
  `add-video-point-tracker` is done on real footage, the tracker's thresholds
  are untuned.
