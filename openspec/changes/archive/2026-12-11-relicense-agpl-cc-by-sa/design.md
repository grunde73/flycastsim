# Design

## Context

See proposal.md for the why. Today: `LICENSE` is BSD-2-Clause (2021),
`pyproject.toml` has `license = { text = "BSD-2-Clause" }` and the BSD
classifier, `docs/conf.py` says `2021`. `Open_Sans/` (SIL OFL) sits at the
repo root and is read only by `BrickSpringAnim` in `sho/helpers.py`, through a
path that exists only in a source checkout. The agent tooling in `.claude/`
and `.github/` carries its own licences (MIT, Apache-2.0) and stays as is.

## Goals / Non-Goals

**Goals:**
- One rule a reader can apply: data and docs prose are CC BY-SA 4.0,
  everything else is AGPL-3.0-or-later.
- Tools that read package metadata (pip, PyPI, GitHub) see the right licences.

**Non-Goals:**
- Per-file SPDX headers or a REUSE compliance check.
- Removing `BrickSpringAnim` or the stale `flycast_dev_explore.ipynb`.
- Relicensing released versions; they stay BSD-2-Clause.

## Decisions

**Licence files.** `LICENSE` holds the unmodified AGPL-3.0 text, so GitHub
and other tools detect it. `LICENSES/CC-BY-SA-4.0.txt` holds the CC legal
code. Both texts are copied unmodified from gnu.org and creativecommons.org.
Alternative: `LICENSES/` only, REUSE style. Rejected: GitHub's licence
detection reads the root `LICENSE`.

**Package metadata (PEP 639).** `license = "AGPL-3.0-or-later AND
CC-BY-SA-4.0"` and `license-files = ["LICENSE", "LICENSES/*"]`; build
requirement `hatchling>=1.27`, which supports both. The BSD classifier goes
(classifiers next to an SPDX expression are deprecated). The sdist include
list gains `LICENSES`. Both texts end up in the wheel's licence folder.

**Where the split is stated.** A "License" section in `README.md` lists:
AGPL for code; CC BY-SA 4.0 for `assets/`, `src/flycastsim/data/` and docs
prose; copyright 2021-2026 Grunde Løvoll; versions up to 0.0.2 BSD-2-Clause.
`docs/conf.py` copyright becomes `2021-2026, Grunde Løvoll`. No per-folder
licence files. Alternative: a `LICENSE` note in each data folder. Rejected:
more files to keep in sync, and the README plus metadata already say it.

**Version boundary.** Bump the version to 0.0.3, so "0.0.2 and earlier" is a
clear BSD boundary.

**Source link.** A short paragraph at the end of the Introduction page with
the repository URL and the two licences. Same text with the switches on or
off.

**Font.** Delete `Open_Sans/`. `BrickSpringAnim` without a `font` argument
uses `ImageFont.load_default(size=20)`, scalable since Pillow 10.1; the
dependency becomes `pillow>=10.1`. A caller can still pass any font.
Alternative: keep the font and its OFL licence. Rejected by the owner: one
less licence, and the path was broken in an installed package anyway.

## Risks / Trade-offs

- [Library users who cannot accept AGPL] → stated in the README; old BSD
  versions remain available.
- [Pillow's built-in font looks different from Open Sans] → only the default
  of an unused-by-the-app class; callers can pass a font.
- [`hatchling` older than 1.27 in some build] → pinned in `build-system`.

## Migration Plan

Single commit. Rollback is reverting it; nothing outside the repository
changes until a release is published.
