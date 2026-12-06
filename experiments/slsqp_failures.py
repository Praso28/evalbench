"""How often does one SLSQP refinement report failure, and does a different start help?

    python experiments/slsqp_failures.py

40 uniform random starts (rng seed 123). For each, SLSQP is run exactly as in
local_search.slsqp_refine, except that the starting radii are the LP radii times
`scale`. A failure (res.success False, or collapsed centres) makes slsqp_refine
fall back to the start, so that refinement is wasted. The failure flag is a
discrete branch, so a last-bit difference between platforms can flip it.
"""

import inspect
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import evalbench.problems.circle_packing.local_search as ls  # noqa: E402
from evalbench.problems.circle_packing.problem import CirclePacking  # noqa: E402


def variant(scale: float):
    src = inspect.getsource(ls.slsqp_refine)
    src = src.replace("r0, _ = lp_radii(centres)", f"r0, _ = lp_radii(centres)\n    r0 = r0 * {scale}")
    src = src.replace("def slsqp_refine", "def refine")
    src = src.replace("res = minimize(", "res = _cap['res'] = minimize(")
    ns = dict(vars(ls))
    ns["_cap"] = {}
    exec(src, ns)
    return ns["refine"], ns["_cap"]


def main():
    ev = CirclePacking()
    print("| starting radii | fallbacks / 40 | SLSQP status of failures | mean score | median | max |")
    print("|---|---:|---|---:|---:|---:|")
    for scale in (1.0, 0.9, 0.5, 0.0):
        refine, cap = variant(scale)
        rng = np.random.default_rng(123)
        scores, fails, statuses = [], 0, Counter()
        for _ in range(40):
            out, ok = refine(rng.random(52).reshape(26, 2))
            if not ok:
                fails += 1
                statuses[int(cap["res"].status) if not cap["res"].success else "collapsed"] += 1
            scores.append(ev.evaluate(out.ravel()).score)
        s = np.array(scores)
        st = ", ".join(f"{k}: {v}" for k, v in sorted(statuses.items(), key=str))
        print(f"| LP radii x {scale} | {fails} | {st} | {s.mean():.4f} | {np.median(s):.4f} | {s.max():.6f} |")
    print("\nSLSQP status 4 = 'Inequality constraints incompatible' (scipy).")


if __name__ == "__main__":
    main()
