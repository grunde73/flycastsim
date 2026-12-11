# Tasks

## 1. Switch and section

- [x] 1.1 Add `video_page_enabled()` next to `cast_page_enabled()` in `rod_profile_pages.py`, reading `FLYCASTSIM_SHOW_VIDEO` with the same accepted values. Verify: `tests/unit/test_app_navigation.py::test_video_switch_values` passes.
- [x] 1.2 In `streamlit_app.py`, add "Stroke from video" after "Rod parameters" and before "Sample fly cast", only when the switch is on. Verify: `test_app_navigation.py` lists the sections for switch on, off, and both on.
- [x] 1.3 Update `test_default_sections_hide_cast` so it covers both switches unset. Verify: test passes.

## 2. Page logic

- [x] 2.1 Add a `flycastsim.video` helper that draws the overlay for one frame from a `TrackedPoints` (points, lost markers, key-frame markers). Verify: unit test on a synthetic frame checks the marker pixels.
- [x] 2.2 Create `video_pages.py` with the page: local path input, frame slider, click capture via `streamlit-image-coordinates`, scale and RSP inputs, track button, overlay, lost-frame list, save button and download. Only public API. Verify: `tests/unit/test_architecture.py::test_app_imports_only_public_api` passes.
- [x] 2.3 Show the install message when OpenCV is missing. Verify: `test_app_navigation.py::test_video_section_without_opencv` (OpenCV reported missing).

- [x] 2.4 Page takes an image folder as well as a file; a frame-rate field appears for a folder. Verify: manual check with the raw TIFF folder in 3.1.
- [x] 2.5 "Browse file" and "Browse folder" buttons open the system file dialog (`osascript` on macOS, which comes to the front; Tk in a subprocess elsewhere) and fill the path field. Verify: `test_app_navigation.py::test_browse_fills_path` with the dialog stubbed; the dialog itself by manual run.

## 4. Page extension (points, enhancement, zoom, playback)

- [x] 4.1 Named points: a name field and "Add point"; placement on the frame where a point first appears; re-click restarts it. Verify: manual run in the browser.
- [x] 4.2 Zoom: full frame (full page width) with the crop box, zoomed crop below it; a click on the full frame moves the crop, a click in the crop places the point through `crop_around`; no mode switch. Verify: `test_video_tracker.py::test_crop_maps_to_frame`; panning and clicks by manual run.
- [x] 4.3 Enhancement controls (subtract, stretch, CLAHE) and background choice (median of clip or a frame). Verify: manual run; the tracked result looks right on the clip.
- [x] 4.4 Frame-by-frame playback at a chosen rate, with stop on the first lost point. Verify: manual run.
- [x] 4.5 Save: choose the stroke `butt` and `rod`; other points as extra columns. Verify: saved folder loads with `load_tracks`.

- [x] 4.6 Casting direction choice `auto` (default), `right`, `left` in the save section. Needs `auto-casting-direction` and `add-video-point-tracker` 7.5. Verify: manual save; folder holds `auto`.
- [x] 4.7 Suspect points: own colour in the overlay, suspect-frame count per point in the caption, playback stops at a suspect point when stop on failure is on. Needs `add-video-point-tracker` 7.2-7.3. Verify: manual run on m1.
- [x] 4.8 Placement text: the page intro says a point may be placed on any frame and is tracked both ways. Verify: `test_video_section_renders` still passes.

## 3. Checks

- [x] 3.1 Manual run: `FLYCASTSIM_SHOW_VIDEO=1 uv run --extra video streamlit run streamlit_app.py`, track a real clip, save, and compare the folder with the one from `examples/track_video.py` on the same clip. Verify: the two folders match.
- [x] 3.2 Run `uv run ruff check .`, `uv run lint-imports`, `uv run pytest`. Verify: all pass.
- [x] 3.3 Run `openspec validate add-video-tracking-page --strict`. Verify: passes.
- [x] 3.4 Document the switch in `README.md` and `.github/copilot-instructions.md` (run command). Verify: `git diff` shows the new lines.

## Workflow follow-up

- Tune the tracker thresholds on real footage (`add-video-point-tracker` task 3.1), then archive this change with `/opsx:archive`.
