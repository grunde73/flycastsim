# Copilot instructions for flycastsim

`flycastsim` is a Python library + Streamlit web app for simulating fly casts. It
contains a simple 1-D brick–spring–car oscillator model and rod tools: a
**swingweight** estimator and a **stiffness/mass profile fit** from filmed
static bend tests, tip-mass frequency tests and CCS data, with three fitted
rods bundled. The cast simulation is in development and not published yet.

## Skill use

- Use the `ponytail` skill in `full` mode for all coding tasks.
- Use the `caveman` skill for all comments and commit messages, including
  persisted text despite the skill's general exception for persisted content.
  Keep technical meaning intact.

## Environment, build, test, lint

The project is managed with [uv](https://docs.astral.sh/uv/); Python `>=3.12`.

- Install everything: `uv sync --all-extras` (CI uses this). The `dev` and
  `app` dependency groups are installed by default.
- Run the app: `uv run streamlit run streamlit_app.py`.
- Fit a measured rod: `uv run python examples/rod_profile_fit.py --rod assets/XP590`
  (`--preset quick|full`, `--install` copies the result into the package data)
- Run the full test suite: `uv run pytest`
- Run one test file: `uv run pytest tests/unit/test_rod_swingweight.py`
- Run one test: `uv run pytest tests/unit/test_rod_swingweight.py::<test_name>`
- Build the docs: `uv run --extra docs --directory docs make html`

Linting/formatting uses [ruff](https://docs.astral.sh/ruff/) (configured in
`pyproject.toml`):

- Lint: `uv run ruff check .`
- Auto-fix: `uv run ruff check --fix .`
- Format: `uv run ruff format .` (the repo isn't formatted with it yet, so it
  isn't enforced; don't reformat unrelated code)
- All pre-commit checks: `uv run pre-commit run --all-files`

Ruff config notes: the `S` security rules are on, on top of the defaults.
`__init__.py` files ignore `F401` (they re-export the public API); tests ignore
`E402`/`E741` (section-local imports and short physics symbols like `l` = length)
and `S101`/`S603`/`S607` (asserts and subprocess calls); `examples/` ignores
`S101`; `docs/` and `*.ipynb` are excluded. Keep `uv run ruff check .` clean.

`requirements.txt` is auto-generated via `uv export` (for plain-pip / Streamlit
Cloud); regenerate it rather than editing by hand. To upgrade the locked Python
dependencies and regenerate it, run `scripts/upgrade_dependencies.sh`.

## Spec workflow (OpenSpec)

Behaviour and constraints are specified in `openspec/specs/`; project-wide
constraints are in `openspec/specs/architecture/spec.md`. Changes go through
`/opsx:propose`, `/opsx:apply` and `/opsx:archive` (`/opsx-…` in Copilot).

- **Proposal required**: numerics that can change converged solutions, public
  API changes, data format changes, new capabilities, fit method changes, and
  changes to an architecture requirement. Other changes skip proposals, such as
  measurement data, new fitted rods in an existing format, bug fixes restoring
  specified behaviour, refactors, and docs.
- If a change started without a proposal turns out to need a spec change, stop
  and write the proposal first. A bug where the spec is wrong counts.
- Add a capability spec when first changing an area that has none.
- Install the hooks with
  `uv run pre-commit install --hook-type pre-commit --hook-type pre-push`, and don't bypass them with
  `--no-verify`. They need `openspec` (`npm install -g @fission-ai/openspec`,
  which requires Node 22.12 or newer).
  The full test suite runs in CI, not in the hook.

## Architecture (the big picture)

The installable package lives under `src/flycastsim/` (src layout). Two model
subpackages, re-exported through `src/flycastsim/__init__.py`:

- `sho/` — the simple 1-D forced harmonic oscillator (`brick_spring_simple`),
  plus plotting/animation helpers. Ported from old MATLAB (`sho/matlab/`).
- `rod/` — rod parameters:
  `swingweight.py` (butt-axis moment of inertia from per-section measurements);
  `data.py` (worked-example and measured rods, swingweight CSV loader,
  consistency check);
  the stiffness/mass profile fit described in `docs/rod_profile.rst`:
  `elastica.py` (static large-deflection solver; `solve_cantilever_fd` is the
  fixed-mesh banded-Newton variant the fit uses), `vibration.py` (tip-mass
  frequency), `imaging.py` (rod centre line from photos), `profile_fit.py`
  (parametrisations, image transform, joint least-squares fit),
  `measurement.py` (`rod.yaml` loader, `fit_rod` presets, `export_fit`,
  `create_measurement`), `fitted.py` (`FittedRod`, `load_fitted_rods`),
  `archive.py` (safe zip handling).

`streamlit_app.py` (repo root) is the UI; the *Rod parameters* views
(Stiffness profiles, Upload & fit) live in `rod_profile_pages.py`. Both only
import the public API from `flycastsim` / `flycastsim.rod` — keep app logic
thin and put real computation in the package. Slow results (traces, fits)
are cached on disk keyed by a fingerprint of the package source
(`rod_profile_pages.code_version`).

## Conventions specific to this codebase

- Tests live in `tests/unit/` and are named `test_<area>.py`.
- **Example notebooks** live in `examples/notebooks/` (one per workflow step). The test suite executes them, so keep them
  runnable, commit them with outputs cleared, and import only the public API.
  Their tools (`ipykernel`, `nbclient`) belong in the `dev` group, never in
  `app`, so the Streamlit deployment does not install them.
- **Bundled data** (example rods, fitted rods in
  `data/components/fitted_rods/<ROD>/`) lives in `src/flycastsim/data/` as
  `.json`/`.csv` and is shipped with the wheel — load it via the package
  loaders (e.g. `load_example_rods`, `load_measured_rods`,
  `load_fitted_rods`). Package
  contents are set by the Hatchling config in `pyproject.toml`, which includes
  everything under `src/flycastsim/`. Rod measurement data sets in
  `assets/<ROD>/` live in the repo root and are *not* packaged.
- Physics references (papers, source equations) are cited in docstrings — when
  adding/altering a model, cite the source and note any simplification, matching
  the existing docstring style.

## Branches and remotes

`main` is the same in the private development repository (`origin`) and the
public one (`public`). Unfinished work lives on `feature/*` branches, pushed
to `origin` only; a finished feature is squash-merged into `dev` or `main`.
Only `main` is pushed to `public` (the `public-push` pre-push hook refuses
anything else). See `docs/dev.rst`.
