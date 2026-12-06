"""Independent validity checker for circle packings in the unit square.

Pure standard library on purpose: it shares no code with the evaluator (which
uses numpy/scipy), so a bug in the evaluator cannot hide behind the same bug here.
Checks are exact float comparisons with zero tolerance.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass
class ValidationReport:
    valid: bool
    sum_radii: float
    errors: list[str] = field(default_factory=list)


def validate_packing(circles, n_expected: int = 26) -> ValidationReport:
    """circles: sequence of (x, y, r). Valid iff every circle lies inside [0,1]^2,
    no two circles overlap (distance >= r_i + r_j), all radii are >= 0 and finite,
    and there are exactly n_expected circles."""
    errors: list[str] = []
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
        if x - r < 0 or x + r > 1 or y - r < 0 or y + r > 1:
            errors.append(f"circle {i}: outside the unit square (x={x}, y={y}, r={r})")
    if errors:
        return ValidationReport(False, float("nan"), errors)
    for i in range(len(circles)):
        xi, yi, ri = circles[i]
        for j in range(i + 1, len(circles)):
            xj, yj, rj = circles[j]
            if math.hypot(xi - xj, yi - yj) < ri + rj:
                errors.append(f"circles {i} and {j} overlap")
    total = math.fsum(c[2] for c in circles)
    return ValidationReport(not errors, total if not errors else float("nan"), errors)
