# Tasks

## 1. Switch and section

- [x] 1.1 Add `video_page_enabled()` next to `cast_page_enabled()` in `rod_profile_pages.py`, reading `FLYCASTSIM_SHOW_VIDEO` with the same accepted values. Verify: `tests/unit/test_app_navigation.py::test_video_switch_values` passes.
- [x] 1.2 In `streamlit_app.py`, add "Stroke from video" after "Rod parameters" and before "Sample fly cast", only when the switch is on. Verify: `test_app_navigation.py` lists the sections for switch on, off, and both on.
- [x] 1.3 Update `test_default_sections_hide_cast` so it covers both switches unset. Verify: test passes.

## 2. Page logic

- [x] 2.1 Add a `flycastsim.video` helper that draws the overlay for one frame from a `TrackedPoints` (points, lost markers, key-frame markers). Verify: unit test on a synthetic frame checks the marker pixels.
- [x] 2.2 Create `video_pages.py` with the page: local path input, frame slider, click capture via `streamlit-image-coordinates`, scale and RSP inputs, track button, overlay, lost-frame list, save button and download. Only public API. Verify: `tests/unit/test_architecture.py::test_app_imports_only_public_api` passes.
- [x] 2.3 Show the install message when OpenCV is missing. Verify: `test_app_navigation.py::test_video_section_without_opencv` (OpenCV reported missing).

## 3. Checks

- [ ] 3.1 Manual run: `FLYCASTSIM_SHOW_VIDEO=1 uv run --extra video streamlit run streamlit_app.py`, track a real clip, save, and compare the folder with the one from `examples/track_video.py` on the same clip. Verify: the two folders match.
- [x] 3.2 Run `uv run ruff check .`, `uv run lint-imports`, `uv run pytest`. Verify: all pass.
- [x] 3.3 Run `openspec validate add-video-tracking-page --strict`. Verify: passes.
- [x] 3.4 Document the switch in `README.md` and `.github/copilot-instructions.md` (run command). Verify: `git diff` shows the new lines.

## Workflow follow-up

- Tune the tracker thresholds on real footage (`add-video-point-tracker` task 3.1), then archive this change with `/opsx:archive`.
