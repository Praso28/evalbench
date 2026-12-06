"""Budget-enforced search loop shared by every algorithm.

An algorithm is a function `algo(objective, lower, upper, rng, **params)` that
calls `objective(x)` until it raises BudgetExhausted. Every call counts against
the budget, including cache hits, so all algorithms get exactly the same number
of evaluations.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from evalbench.core.cache import CachedEvaluator


class BudgetExhausted(Exception):
    pass


@dataclass
class SearchResult:
    algorithm: str
    seed: int
    budget: int
    best_x: np.ndarray
    best_score: float
    scores: list[float] = field(default_factory=list)
    best_so_far: list[float] = field(default_factory=list)
    valid: list[bool] = field(default_factory=list)
    elapsed: list[float] = field(default_factory=list)  # seconds since start; not deterministic
    cache_hits: int = 0
    wall_seconds: float = 0.0
    #: (call index, candidate) every time the best score improved
    improvements: list[tuple[int, np.ndarray]] = field(default_factory=list)


def run_search(
    algo: Callable,
    name: str,
    evaluator: CachedEvaluator,
    budget: int,
    seed: int,
    eval_seed: int = 0,
    initial: list[np.ndarray] | None = None,
    **params,
) -> SearchResult:
    lower, upper = evaluator.evaluator.bounds
    rng = np.random.default_rng(seed)
    res = SearchResult(name, seed, budget, best_x=np.empty(0), best_score=-np.inf)
    t0 = time.perf_counter()

    def objective(x: np.ndarray) -> float:
        if len(res.scores) >= budget:
            raise BudgetExhausted
        x = np.clip(np.asarray(x, dtype=float), lower, upper)
        r, hit = evaluator.evaluate(x, eval_seed)
        res.cache_hits += int(hit)
        res.scores.append(r.score)
        res.valid.append(r.valid)
        if r.score > res.best_score:
            res.best_score, res.best_x = r.score, x.copy()
            res.improvements.append((len(res.scores) - 1, res.best_x))
        res.best_so_far.append(res.best_score)
        res.elapsed.append(time.perf_counter() - t0)
        return r.score

    try:
        for x in initial or []:
            objective(x)
        algo(objective, lower, upper, rng, **params)
    except BudgetExhausted:
        pass
    res.wall_seconds = time.perf_counter() - t0
    if len(res.scores) != budget:
        raise RuntimeError(f"{name} stopped after {len(res.scores)} of {budget} evaluations")
    return res
