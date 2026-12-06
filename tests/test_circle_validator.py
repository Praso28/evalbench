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


# --- exact arithmetic (validator v2) -------------------------------------------------

import json
import random
from fractions import Fraction
from pathlib import Path


def _old_float_check(circles):
    """The float comparison the validator used before it became exact."""
    for x, y, r in circles:
        if not (r >= 0 and x - r >= 0 and x + r <= 1 and y - r >= 0 and y + r <= 1):
            return False
    for i in range(len(circles)):
        for j in range(i + 1, len(circles)):
            xi, yi, ri = circles[i]
            xj, yj, rj = circles[j]
            if math.hypot(xi - xj, yi - yj) < ri + rj:
                return False
    return True


def _pair_ok_exact(a, b):
    (xi, yi, ri), (xj, yj, rj) = [tuple(Fraction(v) for v in c) for c in (a, b)]
    return (xi - xj) ** 2 + (yi - yj) ** 2 >= (ri + rj) ** 2


def test_float_hole_packing_is_rejected():
    """A real evaluator-v2 output: the old float check accepts it, but two circles
    overlap by ~1e-17 in exact arithmetic."""
    data = json.loads((Path(__file__).parent / "data" / "float_hole_packing.json").read_text())
    circles = [tuple(c) for c in data["circles"]]
    assert _old_float_check(circles)
    rep = validate_packing(circles)
    assert not rep.valid
    assert any("overlap" in e for e in rep.errors)
    bad = [(i, j) for i in range(26) for j in range(i + 1, 26) if not _pair_ok_exact(circles[i], circles[j])]
    assert bad and all(f"circles {i} and {j} overlap" in rep.errors for i, j in bad)


def test_filtered_decision_equals_full_fraction_decision():
    """Near-tangent pairs: the float band + Fraction path must agree with Fraction everywhere."""
    rng = random.Random(0)
    disagreements = 0
    for _ in range(2000):
        xi, yi = rng.uniform(0.3, 0.7), rng.uniform(0.3, 0.7)
        ri, rj = rng.uniform(0.01, 0.2), rng.uniform(0.01, 0.2)
        ang = rng.uniform(0, 2 * math.pi)
        d = (ri + rj) * (1 + rng.choice([0.0, 1e-17, -1e-17, 1e-15, -1e-15, 1e-11, -1e-11]))
        xj, yj = xi + d * math.cos(ang), yi + d * math.sin(ang)
        a, b = (xi, yi, ri), (xj, yj, rj)
        if not all(0 <= v - r and v + r <= 1 for v, r in ((xi, ri), (yi, ri), (xj, rj), (yj, rj))):
            continue
        filler = [(0.01, 0.01, 0.0)] * 24
        got = validate_packing([a, b] + filler).valid
        want = _pair_ok_exact(a, b) and all(_pair_ok_exact(c, f) for c in (a, b) for f in filler[:1])
        disagreements += got != want
    assert disagreements == 0


def test_wall_containment_is_exact():
    # 0.9 + 0.1 rounds to exactly 1.0 in floats, but the exact sum of the two
    # binary numbers is 1 + 2^-55 > 1, so the circle pokes out of the square.
    assert 0.9 + 0.1 == 1.0 and Fraction(0.9) + Fraction(0.1) > 1
    circles = [(0.9, 0.5, 0.1)] + [(0.01, 0.01, 0.0)] * 25
    assert not validate_packing(circles).valid
