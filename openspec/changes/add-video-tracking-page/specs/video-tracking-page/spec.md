# Spec Delta

## Purpose
Lets a user on their own machine track the two rod points in a local video
from the Streamlit app, with clicks on a frame and a visible result, and save
the track folder for the stroke workflow. Offered only when the video switch is
on and the video tools are installed.

## ADDED Requirements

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

### Requirement: Two points by clicking
The page SHALL show frames of a video chosen by a local path, let the user step through frames, and take the two points by clicking the frame. The clicks SHALL be the same points the tracker uses (`butt`, `rod`), and a re-click on a later frame SHALL reset tracking from that frame.

#### Scenario: Points set on frame zero
- **WHEN** the user clicks the two points on the first frame
- **THEN** the tracker runs with those points as key frame zero (relies on review; the tracker call itself is tested by `test_video_tracker.py`)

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
The page SHALL take the scale as metres per pixel typed by the user, or as a known length from two clicks, and SHALL take an optional RSP frame, defaulting to the first frame.

#### Scenario: Scale typed
- **WHEN** the user types a scale and an RSP frame
- **THEN** the saved folder holds those values (relies on review)
