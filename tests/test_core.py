import numpy as np

from evalbench.core.cache import CachedEvaluator, cache_key
from evalbench.core.store import read_jsonl, write_jsonl
from evalbench.search.base import run_search
from evalbench.search.random_search import random_search


def test_cache_hit_returns_same_result_and_skips_eval(sphere, tmp_path):
    ce = CachedEvaluator(sphere, tmp_path, tag="a")
    x = np.array([0.1, 0.2, 0.3, 0.4, 0.5])
    r1, hit1 = ce.evaluate(x)
    r2, hit2 = ce.evaluate(x)
    assert (hit1, hit2) == (False, True)
    assert r1.score == r2.score and sphere.calls == 1
    # A fresh wrapper reads the cache from disk.
    ce2 = CachedEvaluator(sphere, tmp_path, tag="b")
    r3, hit3 = ce2.evaluate(x)
    assert hit3 and r3.score == r1.score and sphere.calls == 1


def test_cache_key_depends_on_seed_and_version():
    x = np.zeros(3)
    assert cache_key("p", "1", 0, x) != cache_key("p", "1", 1, x)
    assert cache_key("p", "1", 0, x) != cache_key("p", "2", 0, x)


def test_budget_is_exact_and_best_so_far_monotone(sphere):
    res = run_search(random_search, "random", CachedEvaluator(sphere), budget=37, seed=3)
    assert len(res.scores) == 37
    assert all(b2 >= b1 for b1, b2 in zip(res.best_so_far, res.best_so_far[1:]))
    assert res.best_score == max(res.scores)


def test_same_seed_same_trajectory(sphere):
    a = run_search(random_search, "random", CachedEvaluator(sphere), budget=50, seed=7)
    b = run_search(random_search, "random", CachedEvaluator(sphere), budget=50, seed=7)
    c = run_search(random_search, "random", CachedEvaluator(sphere), budget=50, seed=8)
    assert a.scores == b.scores
    assert a.scores != c.scores


def test_initial_candidates_count_against_budget(sphere):
    res = run_search(random_search, "random", CachedEvaluator(sphere), budget=10, seed=0,
                     initial=[np.full(5, 0.3)])
    assert len(res.scores) == 10 and res.scores[0] == 0.0


def test_jsonl_roundtrip(tmp_path):
    recs = [{"a": 1, "b": np.float64(0.5)}, {"a": 2, "b": np.array([1.0, 2.0])}]
    write_jsonl(tmp_path / "x.jsonl", recs)
    assert read_jsonl(tmp_path / "x.jsonl") == [{"a": 1, "b": 0.5}, {"a": 2, "b": [1.0, 2.0]}]
