"""Independent validity checker for circle packings in the unit square.

Pure standard library on purpose: it shares no code with the evaluator (which
uses numpy/scipy), so a bug in the evaluator cannot hide behind the same bug here.

The check is EXACT. Every (x, y, r) float is treated as the exact binary number it
is, and each constraint is decided in rational arithmetic, with no tolerance:

    containment   x - r >= 0,  y - r >= 0,  x + r <= 1,  y + r <= 1,  r >= 0
    no overlap    (xi - xj)^2 + (yi - yj)^2 >= (ri + rj)^2

Why not plain float comparisons? Version 1 of this file compared
math.hypot(dx, dy) < ri + rj in floats. Rounding in hypot and in ri + rj can hide
an overlap of ~1e-17: in a sweep of 60 evaluator outputs, 5 packings passed that
float check but overlap in exact arithmetic (see tests/test_circle_validator.py
for one of them, and experiments/VALIDATOR_HOLE.md for the sweep).

Speed: deciding everything with fractions.Fraction is slow, so each constraint is
first evaluated in floats. Once containment holds, all values are in [0, 1] and
every float slack below (dx^2 + dy^2 - (ri + rj)^2, or 1 - x - r) carries an
absolute rounding error far below 1e-12 (a handful of operations, each with
relative error <= 2^-53 on magnitudes <= 4). So a float slack > FLOAT_BAND
proves the constraint holds and a float slack < -FLOAT_BAND proves it fails; only
constraints with |float slack| <= FLOAT_BAND are decided with Fraction.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from fractions import Fraction

#: Float slacks within +/- this band are re-decided exactly (rounding error is < 1e-12).
FLOAT_BAND = 1e-9


@dataclass
class ValidationReport:
    valid: bool
    sum_radii: float
    errors: list[str] = field(default_factory=list)
    #: how many constraints were close enough to tight that they were decided with Fraction
    exact_checks: int = 0


def _wall_ok(x: float, r: float, counter: list[int]) -> bool:
    """Exact test of x - r >= 0 and x + r <= 1 for finite floats."""
    if x < r:  # float comparison is exact, and so is x - r < 0 <=> x < r
        return False
    slack = 1.0 - x - r
    if slack > FLOAT_BAND:
        return True
    if slack < -FLOAT_BAND:
        return False
    counter[0] += 1
    return Fraction(x) + Fraction(r) <= 1


def validate_packing(circles, n_expected: int = 26) -> ValidationReport:
    """circles: sequence of (x, y, r). Valid iff every circle lies inside [0,1]^2,
    no two circles overlap (distance >= r_i + r_j, decided exactly), all radii are
    >= 0 and finite, and there are exactly n_expected circles."""
    errors: list[str] = []
    counter = [0]
    circles = [tuple(float(v) for v in c) for c in circles]
    if len(circles) != n_expected:
        errors.append(f"expected {n_expected} circles, got {len(circles)}")
    for i, c in enumerate(circles):
        if len(c) != 3:
            errors.append(f"circle {i}: expected (x, y, r), got {len(c)} values")
            continue
        x, y, r = c
        if not all(math.isfinite(v) for v in c):
            errors.append(f"circle {i}: non-finite value {c}")
            continue
        if r < 0:
            errors.append(f"circle {i}: negative radius {r}")
        elif not (_wall_ok(x, r, counter) and _wall_ok(y, r, counter)):
            errors.append(f"circle {i}: outside the unit square (x={x}, y={y}, r={r})")
    if errors:
        return ValidationReport(False, float("nan"), errors, counter[0])
    exact: dict[int, tuple[Fraction, Fraction, Fraction]] = {}

    def frac(k: int):
        if k not in exact:
            exact[k] = tuple(Fraction(v) for v in circles[k])
        return exact[k]

    for i in range(len(circles)):
        xi, yi, ri = circles[i]
        for j in range(i + 1, len(circles)):
            xj, yj, rj = circles[j]
            dx, dy, s = xi - xj, yi - yj, ri + rj
            slack = dx * dx + dy * dy - s * s
            if slack > FLOAT_BAND:
                continue
            if slack >= -FLOAT_BAND:
                counter[0] += 1
                (fxi, fyi, fri), (fxj, fyj, frj) = frac(i), frac(j)
                ex, ey, es = fxi - fxj, fyi - fyj, fri + frj
                if ex * ex + ey * ey >= es * es:
                    continue
            errors.append(f"circles {i} and {j} overlap")
    total = math.fsum(c[2] for c in circles)
    return ValidationReport(not errors, total if not errors else float("nan"), errors, counter[0])
