# Proposal

## Why

flycastsim is BSD-2-Clause, so anyone may run a changed, closed version, for
example as a web app, and the measured rod data and cast footage may be reused
without sharing back. The owner wants copyleft for the code, including use over
a network, and share-alike for the data. The owner holds the copyright to all
code and to everything in `assets/`, so the project can be relicensed from the
next version on. Versions already released stay BSD-2-Clause.

Proposal category: this changes an architecture requirement (adds a licensing
rule to the `architecture` spec) and the package metadata.

## What Changes

- **BREAKING (licence):** code (package, app, tests, examples, notebooks,
  scripts) moves from BSD-2-Clause to AGPL-3.0-or-later.
- Data (`assets/`, `src/flycastsim/data/`) and the prose of the docs are
  licensed CC BY-SA 4.0.
- `LICENSE` holds the AGPL text; `LICENSES/CC-BY-SA-4.0.txt` the CC text.
  `pyproject.toml` states `AGPL-3.0-or-later AND CC-BY-SA-4.0` and ships both
  texts; the BSD classifier goes.
- A README section says which licence covers which files, with the copyright
  "2021-2026 Grunde Løvoll", and that earlier versions stay BSD-2-Clause.
- The Introduction page of the app links to the source code, as the AGPL
  expects for a program used over a network.
- The bundled Open Sans font (`Open_Sans/`, SIL OFL) is removed, so only two
  licences remain. `BrickSpringAnim` falls back to Pillow's built-in font. This
  also fixes `BrickSpringAnim()` in an installed package, where the font path
  pointed outside the package.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `architecture`: adds the licensing rule (which licence covers which files,
  and that the package metadata ships both licence texts).
- `app-navigation`: adds a link to the source code on the Introduction page.

## Impact

- Files: `LICENSE`, new `LICENSES/`, `pyproject.toml`, `README.md`,
  `docs/conf.py`, `docs/dev.rst`, `streamlit_app.py`,
  `src/flycastsim/sho/helpers.py`; `Open_Sans/` deleted.
- Tests: `tests/unit/test_architecture.py` (wheel metadata and licence
  files), `tests/unit/test_app_navigation.py` (source link).
- Dependencies: `pillow>=10.1` (scalable built-in font); `hatchling>=1.27`
  (SPDX licence expression and `license-files`). No new packages.
- Users: anyone who offers a changed version over a network must offer its
  source. Library users who combine it with closed code are affected.
