"""CMA-ES, a stronger black-box baseline than the simple evolutionary search.

(mu/mu_w, lambda)-CMA-ES with rank-one and rank-mu covariance updates and
cumulative step-size adaptation, written from N. Hansen, "The CMA Evolution
Strategy: A Tutorial" (arXiv:1604.00772), section "A simple MATLAB/Octave code".
No new dependency. It maximises the objective.

The search runs in the unit cube (the bounds are rescaled), so sigma0 is a
fraction of the box width. Points outside the box are clipped before they are
evaluated, and the clipped points are used in the update (repair). When the
step size or the spread collapses, the strategy restarts from a new uniform
random mean with the same settings, so the whole budget is used.
"""

from __future__ import annotations

import numpy as np


def cmaes(objective, lower: np.ndarray, upper: np.ndarray, rng: np.random.Generator,
          sigma0: float = 0.2, popsize: int | None = None, tol_sigma: float = 1e-10,
          on_restart=None) -> None:
    n = len(lower)
    span = upper - lower
    lam = int(popsize) if popsize else 4 + int(3 * np.log(n))
    mu = lam // 2
    w = np.log(mu + 0.5) - np.log(np.arange(1, mu + 1))
    w /= w.sum()
    mueff = 1.0 / np.sum(w ** 2)
    cc = (4 + mueff / n) / (n + 4 + 2 * mueff / n)
    cs = (mueff + 2) / (n + mueff + 5)
    c1 = 2 / ((n + 1.3) ** 2 + mueff)
    cmu = min(1 - c1, 2 * (mueff - 2 + 1 / mueff) / ((n + 2) ** 2 + mueff))
    damps = 1 + 2 * max(0.0, np.sqrt((mueff - 1) / (n + 1)) - 1) + cs
    chi_n = np.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n * n))

    while True:  # one pass per restart; BudgetExhausted from objective() ends it
        m = rng.random(n)
        sigma = sigma0
        pc, ps = np.zeros(n), np.zeros(n)
        b, d = np.eye(n), np.ones(n)
        c = np.eye(n)
        gen = 0
        while sigma * d.max() > tol_sigma and d.max() < 1e7 * d.min():
            z = rng.standard_normal((lam, n))
            x = np.clip(m + sigma * (z * d) @ b.T, 0.0, 1.0)
            f = np.array([objective(lower + xi * span) for xi in x])
            order = np.argsort(-f, kind="stable")
            m_old = m
            y = (x[order[:mu]] - m_old) / sigma
            m = m_old + sigma * (w @ y)
            # cumulation; c^-1/2 = b diag(1/d) b^T
            inv_sqrt_c_y = b @ ((b.T @ (w @ y)) / d)
            ps = (1 - cs) * ps + np.sqrt(cs * (2 - cs) * mueff) * inv_sqrt_c_y
            gen += 1
            hsig = (np.linalg.norm(ps) / np.sqrt(1 - (1 - cs) ** (2 * gen)) / chi_n) < 1.4 + 2 / (n + 1)
            pc = (1 - cc) * pc + hsig * np.sqrt(cc * (2 - cc) * mueff) * (w @ y)
            c = ((1 - c1 - cmu) * c
                 + c1 * (np.outer(pc, pc) + (1 - hsig) * cc * (2 - cc) * c)
                 + cmu * (y.T * w) @ y)
            sigma *= np.exp((cs / damps) * (np.linalg.norm(ps) / chi_n - 1))
            c = np.triu(c) + np.triu(c, 1).T
            evals, b = np.linalg.eigh(c)
            d = np.sqrt(np.clip(evals, 1e-30, None))
        if on_restart is not None:
            on_restart(gen)
