"""Circle packing: place N circles in the unit square to maximise the sum of radii.

Candidate = N centres (x0, y0, x1, y1, ...) in [0, 1]. For fixed centres the best
radii are the solution of a linear program:

    maximise  sum r_i
    s.t.      r_i + r_j <= |c_i - c_j|      for all i < j
              0 <= r_i <= min(x_i, y_i, 1 - x_i, 1 - y_i)

solved with scipy's HiGHS. The LP solution can violate constraints by up to the
solver's feasibility tolerance, so radii are shrunk by a small margin and then
checked by the independent stdlib validator. Score = validated sum of radii;
an invalid packing scores 0.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import linprog

from evalbench.core.evaluator import EvalResult, Evaluator
from evalbench.problems.circle_packing.validator import validate_packing

#: Absolute shrink applied to every LP radius (HiGHS default feasibility tol is 1e-7).
SAFETY_MARGIN = 1e-6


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
    version = "1"

    def __init__(self, n: int = 26):
        self.n = n

    @property
    def dim(self) -> int:
        return 2 * self.n

    @property
    def bounds(self):
        return np.zeros(self.dim), np.ones(self.dim)

    def _solve(self, candidate: np.ndarray) -> tuple[np.ndarray, float]:
        centres = np.clip(np.asarray(candidate, dtype=float).reshape(self.n, 2), 0.0, 1.0)
        radii, lp_obj = lp_radii(centres)
        radii = np.clip(radii - SAFETY_MARGIN, 0.0, None)
        return np.column_stack([centres, radii]), lp_obj

    def circles(self, candidate: np.ndarray) -> np.ndarray:
        """(n, 3) array of (x, y, r) after LP and safety margin."""
        return self._solve(candidate)[0]

    def evaluate(self, candidate: np.ndarray, seed: int = 0) -> EvalResult:
        # Deterministic: seed is unused, accepted for interface parity.
        circles, lp_obj = self._solve(candidate)
        rep = validate_packing(circles.tolist(), n_expected=self.n)
        if not rep.valid:
            return EvalResult(0.0, False, {"lp_objective": lp_obj, "errors": rep.errors[:5]})
        return EvalResult(rep.sum_radii, True, {"lp_objective": lp_obj, "n": self.n})
