Develop / Contribute
=======================
Please read the following if you want to hack on or contribute to the
``flycastsim`` package.

The project is managed with `uv <https://docs.astral.sh/uv/>`_ and built with
the `hatchling <https://hatch.pypa.io/latest/>`_ build backend; all
configuration lives in ``pyproject.toml`` (there is no ``setup.py``).  After
cloning, ``uv sync --all-extras`` creates the ``.venv`` and installs the
package together with every optional dependency (the ``dev`` and ``app``
dependency groups are installed by default).  Run the app locally with
``uv run streamlit run streamlit_app.py``.

The example notebooks in ``examples/notebooks/`` are executed by the test
suite (``tests/unit/test_example_notebooks.py``), so a notebook that stops
working fails the tests.  Commit them with the outputs cleared, and import
only the public API in them.  The notebook tools (``ipykernel``, ``nbclient``)
are in the ``dev`` dependency group and must stay out of the ``app`` group,
so they are not installed in the Streamlit deployment.

The sections follow the workflow: the standalone 1-D model and rod
characteristics.  The later steps (line and leader, casting parameters and the
cast simulation) are in development and not published yet.


Package structure
---------------------
The project uses a ``src`` layout.  The package has ``sho`` (the simple 1-D
*brick-spring-car* harmonic-oscillator model) and ``rod`` (rod parameters:
swingweight and the stiffness/mass profile fit).  The main files and folders
are:

.. code-block:: text

    .
    ├── README.md                 (main readme file)
    ├── pyproject.toml            (project metadata, deps, build + tool config)
    ├── uv.lock                   (uv lock file - pinned dependency versions)
    ├── requirements.txt          (auto-generated with `uv export`, for plain pip)
    ├── scripts                   (dependency audit, requirements.txt check)
    ├── docs                      (folder - Sphinx documentation)
    ├── examples                  (scripts, e.g. rod_profile_fit.py)
    │   └── notebooks             (example notebooks, one per workflow step)
    ├── assets                    (measurement data sets: <ROD>/rod.yaml,
    │                              bend-test frames, frequency tests, fits;
    │                              not packaged)
    ├── streamlit_app.py          (Streamlit simulator app)
    ├── rod_profile_pages.py      (app views: Stiffness profiles, Upload & fit)
    ├── src
    │   └── flycastsim            (folder - package source)
    │       ├── __init__.py       (public API re-exports)
    │       ├── sho               (simple 1-D brick-spring-car model)
    │       │   ├── model.py      (the forced-harmonic-oscillator simulation)
    │       │   ├── helpers.py    (plotly plotting + animation helpers)
    │       │   └── matlab        (original Matlab reference implementation)
    │       ├── rod               (rod parameters: swingweight, elastica,
    │       │                      vibration, imaging, profile fit, fitted
    │       │                      rods, rod.yaml loader, archives)
    │       └── data              (bundled fitted rods, example and measured
    │                              rods)
    ├── tests                     (folder - pytest tests)
    │   ├── conftest.py           (fixtures for pytest)
    │   ├── pytest.ini            (pytest configuration)
    │   └── unit                  (folder - unit tests)
    └── .github/workflows         (ci.yml runs checks and tests, security.yml
                                   audits dependencies, docs.yml deploys docs)


Test driven development
--------------------------
Please make sure any new functionality added to the package is tested
using `pytest`. All test code and data should be located in the
``./tests/`` folder in the package root folder.

Run the suite with::

    uv run pytest

The same tests run automatically in CI (``.github/workflows/ci.yml``) on every
push and pull request against ``main``, together with Ruff and the
``requirements.txt`` check.

For more information on using and running ``pytest`` see `pytest documentation <https://docs.pytest.org/en/latest/index.html>`_
or a random `tutorial <https://semaphoreci.com/community/tutorials/testing-python-applications-with-pytest>`_
or this `tutorial <https://realpython.com/pytest-python-testing/>`_ .


Checks
--------------------
Before sending a change, run::

    uv run ruff check .
    uv run pytest
    scripts/check_requirements.sh

To upgrade the locked Python dependencies and regenerate the pip-compatible
``requirements.txt``::

    scripts/upgrade_dependencies.sh

``.github/workflows/security.yml`` runs a dependency audit (``uv audit``)
every week.


Branches and remotes
---------------------
The repository has two remotes with the same ``main``: ``origin`` (the
private development repository) and ``public``
(`grunde73/flycastsim <https://github.com/grunde73/flycastsim>`_).

* Unfinished work lives on ``feature/*`` branches, pushed to ``origin`` only.
  Merge ``main`` into a long-lived feature branch now and then.
* A finished feature is squash-merged into ``dev`` (to collect several) or
  straight into ``main``, as one commit.
* ``main`` is pushed to both: ``git push origin main`` and
  ``git push public main``.
* The ``public-push`` pre-push hook refuses any other branch or tag to the
  public repository.  Install the hooks with::

      uv run pre-commit install --hook-type pre-commit --hook-type pre-push


Documentation
---------------
The documentation is built using `Sphinx <https://www.sphinx-doc.org/en/master/index.html>`_
and `reStructuredText <https://docutils.sourceforge.io/rst.html>`_, including
automatically generated API documentation from source doc-strings (via
`sphinx-autoapi <https://sphinx-autoapi.readthedocs.io/>`_).

Build the docs locally with the ``docs`` optional dependencies::

    uv run --extra docs --directory docs make html

The result is written to ``docs/build/html`` (this folder is git-ignored and
should not be committed).

Documentation is published automatically to `GitHub Pages
<https://grunde73.github.io/flycastsim>`_ by the ``.github/workflows/docs.yml``
workflow on every push to ``main``: it rebuilds the Sphinx site and deploys it
with ``actions/deploy-pages``.  There is no need to build or commit the HTML by
hand.

For more on the required packages see the project ``README.md``.
