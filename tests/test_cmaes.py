import numpy as np

from evalbench.core.cache import CachedEvaluator
from evalbench.search.base import run_search
from evalbench.search.cmaes import cmaes
from evalbench.search.evolutionary import evolutionary


def test_deterministic_and_exact_budget(sphere):
    a = run_search(cmaes, "cma", CachedEvaluator(sphere), budget=301, seed=3)
    b = run_search(cmaes, "cma", CachedEvaluator(sphere), budget=301, seed=3)
    assert a.scores == b.scores and len(a.scores) == 301


def test_converges_on_sphere(sphere):
    """On a smooth toy problem CMA-ES should get very close to the optimum, and beat
    the simple evolutionary search at the same budget. Sanity check only."""
    cma = [run_search(cmaes, "cma", CachedEvaluator(sphere), 2000, s).best_score for s in range(3)]
    evo = [run_search(evolutionary, "evo", CachedEvaluator(sphere), 2000, s, pop_size=16).best_score for s in range(3)]
    assert min(cma) > max(evo)
    assert min(cma) > -1e-8


def test_restarts_use_the_whole_budget(sphere):
    restarts = []
    r = run_search(cmaes, "cma", CachedEvaluator(sphere), 3000, 0, tol_sigma=1e-3,
                   on_restart=restarts.append)
    assert len(r.scores) == 3000 and len(restarts) >= 1
