# Tasks

## 1. Packaging and install

- [x] 1.1 Add `video = ["opencv-python"]` to `[project.optional-dependencies]` in `pyproject.toml`; `uv lock` updates `uv.lock`. Verify: `uv sync --extra video` succeeds on this Mac (arm64).
- [x] 1.2 Confirm `requirements.txt` is unchanged by the extra (it is generated from the `app` group). Verify: `scripts/check_requirements.sh` passes.
- [x] 1.3 Confirm `import flycastsim` works with the `video` extra not installed. Verify: `uv run python -c "import flycastsim"` in an env without the extra.

## 2. Tracking core

- [x] 2.1 Create `src/flycastsim/video/__init__.py` and `video/tracker.py` with a function that takes a sequence of grey frames and two starting points and returns per-frame `butt` and `rod` positions with a lost flag. Uses `cv2.calcOpticalFlowPyrLK` with a forward-backward check; threshold is a named constant. Verify: unit tests in 2.4.
- [x] 2.2 Guard the `cv2` import: import inside the function that needs it and raise an error naming the `video` extra and `uv sync --extra video`. Verify: `test_video_tracker.py::test_missing_opencv_message` with `cv2` hidden via `sys.modules`.
- [x] 2.3 Write the result as a `StrokeTracks` with `units="px"`, `fps` from the video, and call the existing `save_tracks`. Scale and RSP come from the user; lost frames are left out of the table. Verify: `test_video_tracker.py::test_written_folder_loads`.
- [x] 2.4 Tests in `tests/unit/test_video_tracker.py`, using a synthetic video written to `tmp_path` with `cv2.VideoWriter`: moving dot within 1 px (`test_tracks_moving_dot`); fps from video (`test_fps_from_video`); point leaving the frame left blank (`test_lost_point_left_blank`); written folder loads (`test_written_folder_loads`); missing-OpenCV message (`test_missing_opencv_message`). Verify: `uv run --extra video pytest tests/unit/test_video_tracker.py` passes.
- [x] 2.5 Mark a point lost when its patch in the previous frame has grey-level standard deviation below `FLAT_STD`, so flat background is not tracked. Verify: `test_video_tracker.py::test_flat_patch_is_lost`.
- [x] 2.6 Accept a folder of still images as the source (natural filename order, `fps` required, non-image files ignored); `--fps` on the example. Verify: `test_video_tracker.py::test_folder_natural_order` and `test_folder_needs_fps`.

## 3. Interactive UI

- [x] 3.1 Create `video/ui.py`: highgui window, two clicks on frame 0 to place the points, a key to step frames, a key to re-click either point on the current frame, a key to finish and write the folder. Keep window logic in one class; the core in 2.1 takes no UI input. Verify: manual run on the first real clip (no unit test, see spec).
- [x] 3.2 Re-click restarts tracking from the clicked frame; rows before it are unchanged. Verify: unit test on the tracker core, `test_video_tracker.py::test_reclick_restarts_from_frame`.

## 4. Example and docs

- [x] 4.1 Add `examples/track_video.py`: `--video <file> --out <folder>`, prints the frame count, lost-frame count and the output path. Verify: `uv run --extra video python examples/track_video.py --help` runs.
- [x] 4.2 Add a section to `docs/stroke_extraction.rst` on tracking video with the tool, the key bindings, and the lost-point rule. Verify: docs build has no new warnings from this page.
- [x] 4.3 Note in `docs/planned.rst` that standard tracking formats (Tracker, Kinovea) are a later target. Verify: the item appears in the planned list.
- [x] 4.4 Update the `flycastsim` description in `.github/copilot-instructions.md` (CLAUDE.md symlink) with the `video/` subpackage and the `track_video.py` command. Verify: `git diff` shows the new lines in that file only.

## 5. Checks

- [x] 5.1 Run `uv run ruff check .`, `uv run lint-imports` (video must not be imported by `fem`), and `uv run pytest` with the extra installed. Verify: all pass.
- [x] 5.2 Run `openspec validate add-video-point-tracker --strict`. Verify: passes.

## 6. Extension: points, enhancement, zoom, playback

- [x] 6.1 Generalise `track_points` to named points with per-point first frames (`starts`), returning `(N, K, 2)` and `(N, K)`. Keep the two-point call as a wrapper. Verify: existing `test_video_tracker.py` passes unchanged.
- [x] 6.2 Test `test_point_starts_later`: a point placed on frame 12 has no position before it and tracks after it. Verify: test passes.
- [x] 6.3 Add `enhance(grey, background, *, subtract, stretch, clahe)`. Verify: `test_background_subtraction` and `test_enhancement_off_is_identity` pass.
- [x] 6.4 Add `background_median(path, fps, n=50)` over evenly spaced frames. Verify: on a clip with a moving dot, the median has no dot.
- [x] 6.5 `write_tracks` takes the names of the stroke `butt` and `rod` and writes the others as extra columns. Verify: `test_extra_point_written`.
- [x] 6.6 Add `crop_around(frame, centre, half)` returning the crop and its origin, clamped at the frame edge. Verify: `test_crop_maps_to_frame`.
- [x] 6.7 Window tool: stays two-point and unenhanced; the page is the GUI for these features. Verify: `examples/track_video.py` still runs; the window itself is not changed here.
- [x] 6.8 Page features: see `add-video-tracking-page` section 4.

## 7. Both directions of time

- [x] 7.1 Backward run: read the clip in blocks of `BLOCK_FRAMES`, step each block in reverse with `_step`, carry the point across blocks. Verify: `test_video_tracker.py::test_backward_blocks_match_in_memory` (block size 7 on a 30-frame clip).
- [x] 7.2 `track_named`: forward and backward run from each placement, stop at loss or at the next placement; nearer placement wins per frame. `TrackedPoints` gains `suspect (N, K)`. Verify: `test_tracks_both_ways`, `test_nearer_placement_wins`.
- [x] 7.3 `DISAGREE_PX` (default 3 px): mark suspect where both runs reach a frame and differ by more. Verify: `test_disagreement_marks_suspect`.
- [x] 7.4 Update `test_point_starts_later` (dot shows from frame 12, placed on frame 20) and `test_reclick_restarts_from_frame` (nearer placement rule). Replace `test_first_keyframe_must_be_frame_zero` with a test that a key frame on any frame works. Verify: tests pass.
- [x] 7.5 `write_tracks` and `examples/track_video.py`: casting direction defaults to `"auto"`. Needs `auto-casting-direction` applied first. Verify: written folder with `"auto"` loads and converts.
- [x] 7.6 Overlay draws suspect points in their own colour. Verify: `test_overlay_marks_points` extended.
- [x] 7.7 Docs: `docs/stroke_extraction.rst` tracking section says points may be placed on any frame and explains suspect frames. Verify: docs build has no new warnings from this page.

## Workflow follow-up

- Track a real clip with the tool and record the forward-backward threshold in `design.md` Open Questions. Then archive with `/opsx:archive`.
