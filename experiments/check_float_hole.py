"""How often did the old float validator accept packings that overlap exactly?

Takes 60 candidates (rng seed 7): even k = uniform random centres, odd k = the same
kind of start refined by SLSQP (tight packings, like the ones search produces).
For each, the LP radii shrunk by margin 0 (what evaluator v2 tried first) are
checked three ways: the old float check (math.hypot), the current validator, and
an all-Fraction reference.

    python experiments/check_float_hole.py
"""

import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evalbench.problems.circle_packing.local_search import slsqp_refine  # noqa: E402
from evalbench.problems.circle_packing.problem import lp_radii  # noqa: E402
from evalbench.problems.circle_packing.validator import validate_packing  # noqa: E402


def old_float_ok(c):
    for x, y, r in c:
        if not (r >= 0 and x - r >= 0 and x + r <= 1 and y - r >= 0 and y + r <= 1):
            return False
    return all(math.hypot(c[i][0] - c[j][0], c[i][1] - c[j][1]) >= c[i][2] + c[j][2]
               for i in range(len(c)) for j in range(i + 1, len(c)))


def all_fraction_ok(c):
    q = [tuple(Fraction(v) for v in t) for t in c]
    if not all(r >= 0 and x - r >= 0 and x + r <= 1 and y - r >= 0 and y + r <= 1 for x, y, r in q):
        return False
    return all((q[i][0] - q[j][0]) ** 2 + (q[i][1] - q[j][1]) ** 2 >= (q[i][2] + q[j][2]) ** 2
               for i in range(len(q)) for j in range(i + 1, len(q)))


def main():
    rng = np.random.default_rng(7)
    rows = {"random": [0, 0, 0, 0], "slsqp": [0, 0, 0, 0]}  # n, old ok, exact ok, old ok but exact not
    for k in range(60):
        x = rng.uniform(0, 1, 52)
        kind = "slsqp" if k % 2 else "random"
        if kind == "slsqp":
            x = slsqp_refine(x.reshape(26, 2))[0].ravel()
        cen = np.clip(x.reshape(26, 2), 0, 1)
        r, _ = lp_radii(cen)
        c = np.column_stack([cen, np.clip(r, 0, None)]).tolist()
        old, exact = old_float_ok(c), all_fraction_ok(c)
        assert validate_packing(c).valid == exact
        row = rows[kind]
        row[0] += 1
        row[1] += old
        row[2] += exact
        row[3] += old and not exact
    print("kind    n  old_float_ok  exact_ok  old_ok_but_overlaps")
    for kind, (n, o, e, b) in rows.items():
        print(f"{kind:7s} {n:2d}  {o:12d}  {e:8d}  {b:19d}")
    print("current validator agreed with the all-Fraction reference on all 60")


if __name__ == "__main__":
    main()
