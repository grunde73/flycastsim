# Spec Delta

## MODIFIED Requirements

### Requirement: Track calibration and orientation
Tracks in `px` SHALL give a `scale`, either as `m_per_px` or as a known length `length_m` between two stated pixel points. Tracks in `m` SHALL need no scale. `y_axis` SHALL say whether the table's `y` grows `down` or `up`, defaulting to `down` for `px` and `up` for `m`. `casting_direction` SHALL say whether the cast goes to the `right` or `left` in the table's `x`, or `auto` to find it from the RSP, defaulting to `right`.

#### Scenario: Scale from a known length
- **WHEN** tracks in pixels give a known length between two pixel points
- **THEN** the conversion uses the length divided by the pixel distance as metres per pixel (`test_fem_tracks.py::test_scale_from_known_length`)

#### Scenario: Image coordinates and a cast to the left
- **WHEN** the same cast is given once in metres with `y` up and the cast to the right, and once in pixels with `y` down and the cast to the left
- **THEN** both give the same stroke (`test_fem_tracks.py::test_orientation_and_units_give_same_stroke`)

## ADDED Requirements

### Requirement: Casting direction found from the RSP
With `casting_direction` set to `auto`, the conversion SHALL take the cast through the RSP as the casting direction: the direction is `right` when the rod turns toward `+x` of the table at the RSP, and `left` when it turns toward `-x`. The stroke's source metadata SHALL record the direction used.

#### Scenario: Auto matches the stated direction
- **WHEN** a cast to the left is given once with `casting_direction` `left` and once with `auto`
- **THEN** both give the same stroke, and the metadata of the `auto` stroke records `left` (`test_fem_tracks.py::test_auto_direction_matches_stated`)

#### Scenario: Several casts, RSP picks the cast
- **WHEN** tracks hold a cast to the right followed by a cast to the left, converted with `auto` once with the RSP in the first cast and once in the second
- **THEN** the first stroke records `right` and the second `left` (`test_fem_tracks.py::test_auto_direction_follows_rsp`)

### Requirement: Auto direction needs a turning rod at the RSP
With `casting_direction` `auto`, the conversion SHALL fail with a `ValueError` that names the RSP when the rod at the RSP turns at less than one tenth of its peak turn rate over the track.

#### Scenario: RSP at a stop
- **WHEN** tracks are converted with `auto` and the RSP at the instant the rod stops between two casts
- **THEN** the conversion fails with a `ValueError` naming the RSP (`test_fem_tracks.py::test_auto_direction_rejects_rsp_at_stop`)
