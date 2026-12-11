# Tasks

## 1. Licence texts and package metadata

- [x] 1.1 Replace `LICENSE` with the unmodified AGPL-3.0 text from gnu.org; add `LICENSES/CC-BY-SA-4.0.txt` with the unmodified legal code from creativecommons.org. Verify: both files start with their official titles.
- [x] 1.2 `pyproject.toml`: `license = "AGPL-3.0-or-later AND CC-BY-SA-4.0"`, `license-files = ["LICENSE", "LICENSES/*"]`, drop the BSD classifier, `hatchling>=1.27` in `build-system`, `LICENSES` in the sdist include list, version 0.0.3 (also `src/flycastsim/__init__.py`). Verify: `uv lock` and `scripts/check_requirements.sh` pass.
- [x] 1.3 Add `test_wheel_states_licences` to `tests/unit/test_architecture.py`: the built wheel's `METADATA` holds `License-Expression: AGPL-3.0-or-later AND CC-BY-SA-4.0` and its licence files hold both texts. Verify: `uv run pytest tests/unit/test_architecture.py` passes.

## 2. Where the split is stated

- [x] 2.1 `README.md`: a "License" section with AGPL-3.0-or-later for code; CC BY-SA 4.0 for `assets/`, `src/flycastsim/data/` and docs prose; agent tooling in `.claude/` and `.github/` under its own licences; copyright 2021-2026 Grunde Løvoll; 0.0.2 and earlier BSD-2-Clause. Verify: section present, matches the `architecture` delta.
- [x] 2.2 `docs/conf.py` copyright `2021-2026, Grunde Løvoll`. Verify: docs build has no new warnings.

## 3. Source link in the app

- [x] 3.1 Introduction page in `streamlit_app.py`: a closing paragraph linking `https://github.com/grunde73/flycastsim` and naming AGPL-3.0-or-later (code) and CC BY-SA 4.0 (data). Add `test_intro_links_source` (switch off and on) to `tests/unit/test_app_navigation.py`. Verify: `uv run pytest tests/unit/test_app_navigation.py` passes.

## 4. Remove the font

- [x] 4.1 Delete `Open_Sans/`; `BrickSpringAnim` default font becomes `ImageFont.load_default(size=20)`; drop `FONT_FILE` and the path code; `pillow>=10.1` in `pyproject.toml`; remove the `Open_Sans` line in `docs/dev.rst`. Add a test that `BrickSpringAnim(df)` builds with no font argument. Verify: `uv run pytest tests/unit` passes; `git grep -i open_sans` finds nothing outside `openspec/changes/archive`.

## 5. Checks

- [x] 5.1 Run `uv run ruff check .`, `uv run lint-imports`, `uv run pytest`, and `openspec validate relicense-agpl-cc-by-sa --strict`. Verify: all pass.

## Workflow follow-up

- Archive the change with `/opsx:archive` after review.
- After the next release, check that PyPI and GitHub show the new licences.
