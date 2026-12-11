# Spec Delta

## ADDED Requirements

### Requirement: Code and data licences
Code SHALL be licensed AGPL-3.0-or-later. Data under `assets/` and `src/flycastsim/data/`, and the prose of `docs/`, SHALL be licensed CC BY-SA 4.0. The repository SHALL hold both licence texts and a README section that says which files each licence covers. Files under another licence SHALL be limited to the agent tooling in `.claude/` and `.github/`, each with its own licence notice. Checked by: review.

#### Scenario: New data file added
- **WHEN** a change adds a measurement file under `assets/` or a bundled data file under `src/flycastsim/data/`
- **THEN** it falls under CC BY-SA 4.0 without a per-file note, as the README states (relies on review)

#### Scenario: Third-party file proposed
- **WHEN** a change adds a file under another licence outside `.claude/` and `.github/`, such as a font
- **THEN** review rejects it or asks for a proposal that changes this requirement

### Requirement: Package states its licences
The built package SHALL declare the licence expression `AGPL-3.0-or-later AND CC-BY-SA-4.0` and SHALL ship both licence texts.

#### Scenario: Wheel metadata
- **WHEN** the wheel is built
- **THEN** its metadata holds `License-Expression: AGPL-3.0-or-later AND CC-BY-SA-4.0` and its licence files hold the AGPL and the CC BY-SA 4.0 texts (`tests/unit/test_architecture.py::test_wheel_states_licences`)
