# Design

## Context

`stroke_from_tracks` mirrors `x` by a fixed `casting_direction` before it takes
the angle from the `butt` to the `rod` point (`fem/tracks.py`, step 1). The
angle is unwrapped over the whole track and smoothed, so a track holding
several casts already converts; only the direction must be chosen.

## Goals / Non-Goals

**Goals:**
- Same stroke for `auto` as for the stated direction it resolves to.
- No change for existing files.

**Non-Goals:**
- Telling a forward cast from a back cast. From the side, the two look alike
  mirrored; `auto` only says which way the cast through the RSP goes.
- Splitting or analysing several casts.

## Decisions

**Direction from the turn of the rod at the RSP.** With `x` as in the table
and `y` up, a cast to the right swings the rod from pointing back-up to
forward-up, so its angle falls; a cast to the left makes it rise. The turn
rate at the RSP is the slope of a straight-line fit to the unwrapped raw angle
over the samples within `AUTO_WINDOW_S` (default 10 ms, at least three
samples) on either side of the RSP. Alternative: the sign of the rod-point's
`x` velocity. Rejected: the hand moves too, so that sign can flip while the
rod still turns the same way.

**Fail at a stop.** The peak turn rate is the largest absolute slope of the
same fit over the track. Below one tenth of it at the RSP the sign is noise, so
the conversion fails and asks for an RSP inside a cast. Alternative: fall back
to `right`. Rejected: a wrong mirror gives a plausible-looking but wrong
stroke.

**Default stays `right`.** A file without the key keeps meaning `right`.
Alternative: default to `auto`. Rejected: it could change the stroke of an
existing file whose RSP is set at a stop. New files from the video tracker
write `auto` explicitly.

**Resolved value is recorded.** `source.casting_direction` in the stroke JSON
holds `right` or `left`, so the stroke says how it was mirrored.

## Risks / Trade-offs

- **[RSP set near a stop, but above the 10 % limit] → the sign is still clear
  there, the stroke is right.** The limit only catches the flat part.
- **[Noisy angle on a short window] → fit over the window, not two samples.**
  Window and limit are constants, to tune on m1.
