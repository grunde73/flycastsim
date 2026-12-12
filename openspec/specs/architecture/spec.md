# architecture Specification

## Purpose
Project-wide constraints on structure, packaging and security. Each requirement names the check that enforces it, or says that it relies on review.

## Requirements

### Requirement: App uses the public API
`streamlit_app.py` and `rod_profile_pages.py` SHALL NOT import private `flycastsim` names, meaning any module or name with a leading underscore. There are no exceptions. Checked by: `tests/unit/test_architecture.py::test_app_imports_only_public_api`.

#### Scenario: The app imports a private name
- **WHEN** an app file imports any private `flycastsim` name
- **THEN** the test fails

### Requirement: Computation lives in the package
The Streamlit files MUST remain a thin presentation layer, with real computation in the `flycastsim` package. Checked by: review.

#### Scenario: A change adds computation to the app
- **WHEN** a change adds simulation or fitting logic to an app file
- **THEN** review moves that logic into the package

### Requirement: Bundled data ships with the wheel
Every `.json` and `.csv` file under `src/flycastsim/data` SHALL be included in the built wheel. Checked by: `tests/unit/test_architecture.py::test_wheel_ships_bundled_data`.

#### Scenario: A data file is missing from the wheel
- **WHEN** the built wheel lacks a bundled data file
- **THEN** the test fails

### Requirement: Requirements file is generated
`requirements.txt` SHALL match the output of `uv export` for the `app` group. Checked by: `scripts/check_requirements.sh`.

#### Scenario: The lockfile changes without regenerating
- **WHEN** `uv.lock` and `requirements.txt` disagree
- **THEN** the check fails and prints the command that regenerates the file

### Requirement: Physics changes cite their sources
Model changes MUST cite their source equations in docstrings and note simplifications and deviations. Checked by: review.

#### Scenario: A model change lacks a citation
- **WHEN** a change alters a model without citing a source
- **THEN** review requires the citation before it lands

### Requirement: User archives use the safe utilities
User-provided archives MUST be handled through `flycastsim.rod.archive`. Checked by: review.

#### Scenario: A change unpacks an uploaded archive
- **WHEN** a change reads a user-provided zip file
- **THEN** review requires it to use `flycastsim.rod.archive`

### Requirement: Security checks run before commit
Commits SHALL pass Ruff's `S` rules and a gitleaks scan of staged changes, and dependency changes SHALL pass `uv audit`. The audit also runs weekly in CI. Checked by: `.pre-commit-config.yaml` and `.github/workflows/security.yml`.

#### Scenario: A dependency has a known vulnerability
- **WHEN** a commit changes `uv.lock` or `pyproject.toml` and the audit reports a known vulnerability
- **THEN** `scripts/check_audit.sh` fails the commit

#### Scenario: A secret is staged
- **WHEN** a staged change contains a credential gitleaks recognises
- **THEN** the commit fails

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

### Requirement: Only main goes to the public remote
The public repository SHALL receive only the `main` branch, as the same commits as the private `main`. A push of any other branch to the public remote SHALL be refused before it leaves the machine. Checked by: the `public-push` pre-push hook (`scripts/check_public_push.sh`).

#### Scenario: Feature branch pushed to the public remote
- **WHEN** `feature/fem` is pushed to the remote whose URL is the public repository
- **THEN** the hook refuses the push and names the branch (`tests/unit/test_public_push.py::test_refuses_other_branch`)

#### Scenario: Main pushed to both remotes
- **WHEN** `main` is pushed to the public remote, and any branch to the private one
- **THEN** the hook lets both through (`tests/unit/test_public_push.py::test_allows_main_and_private`)

### Requirement: Unfinished work stays on feature branches
Work that is not ready to publish SHALL live only on `feature/*` branches, pushed only to the private remote. `dev` and `main` SHALL hold only publishable work. Checked by: review.

#### Scenario: A finished feature is published
- **WHEN** a feature is ready
- **THEN** it is squash-merged into `dev` or `main` as one commit, and its work-in-progress commits stay on the private feature branch (relies on review)
