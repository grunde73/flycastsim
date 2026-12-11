# Spec Delta

## MODIFIED Requirements

### Requirement: Default sections
With the cast switch and the video switch both off, the app SHALL offer exactly these sections, in this order: "Introduction", "Simple 1D model" and "Rod parameters". The "Sample fly cast" section SHALL NOT be offered and its page SHALL NOT run. The "Stroke from video" section SHALL NOT be offered either.

#### Scenario: App started without the switch
- **WHEN** the app starts with `FLYCASTSIM_SHOW_CAST` and `FLYCASTSIM_SHOW_VIDEO` unset
- **THEN** the section selector lists "Introduction", "Simple 1D model" and "Rod parameters", and nothing else (`test_default_sections_hide_cast`)
