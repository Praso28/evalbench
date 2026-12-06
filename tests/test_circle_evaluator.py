import math

import numpy as np
import pytest

from evalbench.problems.circle_packing.problem import SAFETY_MARGIN, CirclePacking, lp_radii
from evalbench.problems.circle_packing.validator import validate_packing


def test_single_centred_circle_gets_radius_half():
    r, obj = lp_radii(np.array([[0.5, 0.5]]))
    assert math.isclose(r[0], 0.5, abs_tol=1e-9)
    assert math.isclose(obj, 0.5, abs_tol=1e-9)


def test_two_circles_hand_computed():
    # Centres (0.25, 0.5) and (0.75, 0.5): walls allow 0.25 each, distance 0.5 allows sum 0.5.
    # Optimum is r = (0.25, 0.25), sum 0.5.
    r, obj = lp_radii(np.array([[0.25, 0.5], [0.75, 0.5]]))
    assert math.isclose(obj, 0.5, abs_tol=1e-9)
    assert np.allclose(r, [0.25, 0.25], atol=1e-9)


def test_two_circles_wall_limited():
    # Centres (0.1, 0.5) and (0.6, 0.5): circle 0 capped at 0.1 by the wall,
    # distance 0.5 leaves 0.4 for circle 1, which its wall (0.4) also allows. Sum 0.5.
    _, obj = lp_radii(np.array([[0.1, 0.5], [0.6, 0.5]]))
    assert math.isclose(obj, 0.5, abs_tol=1e-9)


@pytest.mark.parametrize("seed", range(50))
def test_evaluator_output_passes_independent_validator(seed):
    prob = CirclePacking(26)
    cand = np.random.default_rng(seed).random(prob.dim)
    res = prob.evaluate(cand)
    assert res.valid
    rep = validate_packing(prob.circles(cand).tolist(), n_expected=26)
    assert rep.valid, rep.errors
    assert math.isclose(rep.sum_radii, res.score, rel_tol=0, abs_tol=1e-12)
    # score sits just under the LP optimum by at most n * margin
    assert res.metrics["lp_objective"] - res.score <= 26 * SAFETY_MARGIN + 1e-9


def test_coincident_centres_are_valid_with_zero_radii():
    prob = CirclePacking(26)
    res = prob.evaluate(np.full(prob.dim, 0.5))
    assert res.valid
    assert res.score >= 0


@pytest.mark.parametrize("seed", range(20))
def test_margin_is_the_smallest_the_validator_accepts(seed):
    from evalbench.problems.circle_packing.problem import MARGINS

    prob = CirclePacking(26)
    cand = np.random.default_rng(seed).random(prob.dim)
    res = prob.evaluate(cand)
    m = res.metrics["margin"]
    centres = cand.reshape(26, 2)
    r, _ = lp_radii(centres)
    k = MARGINS.index(m)
    for smaller in MARGINS[:k]:
        rep = validate_packing(np.column_stack([centres, np.clip(r - smaller, 0, None)]).tolist())
        assert not rep.valid
    assert res.metrics["lp_objective"] - res.score <= 26 * m + 1e-12


def test_margin_beats_old_fixed_margin():
    prob = CirclePacking(26)
    cand = np.random.default_rng(0).random(prob.dim)
    res = prob.evaluate(cand)
    assert res.score > res.metrics["lp_objective"] - 26 * SAFETY_MARGIN
