"""Circle packing: place N circles in the unit square to maximise the sum of radii.

Candidate = N centres (x0, y0, x1, y1, ...) in [0, 1]. For fixed centres the best
radii are the solution of a linear program:

    maximise  sum r_i
    s.t.      r_i + r_j <= |c_i - c_j|      for all i < j
              0 <= r_i <= min(x_i, y_i, 1 - x_i, 1 - y_i)

solved with scipy's HiGHS. The LP solution can violate constraints by up to the
solver's feasibility tolerance, so every radius is shrunk by a margin. The margin
is the SMALLEST value in MARGINS that the independent stdlib validator accepts.
The validator decides every constraint exactly (rational arithmetic on the float
values, zero tolerance).
Score = validated sum of radii; if no margin up to 1e-6 validates, the packing
is invalid and scores 0.

Version 1 used a fixed 1e-6 margin, which cost 26 x 1e-6 = 2.6e-5 of score on
every packing. Version 2 introduced the margin ladder, but its validator compared
floats (math.hypot), which accepted some packings that overlap by ~1e-17 in exact
arithmetic (5 of 60 sampled outputs). Version 3 uses the exact validator.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import linprog

from evalbench.core.evaluator import EvalResult, Evaluator
from evalbench.problems.circle_packing.validator import validate_packing

#: Largest absolute shrink ever applied to an LP radius (HiGHS feasibility tol is 1e-7).
SAFETY_MARGIN = 1e-6
#: Margins tried in order; the first one the validator accepts is used.
MARGINS = (0.0,) + tuple(10.0**k for k in range(-15, -5))


def lp_radii(centres: np.ndarray) -> tuple[np.ndarray, float]:
    """Optimal radii for fixed centres (shape (n, 2)). Returns (radii, lp_objective)."""
    n = len(centres)
    wall = np.minimum.reduce([centres[:, 0], centres[:, 1], 1 - centres[:, 0], 1 - centres[:, 1]])
    wall = np.clip(wall, 0.0, None)
    iu, ju = np.triu_indices(n, k=1)
    dist = np.hypot(*(centres[iu] - centres[ju]).T)
    a = np.zeros((len(iu), n))
    rows = np.arange(len(iu))
    a[rows, iu] = 1.0
    a[rows, ju] = 1.0
    res = linprog(
        c=-np.ones(n), A_ub=a, b_ub=dist, bounds=list(zip(np.zeros(n), wall)), method="highs"
    )
    if res.status != 0:
        return np.zeros(n), 0.0
    return np.asarray(res.x), float(-res.fun)


class CirclePacking(Evaluator):
    problem_id = "circle_packing"
    version = "3"  # v3: margin ladder checked by the exact validator (v2: float validator)

    def __init__(self, n: int = 26):
        self.n = n

    @property
    def dim(self) -> int:
        return 2 * self.n

    @property
    def bounds(self):
        return np.zeros(self.dim), np.ones(self.dim)

    def _solve(self, candidate: np.ndarray):
        """Returns (circles (n, 3), lp_objective, margin used or None, validation report)."""
        centres = np.clip(np.asarray(candidate, dtype=float).reshape(self.n, 2), 0.0, 1.0)
        radii, lp_obj = lp_radii(centres)
        rep = None
        for m in MARGINS:
            circles = np.column_stack([centres, np.clip(radii - m, 0.0, None)])
            rep = validate_packing(circles.tolist(), n_expected=self.n)
            if rep.valid:
                return circles, lp_obj, m, rep
        return circles, lp_obj, None, rep

    def circles(self, candidate: np.ndarray) -> np.ndarray:
        """(n, 3) array of (x, y, r) after LP and the chosen margin."""
        return self._solve(candidate)[0]

    def evaluate(self, candidate: np.ndarray, seed: int = 0) -> EvalResult:
        # Deterministic: seed is unused, accepted for interface parity.
        _, lp_obj, margin, rep = self._solve(candidate)
        if margin is None:
            return EvalResult(0.0, False, {"lp_objective": lp_obj, "errors": rep.errors[:5]})
        return EvalResult(rep.sum_radii, True, {"lp_objective": lp_obj, "margin": margin, "n": self.n})
