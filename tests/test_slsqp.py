import numpy as np

from evalbench.core.cache import CachedEvaluator
from evalbench.problems.circle_packing.local_search import multistart_slsqp, slsqp_refine
from evalbench.problems.circle_packing.problem import CirclePacking
from evalbench.problems.circle_packing.validator import validate_packing
from evalbench.search.base import run_search


def test_refined_centres_score_valid_and_improve_on_start():
    prob = CirclePacking(26)
    improved = 0
    for seed in range(5):
        start = np.random.default_rng(seed).random((26, 2))
        refined, ok = slsqp_refine(start)
        s0, s1 = prob.evaluate(start.reshape(-1)), prob.evaluate(refined.reshape(-1))
        assert s1.valid
        rep = validate_packing(prob.circles(refined.reshape(-1)).tolist())
        assert rep.valid, rep.errors
        improved += ok and s1.score > s0.score
    assert improved >= 3  # SLSQP should usually beat its own random start


def test_failed_refinement_falls_back_to_start(monkeypatch):
    import evalbench.problems.circle_packing.local_search as ls

    class Fail:
        success = False
        x = np.zeros(78)

    monkeypatch.setattr(ls, "minimize", lambda *a, **k: Fail())
    start = np.random.default_rng(0).random((26, 2))
    out, ok = ls.slsqp_refine(start)
    assert not ok and np.array_equal(out, start)


def test_collapsed_centres_fall_back(monkeypatch):
    import evalbench.problems.circle_packing.local_search as ls

    class Collapsed:
        success = True
        x = np.concatenate([np.full(52, 0.5), np.zeros(26)])

    monkeypatch.setattr(ls, "minimize", lambda *a, **k: Collapsed())
    start = np.random.default_rng(0).random((26, 2))
    out, ok = ls.slsqp_refine(start)
    assert not ok and np.array_equal(out, start)


def test_multistart_is_deterministic_and_counts_starts():
    a = run_search(multistart_slsqp, "slsqp", CachedEvaluator(CirclePacking()), budget=3, seed=4)
    b = run_search(multistart_slsqp, "slsqp", CachedEvaluator(CirclePacking()), budget=3, seed=4)
    assert len(a.scores) == 3 and a.scores == b.scores
