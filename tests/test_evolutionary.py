import numpy as np

from evalbench.core.cache import CachedEvaluator
from evalbench.search.base import run_search
from evalbench.search.evolutionary import _geometric2d_crossover, evolutionary
from evalbench.search.random_search import random_search


def test_deterministic_and_exact_budget(sphere):
    a = run_search(evolutionary, "evo", CachedEvaluator(sphere), budget=300, seed=1, pop_size=16)
    b = run_search(evolutionary, "evo", CachedEvaluator(sphere), budget=300, seed=1, pop_size=16)
    assert a.scores == b.scores and len(a.scores) == 300


def test_beats_random_on_toy_problem(sphere):
    """Sanity check on a smooth toy problem, not a claim about real problems."""
    evo = [run_search(evolutionary, "evo", CachedEvaluator(sphere), 400, s, pop_size=16).best_score for s in range(3)]
    rnd = [run_search(random_search, "rnd", CachedEvaluator(sphere), 400, s).best_score for s in range(3)]
    assert min(evo) > max(rnd)


def test_elitism_keeps_best(sphere):
    """With elites, the population's best never drops between generations;
    without elites it can (checked on the same seed)."""
    def gen_bests(elites):
        bests = []
        run_search(evolutionary, "evo", CachedEvaluator(sphere), budget=16 * 30, seed=0, pop_size=16,
                   elites=elites, sigma0=0.5, sigma_decay=1.0,
                   on_generation=lambda g, pop, fit: bests.append(float(fit.max())))
        return bests

    with_elites = gen_bests(2)
    assert all(b2 >= b1 for b1, b2 in zip(with_elites, with_elites[1:]))
    without = gen_bests(0)
    assert any(b2 < b1 for b1, b2 in zip(without, without[1:]))


def test_geometric_crossover_keeps_point_count_and_points():
    rng = np.random.default_rng(0)
    a, b = rng.random(52), rng.random(52)
    for _ in range(50):
        c = _geometric2d_crossover(a, b, rng).reshape(-1, 2)
        assert c.shape == (26, 2)
        pts = {tuple(p) for p in a.reshape(-1, 2)} | {tuple(p) for p in b.reshape(-1, 2)}
        assert all(tuple(p) in pts for p in c)
