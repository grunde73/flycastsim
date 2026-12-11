# Design

## Context

The tracker (`flycastsim.video`: `track_points`, `write_tracks`, `video_info`,
`grey_frames`, `colour_frame`) and its OpenCV window (`video/ui.py`) exist. The
app already takes clicks on images (`streamlit-image-coordinates` is in the
`app` group) and gates sections with an environment switch
(`cast_page_enabled` in `rod_profile_pages.py`). See `proposal.md` for why.

## Goals / Non-Goals

**Goals:**
- Same tracking result as the window tool, from the same package functions.
- Works locally only, with no change to the deployed app's dependencies.

**Non-Goals:**
- Uploading video through the browser. The page reads a local path, so large
  clips are never copied into the browser.
- Running the stroke conversion on the page.
- Automatic tracking or marking the points in the cast section.

## Decisions

**Gate by env var, like the cast section.** `FLYCASTSIM_SHOW_VIDEO` is read on
each run. Alternative: show the section whenever OpenCV imports. Rejected: the
section list would then depend on what is installed, and a cloud deploy with
OpenCV present would show it by accident.

**Page logic in the app, computation in the package.** The page calls
`video_info`, `colour_frame`, `track_points` and `write_tracks`. A small
`flycastsim.video` helper builds the overlay for a frame from a
`TrackedPoints` result, so the page only displays it. This keeps the
app-logic rule and makes the overlay testable without Streamlit.

**Clicks via `streamlit-image-coordinates`.** Same component as the rest of the
app. A click on the frame gives image pixel coordinates; the page keeps two
clicks for the points on frame zero, and one click per re-click.

**Frame reads are cached per index.** `colour_frame` seeks in the file on each
call. The page caches frames it shows with `st.cache_data`, keyed by path and
index. Shortcut: no eviction, so a long session holds many frames in memory.

**Zoom: overview above crop.** With zoom on, the full frame (with the crop
box drawn on it) sits at full page width above the zoomed crop. A click on the full frame moves
the crop; a click on the crop places the point. No mode switch. The first
version panned by clicking inside the crop, which moved at most half a crop
per click and showed no map of where the crop was. Alternatives: a Plotly
image (wheel zoom, drag pan) was rejected because Streamlit's Plotly events
return selected data points, not pixel clicks; a custom JavaScript component
was rejected as too much upkeep for a local tool.

**Section order.** The video section sits after "Rod parameters" and before the
cast section. The cast requirement says the cast section is listed last, which
still holds, so that requirement is not changed.

## Risks / Trade-offs

- **[Slow seeks on long clips] → cache frames, step by one frame in the UI.**
  Checked only on a real clip.
- **[Tracker thresholds untuned] → the page uses the package defaults and says
  so.** Revisit with `add-video-point-tracker` task 3.1 on real footage.
- **[Click coordinates vs displayed size] → convert from the component's
  coordinates to image pixels, and test with a known click on a synthetic frame
  in review.**

## Migration Plan

None. With the switch off, the app is unchanged. Rollback is removing the page
module and the section entry.

## Open Questions

- Should the page offer a checkbox for "show lost frames only"? Decide after
  the first real clip.
