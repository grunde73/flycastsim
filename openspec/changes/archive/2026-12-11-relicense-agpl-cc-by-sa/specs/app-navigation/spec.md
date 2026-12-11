# Spec Delta

## ADDED Requirements

### Requirement: Source code and licence on the Introduction page
The Introduction page SHALL link to the source code repository and SHALL name the licences: AGPL-3.0-or-later for the code and CC BY-SA 4.0 for the data. The link SHALL show whether or not the cast and video switches are on.

#### Scenario: Introduction shows the source link
- **WHEN** the Introduction page is shown, with the cast switch off or on
- **THEN** it holds a link to `https://github.com/grunde73/flycastsim` and names AGPL-3.0-or-later and CC BY-SA 4.0 (`tests/unit/test_app_navigation.py::test_intro_links_source`)
