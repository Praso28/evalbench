"""Multistart SLSQP for circle packing: a gradient-based local optimiser.

Each start is a random set of centres. SLSQP then moves centres AND radii
together (78 variables for n=26) to maximise the sum of radii subject to

    x_i - r_i >= 0,  1 - x_i - r_i >= 0   (same for y)        containment
    (x_i - x_j)^2 + (y_i - y_j)^2 - (r_i + r_j)^2 >= 0         no overlap

with analytic Jacobians. Only the refined CENTRES are kept: they go through the
normal evaluator (exact LP radii, 1e-6 shrink, independent validator), so the
score is checked exactly like every other arm's. If SLSQP reports failure or
collapses two centres onto each other, the unrefined start is scored instead.

Budget: one evaluator call per start. Each start also costs SLSQP's internal
iterations, so this arm uses far more compute per evaluator call than random or
evolutionary search; the report shows wall time per run for that reason.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import minimize

from evalbench.problems.circle_packing.problem import lp_radii


def slsqp_refine(centres: np.ndarray, maxiter: int = 500) -> tuple[np.ndarray, bool]:
    """Returns (refined centres, ok). ok=False means the caller should use the start."""
    n = len(centres)
    iu, ju = np.triu_indices(n, 1)
    p = len(iu)
    idx = np.arange(n)
    r0, _ = lp_radii(centres)
    z0 = np.concatenate([centres[:, 0], centres[:, 1], r0])

    def f(z):
        return -z[2 * n:].sum()

    grad = np.zeros(3 * n)
    grad[2 * n:] = -1.0

    def cons(z):
        x, y, r = z[:n], z[n:2 * n], z[2 * n:]
        dx, dy, rs = x[iu] - x[ju], y[iu] - y[ju], r[iu] + r[ju]
        return np.concatenate([x - r, 1 - x - r, y - r, 1 - y - r, dx * dx + dy * dy - rs * rs])

    def jac(z):
        x, y, r = z[:n], z[n:2 * n], z[2 * n:]
        j = np.zeros((4 * n + p, 3 * n))
        j[idx, idx], j[idx, 2 * n + idx] = 1, -1
        j[n + idx, idx], j[n + idx, 2 * n + idx] = -1, -1
        j[2 * n + idx, n + idx], j[2 * n + idx, 2 * n + idx] = 1, -1
        j[3 * n + idx, n + idx], j[3 * n + idx, 2 * n + idx] = -1, -1
        dx, dy, rs = x[iu] - x[ju], y[iu] - y[ju], r[iu] + r[ju]
        rows = 4 * n + np.arange(p)
        j[rows, iu], j[rows, ju] = 2 * dx, -2 * dx
        j[rows, n + iu], j[rows, n + ju] = 2 * dy, -2 * dy
        j[rows, 2 * n + iu], j[rows, 2 * n + ju] = -2 * rs, -2 * rs
        return j

    res = minimize(f, z0, jac=lambda z: grad, method="SLSQP",
                   bounds=[(0.0, 1.0)] * (2 * n) + [(0.0, 0.5)] * n,
                   constraints=[{"type": "ineq", "fun": cons, "jac": jac}],
                   options={"maxiter": maxiter, "ftol": 1e-12})
    out = np.clip(np.column_stack([res.x[:n], res.x[n:2 * n]]), 0.0, 1.0)
    if not res.success or not np.all(np.isfinite(out)):
        return centres, False
    if np.min(np.hypot(out[iu, 0] - out[ju, 0], out[iu, 1] - out[ju, 1])) < 1e-9:
        return centres, False
    return out, True


def multistart_slsqp(objective, lower: np.ndarray, upper: np.ndarray, rng: np.random.Generator,
                     maxiter: int = 500) -> None:
    """Random start -> SLSQP -> evaluate, until the budget (number of starts) runs out."""
    n = len(lower) // 2
    while True:
        start = (lower + rng.random(len(lower)) * (upper - lower)).reshape(n, 2)
        refined, _ = slsqp_refine(start, maxiter)
        objective(refined.reshape(-1))
