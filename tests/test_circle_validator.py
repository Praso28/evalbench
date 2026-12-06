import math

from evalbench.problems.circle_packing.validator import validate_packing




def test_hand_built_valid_packing_passes():
    # 5x5 grid, centres 0.2 apart, r=0.099 leaves a 0.002 gap (exact touching
    # can fail a zero-tolerance check through float rounding), plus one r=0
    # circle in a gap: its distance to the nearest centres is ~0.1414 > 0.099.
    circles = [(0.1 + 0.2 * i, 0.1 + 0.2 * j, 0.099) for i in range(5) for j in range(5)]
    circles.append((0.2, 0.2, 0.0))
    rep = validate_packing(circles)
    assert rep.valid, rep.errors
    assert math.isclose(rep.sum_radii, 25 * 0.099)


def test_exactly_touching_float_circles_are_rejected():
    """Documents the zero-tolerance choice: the evaluator must leave a margin."""
    circles = [(0.1 + 0.2 * i, 0.1 + 0.2 * j, 0.1) for i in range(5) for j in range(5)]
    circles.append((0.2, 0.2, 0.0))
    assert not validate_packing(circles).valid


def test_overlap_fails():
    circles = [(0.25, 0.5, 0.2), (0.5, 0.5, 0.2)] + [(0.9, 0.9, 0.0)] * 24
    rep = validate_packing(circles)
    assert not rep.valid
    assert any("0 and 1 overlap" in e for e in rep.errors)


def test_out_of_bounds_fails():
    circles = [(0.05, 0.5, 0.1)] + [(0.5, 0.5, 0.0)] * 25
    rep = validate_packing(circles)
    assert not rep.valid
    assert any("outside" in e for e in rep.errors)


def test_wrong_count_fails():
    rep = validate_packing([(0.5, 0.5, 0.1)] * 3)
    assert not rep.valid
    assert any("expected 26" in e for e in rep.errors)


def test_nan_and_negative_fail():
    base = [(0.5, 0.5, 0.0)] * 24
    assert not validate_packing(base + [(float("nan"), 0.5, 0.1), (0.2, 0.2, 0.0)]).valid
    assert not validate_packing(base + [(0.5, 0.5, -0.1), (0.2, 0.2, 0.0)]).valid
