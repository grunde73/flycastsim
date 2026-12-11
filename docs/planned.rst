Planned features and ideas
==========================
A consolidated wishlist of features and ideas for :mod:`flycastsim`.  The
project is developed in an ad-hoc fashion as time and motivation permit, so
this page is an **evolving backlog**, not a roadmap with dates.  Some items are
small extensions of existing modules; others are larger research directions.

Contributions and suggestions are welcome — open an issue or pull request on
`GitHub <https://github.com/grunde73/flycastsim>`_.

Rod characterisation
------------------------------
Extending the :mod:`flycastsim.rod` module beyond swingweight toward a fuller
data-driven rod description.

*Done:* the **stiffness (EI) profile** and **mass distribution** are fitted
to filmed static bend tests, a tip-mass frequency test, the CCS point and
section masses (see :doc:`rod_profile`); three measured rods ship with the
package, and the app fits uploaded rods.  Still
open on that work:

* **Section masses for PA905** (its mass profile is a guess) and measured
  **rod diameters**.
* **Uncertainty estimates** of the fitted profiles, and use of the PA905
  **butt-rotation** image sets.
* **Mount model:** the zero-load frames sag more than the model allows on all
  rods (likely slack in the strapped mount); they are excluded for now.
* **Broader rod parameters.**  Derived quantities such as rod action, balance
  point and recommended line weight, built on the mass and stiffness profiles
  above.

Cast simulation
------------------------------
Line and leader, the casting stroke and a continuum model of rod and line
are in development, and will be published here when they are finished.
