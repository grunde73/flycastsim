# Proposal

## Why

A clip of false casting (m1: 9.7 s, casts to the right, left, right, left)
becomes one long stroke with a single RSP. Today the user must state which way
"the cast" goes, though in such a clip it goes both ways, and the answer
depends only on which cast the RSP sits in. The direction can be read from the
track itself: the cast through the RSP sets `+x`.

This changes the track file format (a new `casting_direction` value), so a
proposal is required.

## What Changes

- `casting_direction` in the track file accepts `auto` as well as `right` and
  `left`. With `auto`, the conversion finds the direction from how the rod
  turns at the RSP: the cast through the RSP goes `+x`.
- The conversion fails with a `ValueError` when `auto` is set and the rod
  barely turns at the RSP (the RSP sits at a stop), instead of guessing.
- The resolved direction is recorded in the stroke's source metadata.
- A file without `casting_direction` still means `right`, so existing files
  convert as before. The video tracker writes `auto` by default (in
  `add-video-point-tracker`).
- Not in this change: splitting a multi-cast stroke into single casts, and
  analysing them. A later analysis tool.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `stroke-extraction`: `casting_direction` gains `auto`, found from the turn
  of the rod at the RSP.

## Impact

- **Code:** `src/flycastsim/fem/tracks.py` (`StrokeTracks` check,
  `stroke_from_tracks`), tests in `tests/unit/test_fem_tracks.py`,
  `docs/stroke_extraction.rst`.
- **Format:** additive. Old files load and convert unchanged.
- **Used by:** `add-video-point-tracker` (writer default) and
  `add-video-tracking-page` (save choice); apply this change first.
