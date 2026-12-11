# video-tracking-page Specification

## Purpose
Lets a user on their own machine track the two rod points in a local video
from the Streamlit app, with clicks on a frame and a visible result, and save
the track folder for the stroke workflow. Offered only when the video switch is
on and the video tools are installed.

## Requirements
### Requirement: Video section switch
The "Stroke from video" section SHALL be offered only when the environment variable `FLYCASTSIM_SHOW_VIDEO` is `1`, `true`, `yes` or `on` (any letter case). Any other value, or an unset variable, SHALL leave it off. When on, the section SHALL be listed after the cast section, if that is on, and before nothing else.

#### Scenario: Switch on and off
- **WHEN** the app starts with `FLYCASTSIM_SHOW_VIDEO=1`, and again unset
- **THEN** "Stroke from video" is listed for the first and not for the second (`test_video_switch_values`)

### Requirement: Video tools needed
When the switch is on but OpenCV is not installed, the section SHALL show a message that names the `video` extra and the install command, and SHALL NOT raise an error.

#### Scenario: Switch on without OpenCV
- **WHEN** the switch is on and `opencv-python` is missing
- **THEN** the section shows the install message and no tracking controls (relies on review: the environment lacks OpenCV only in a manual check)

### Requirement: Points by clicking
The page SHALL show frames of a video file or an image folder chosen by a local path, typed or picked in the system file dialog (an image folder needs the frame rate entered on the page), let the user step through frames, and place named points by clicking the frame. A point MAY be placed on any frame; a re-click on another frame SHALL add a placement (see `video-point-tracking`). The page SHALL offer `butt` and `rod` as the default names and let the user add more.

#### Scenario: Points set on frame zero
- **WHEN** the user clicks the `butt` and `rod` points on the first frame
- **THEN** the tracker runs with those points starting on frame zero (relies on review; the tracker call itself is tested by `test_video_tracker.py`)

### Requirement: Frame-by-frame playback
The page SHALL show the tracked points on any frame, step frame by frame, and play the clip at a chosen display rate. Playback SHALL stop at the first frame where a tracked point is lost, when the user asks for that.

#### Scenario: Stop at a lost point
- **WHEN** playback runs with stop-on-failure on and a point is lost on frame 40
- **THEN** playback stops on frame 40 (relies on review in the browser)

### Requirement: Zoom when placing points
The page SHALL let the user zoom in on a spot of the frame and place a point there. With zoom on, the page SHALL show the full frame, with the zoomed area marked as a box, at full page width above the zoomed view. A click on the full frame SHALL move the zoomed view there without placing a point. A click in the zoomed view SHALL place the point at the matching full-frame pixel.

#### Scenario: Overview click pans the zoom
- **WHEN** zoom is on and the user clicks the full-frame view
- **THEN** the zoomed view is centred on the clicked pixel, kept inside the frame, and no point is placed (relies on review in the browser)

#### Scenario: Zoomed click maps to the frame
- **WHEN** the user clicks a point in a zoomed crop
- **THEN** the point is placed at the corresponding full-frame pixel (`tests/unit/test_video_tracker.py::test_crop_maps_to_frame`; the click itself relies on review)

### Requirement: Enhancement controls
The page SHALL offer background subtraction, contrast stretch and CLAHE before tracking, each switched on separately, and the background choice (median of the clip or a chosen frame).

#### Scenario: Enhancement applied before tracking
- **WHEN** enhancement is switched on and the clip is tracked
- **THEN** the tracker reads the enhanced frames (relies on review; the enhancement itself is tested by `test_video_tracker.py`)

### Requirement: Stroke points chosen when saving
The page SHALL let the user choose which two named points are the stroke `butt` and `rod` when saving, and SHALL write the other points as extra columns.

#### Scenario: Three points saved
- **WHEN** points `butt`, `rod` and `tip` are tracked and `tip` is an extra point
- **THEN** the saved folder holds `tip_x` and `tip_y` (relies on review; the writer is tested by `test_video_tracker.py::test_extra_point_written`)

### Requirement: Result shown before saving
After tracking, the page SHALL overlay the tracked points on the frames and list the lost frames of each point, and SHALL NOT write the folder until the user asks.

#### Scenario: Save after a check
- **WHEN** the user asks to save the track folder
- **THEN** the folder holds the same tracks as the overlay showed (relies on review)

### Requirement: Track folder output
Saving SHALL write `tracks.json` and `tracks.csv` to a folder the user names, using the same writer as `flycastsim.video`, and SHALL offer both files for download.

#### Scenario: Written folder matches the tracker
- **WHEN** the page saves a folder
- **THEN** the files equal those from `flycastsim.video.write_tracks` for the same tracks (relies on review)

### Requirement: Scale and RSP on the page
The page SHALL take the scale as metres per pixel typed by the user, or as a known length from two clicks, and SHALL take an optional RSP frame, defaulting to the first frame. The casting direction SHALL default to `auto` (found from the RSP), with `right` and `left` as choices.

#### Scenario: Scale typed
- **WHEN** the user types a scale and an RSP frame
- **THEN** the saved folder holds those values (relies on review)

#### Scenario: Direction left to auto
- **WHEN** the user saves without choosing a casting direction
- **THEN** the saved folder holds `casting_direction` `auto` (relies on review)

### Requirement: Suspect points shown
The page SHALL show suspect points (where tracks from two placements disagree) in their own colour, SHALL list the number of suspect frames per point, and playback with stop on failure SHALL stop at a suspect point as it does at a lost one.

#### Scenario: Playback stops at a suspect point
- **WHEN** playback with stop on failure reaches a frame where a point is suspect
- **THEN** playback stops on that frame (relies on review in the browser)
