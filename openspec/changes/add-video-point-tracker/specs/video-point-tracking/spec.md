# Spec Delta

## Purpose
Tracks two rod points through a video of a cast, with interactive correction
for points the tracker loses, and writes the result as a stroke track folder
that the stroke extraction can read. Optional: the rest of the package works
without the video tools installed.

## ADDED Requirements

### Requirement: Multi-point tracking through a video
The tracker SHALL follow any number of named points chosen by the user on video frames through the following frames, and SHALL give one row per frame with the pixel position of each point. The two points `butt` and `rod` SHALL be the default pair. Each point SHALL have a first frame, the frame on which the user placed it. Frame numbers SHALL start at 0 and the frame rate SHALL be the video's own rate, or the given `fps` for an image folder.

#### Scenario: Points follow a moving marker
- **WHEN** a synthetic video of a bright dot moving along a known path is tracked from the dot's position on the first frame
- **THEN** each row's position is within 1 px of the known path (`tests/unit/test_video_tracker.py::test_tracks_moving_dot`)

#### Scenario: Frame rate comes from the video
- **WHEN** a video with a stated frame rate is tracked
- **THEN** the written track's `fps` equals that rate (`test_video_tracker.py::test_fps_from_video`)

### Requirement: Points entering later
A point placed on a later frame SHALL be tracked from that frame, and SHALL have no position on earlier frames. Those rows SHALL NOT be filled. A point placed again SHALL restart from the new frame, as a re-click does.

#### Scenario: A point enters the frame after frame zero
- **WHEN** a second point is placed on frame 120 and the clip is tracked
- **THEN** the point has no position before frame 120 and a tracked position from frame 120 on (`test_video_tracker.py::test_point_starts_later`)

### Requirement: Image enhancement before tracking
The tracker SHALL follow enhanced frames when the user asks for enhancement. Enhancement SHALL be optional and SHALL consist of background subtraction, a contrast stretch and CLAHE, each switched on separately. The background SHALL be the median of up to 50 frames sampled evenly through the clip, or a frame the user picks. The saved track folder SHALL NOT record the enhancement.

#### Scenario: Background subtraction
- **WHEN** a frame holding only the static background is subtracted from a frame with a dot on it
- **THEN** the background is removed and the dot remains (`tests/unit/test_video_tracker.py::test_background_subtraction`)

#### Scenario: Enhancement off
- **WHEN** no enhancement is chosen
- **THEN** the frames the tracker reads are the raw frames (`test_video_tracker.py::test_enhancement_off_is_identity`)

### Requirement: Stroke points chosen at export
When writing a track folder, the user SHALL choose which two points are the stroke `butt` and `rod`. Every other point SHALL be written as extra columns `<name>_x` and `<name>_y`. Rows where the `butt` or `rod` point has no position SHALL be left out.

#### Scenario: Extra point written
- **WHEN** three points are tracked and `tip` is not chosen for the stroke
- **THEN** the folder holds the `tip` columns, and loading it gives the same stroke as the two chosen points alone (`tests/unit/test_video_tracker.py::test_extra_point_written`)

### Requirement: Image folder input
The tracker SHALL also read a folder of still images (TIFF, PNG, JPEG or BMP) as one frame per image, in natural filename order (`img2` before `img10`). A folder has no frame rate, so the user SHALL give `fps` for it, and tracking a folder without `fps` SHALL raise an error that names the `fps` setting. Image files that are not frames (for example `Thumbs.db`) SHALL be ignored.

#### Scenario: Folder read in numeric order
- **WHEN** a folder holds frames named `img2.png` and `img10.png` and is tracked with `fps` given
- **THEN** frame 0 is `img2.png` and frame 1 is `img10.png` (`test_video_tracker.py::test_folder_natural_order`)

#### Scenario: Folder without fps
- **WHEN** a folder is tracked without `fps`
- **THEN** the tracker raises an error that names `fps` (`test_video_tracker.py::test_folder_needs_fps`)

### Requirement: Interactive point selection and correction
The user SHALL choose the two points by clicking them on a frame. The user SHALL be able to re-click either point on any later frame, after which tracking continues from that frame with the new position. Confirming the selection SHALL be a single key press. Checked by: manual test on a real clip, since the window cannot be driven in unit tests.

#### Scenario: A lost point is corrected by re-clicking
- **WHEN** the user re-clicks the rod point on a frame where the tracker had lost it
- **THEN** rows from that frame on follow the new position, and earlier rows are unchanged

### Requirement: Lost points are not guessed
When the tracker cannot follow a point in a frame, it SHALL NOT fill that point with an extrapolated or interpolated position. A frame where either point is lost SHALL be left out of `tracks.csv`, so that loading the folder gives the same tracks as a blank row would. Stroke extraction skips such rows, as stated in the stroke extraction format.

#### Scenario: A point leaves the frame
- **WHEN** a point moves out of the video frame
- **THEN** the tracker reports that point as lost from that frame on, and no position is written for it (`test_video_tracker.py::test_lost_point_left_blank`)

#### Scenario: A point sits on a flat patch
- **WHEN** a point is placed on background whose patch has no texture
- **THEN** the tracker reports the point as lost from the next frame on, although flow on that patch would pass the forward-backward check (`test_video_tracker.py::test_flat_patch_is_lost`)

### Requirement: Scale and RSP are set by the user
The tracker SHALL take the scale either as metres per pixel typed by the user, or as a known length between two points clicked on a frame. The user MAY give the RSP frame; if omitted, the first frame SHALL be RSP (`t = 0`). The written folder SHALL hold this scale and RSP.

#### Scenario: Scale from a known length
- **WHEN** the user clicks two points 0.50 m apart on a frame of a synthetic clip
- **THEN** the written `m_per_px` equals 0.50 divided by the pixel distance between the clicks (`test_video_tracker.py::test_scale_from_known_length`)

#### Scenario: RSP defaults to the first frame
- **WHEN** no RSP frame is given
- **THEN** the written `rsp` is the time of the first row (`test_video_tracker.py::test_rsp_defaults_to_first_frame`)

### Requirement: Output is a stroke track folder
The tracker SHALL write `tracks.csv` and `tracks.json` in the folder given by the user. The JSON SHALL have `kind` `stroke_tracks`, `units` `px`, the video's `fps`, the scale, the RSP, and the `columns` mapping for the time column `t_s` (seconds from the first frame) and `butt_x`, `butt_y`, `rod_x` and `rod_y`. The folder SHALL load with `load_tracks` without changes.

#### Scenario: Written folder loads
- **WHEN** a tracked folder is written and loaded with `load_tracks`
- **THEN** the loaded points equal the written points and the metadata holds `fps`, `units`, the scale and the RSP (`test_video_tracker.py::test_written_folder_loads`)

### Requirement: Optional video tools
The `flycastsim` package and its `fem` core SHALL import and run without OpenCV installed. Calling the tracker without OpenCV SHALL raise an error that names the `video` extra and the install command. Checked by: `tests/unit/test_architecture.py`, and a clean-environment import check.

#### Scenario: Tracker used without the video extra
- **WHEN** the tracker is called in an environment without `opencv-python`
- **THEN** it raises an error that names the `video` extra, and `import flycastsim` still succeeds
