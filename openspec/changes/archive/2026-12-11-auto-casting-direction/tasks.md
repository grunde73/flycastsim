# Tasks

## 1. Format

- [x] 1.1 `StrokeTracks` accepts `casting_direction` `auto`; the error for other values names `auto` too. Load and save keep `auto`. Verify: `test_fem_tracks.py` round-trip with `auto`.

## 2. Conversion

- [x] 2.1 In `stroke_from_tracks`, resolve `auto` from the turn rate at the RSP: straight-line fit of the unwrapped raw angle (table `x`, `y` up) within `AUTO_WINDOW_S` of the RSP; falling angle is `right`. Verify: `test_auto_direction_matches_stated`.
- [x] 2.2 Fail with a `ValueError` naming the RSP when the turn rate at the RSP is below one tenth of the peak over the track. Verify: `test_auto_direction_rejects_rsp_at_stop`.
- [x] 2.3 Record the resolved direction as `source.casting_direction` in the stroke metadata (for stated directions too). Verify: `test_auto_direction_matches_stated` checks the metadata.
- [x] 2.4 Two casts in one track (a cast to the right from `tracks_from_stroke`, then the same rows played backwards, a cast to the left with no jump at the join): RSP in each gives `right` and `left`. Verify: `test_auto_direction_follows_rsp`.

## 3. Docs and checks

- [x] 3.1 `docs/stroke_extraction.rst`: `auto` in the format table and a note on clips with several casts. Verify: docs build has no new warnings from this page.
- [x] 3.2 Run `uv run ruff check .`, `uv run pytest tests/unit/test_fem_tracks.py`, `openspec validate auto-casting-direction --strict`. Verify: all pass.
