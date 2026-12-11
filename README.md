# flycastsim
A web-app and library with functions for simulating flycasts.

The package is a work in progress, and it will (maybe) be
further developed when time and motivation permits.

## The workflow
`flycastsim` is organised as five steps. Steps 1 and 2 are available here;
steps 3 to 5 (line and leader, casting parameters, and the cast simulation)
are in development and will be published when they are finished.

| Step | Library | Notebook | App |
|---|---|---|---|
| 1. Simple 1-D model | `flycastsim.sho` | `01_simple_1d_model` | Simple 1D model |
| 2. Rod characteristics | `flycastsim.rod` | `02_rod_characteristics` | Rod parameters |

1. **Simple 1-D model** — a *brick-spring-car* toy model of casting.
2. **Rod characteristics** (`flycastsim.rod`):
   - **Swingweight** — the moment of inertia about the rod butt from simple
     per-section measurements (Løvoll & Angus, *Measuring fly rod
     "swingweight"*, 2008), with ferrule-overlap and reel-seat/grip
     corrections. The paper's worked examples and two measured rods (T&T
     Paradigm 905-3, Sage TCR 590-4) are bundled as presets.
   - **Stiffness and mass profiles** — the bending stiffness EI(s) and mass
     per length μ(s) along a rod, fitted to a **static bend test** filmed
     frame by frame (the rod centre line is traced in every image and a
     large-deflection *elastica* model is fitted to all frames at once), a
     **tip-mass frequency test**, the **Common Cents System** point and,
     when available, section masses. Three measured rods (T&T Paradigm
     905-3, Sage XP 590-4, Sage TCR 590-4) ship with the package.

## The app
The app is written in Python and runs in the browser using
[Streamlit](https://streamlit.io/). Its sections follow the workflow:
**Simple 1D model** (step 1) and **Rod parameters** (step 2) with three
views: **Swingweight**, **Stiffness profiles** (compare the fitted rods) and
**Upload & fit** (fit your own rod from a zipped data set or a guided form,
with click-to-place calibration points, and download the result).
The app is also publicly available at
[https://share.streamlit.io/grunde73/flycastsim/main](https://share.streamlit.io/grunde73/flycastsim/main)
(long fits are slow there).

Up-to date documentation is found at:
[https://grunde73.github.io/flycastsim](https://grunde73.github.io/flycastsim)


## Quickstart
The project is managed with [uv](https://docs.astral.sh/uv/). Install uv
(see the [uv installation docs](https://docs.astral.sh/uv/getting-started/installation/)),
then from the terminal do:
```shell
$ git clone git@github.com:grunde73/flycastsim.git
$ cd flycastsim
$ uv sync
$ uv run streamlit run streamlit_app.py
```
This creates an isolated virtual environment (`.venv`), installs the
`flycastsim` package together with the app and development dependencies (the
default dependency groups), and launches the app in your default browser at
http://localhost:8501. uv automatically provisions a compatible Python
interpreter (>= 3.12) for you. `uv sync --all-extras` also installs the
documentation tools.

A `requirements.txt` (auto-generated with `uv export`) is also provided for
environments that use plain `pip`, such as Streamlit Community Cloud:
```shell
$ pip install -r requirements.txt
$ streamlit run streamlit_app.py
```

## Examples
- `examples/notebooks/` — Jupyter notebooks that follow the workflow
  (`01_simple_1d_model`, `02_rod_characteristics`). Open them in an editor
  with notebook support, using the project's `.venv` as the kernel, or start
  JupyterLab with `uv run --with jupyterlab jupyter lab examples/notebooks`.
- `examples/rod_profile_fit.py` — fit a measured rod end to end
  (`uv run python examples/rod_profile_fit.py --rod assets/XP590 --preset quick`).
- Using a fitted rod:
  ```python
  from flycastsim.rod import load_fitted_rods

  rods = {r.id: r for r in load_fitted_rods()}        # PA905, TCR590, XP590
  xp = rods["XP590"]
  print(xp.EI(1.2), xp.mass_g, xp.swingweight_gm2)
  ```

The measurement data sets of the bundled rods (bend-test images, frequency
tests, `rod.yaml` descriptions) are in `assets/<ROD>/`.


## Documentation
The full package documentation is found in the [docs](./docs/)
folder, and it is written in reStructuredText
for [Sphinx](https://www.sphinx-doc.org/en/master/), with the
[Read The Docs theme](https://sphinx-rtd-theme.readthedocs.io/en/stable/) and
[sphinx-autoapi](https://sphinx-autoapi.readthedocs.io/en/latest/index.html)
to generate the API documentation from the source code.

Build and open the documentation with:
```shell
$ uv run --extra docs --directory docs make html
$ open docs/build/html/index.html
```

The docs are also available online here:
[https://grunde73.github.io/flycastsim](https://grunde73.github.io/flycastsim)


## Contributing
See the [Develop / Contribute guide](./docs/dev.rst), which covers the
tests and the checks.

For AI coding agents, the repo links the `developing-with-streamlit` skill
that ships with Streamlit into `.agents/skills` and `.claude/skills`. The
links point into `.venv`, so they only work after `uv sync` with Python 3.15.


## License
Copyright 2021-2026 Grunde Løvoll.

- **Code** (the package, the app, tests, examples, notebooks and scripts):
  [AGPL-3.0-or-later](./LICENSE). If you run a changed version as a web
  service, you must offer its source to the users.
- **Data and docs**: the measurements, photos and video in `assets/`, the
  bundled data in `src/flycastsim/data/`, and the prose in `docs/`:
  [CC BY-SA 4.0](./LICENSES/CC-BY-SA-4.0.txt).
- **Agent tooling** in `.claude/` and `.github/` keeps its own licences,
  stated next to the files.

Version 0.0.2 and earlier were released under BSD-2-Clause.


## Disclaimer
> "Essentially, all models are wrong, but some are useful."
> George E. P. Box

Remember, models are just models. So be critical and aware
of the limitations and assumptions of all models, including
the ones found here :-D
