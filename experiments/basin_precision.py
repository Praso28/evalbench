"""The exact local optimum of a packing's basin, to 50 digits (stdlib decimal only).

    python experiments/basin_precision.py <best_packing.json | run dir> [...]

A search returns a float packing that is close to, but not exactly at, a local
optimum. Here:

1. Active constraints = walls and pairs whose float slack is below 1e-9.
2. If there are as many active constraints as unknowns (3n), the local optimum
   is the solution of those equalities; it is found by Newton's method in
   50-digit decimal arithmetic. With more constraints than unknowns, Gauss-Newton
   is used; with fewer, the basin is not determined by contacts alone and the
   script says so.
3. KKT check: multipliers lambda solving J^T lambda = -grad(sum r). All lambda > 0
   with a nonsingular square J means a strict local maximum (every feasible
   direction lowers the sum).
4. Certification: the solution is rounded to floats, radii are shrunk by a few
   ulps until the exact validator accepts, and that certified float sum is printed.

The input is a best_packing.json from a report, or a run directory (the best run
of its circle_packing/summary.json is rebuilt with the evaluator).
"""

from __future__ import annotations

import json
import math
import sys
from decimal import Decimal, getcontext
from pathlib import Path

getcontext().prec = 60
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ACTIVE_TOL = 1e-9
D0, D1, D2 = Decimal(0), Decimal(1), Decimal(2)


def load_circles(arg: str) -> tuple[list[tuple[float, float, float]], str]:
    p = Path(arg)
    if p.is_dir():
        import numpy as np

        from evalbench.problems.circle_packing.problem import CirclePacking

        summary = json.loads((p / "circle_packing" / "summary.json").read_text())
        best = max(summary["runs"], key=lambda r: r["best_score"])
        n = summary["config"].get("n", 26)
        circ = CirclePacking(n).circles(np.array(best["best_x"])).tolist()
        return [tuple(c) for c in circ], f"{p} ({best['algorithm']}, seed {best['seed']})"
    d = json.loads(p.read_text())
    return [(c["x"], c["y"], c["r"]) for c in d["circles"]], str(p)


def active_set(c):
    n = len(c)
    walls, pairs = [], []
    for i, (x, y, r) in enumerate(c):
        for kind, s in (("x-", x - r), ("x+", 1 - x - r), ("y-", y - r), ("y+", 1 - y - r)):
            if s < ACTIVE_TOL:
                walls.append((i, kind))
    for i in range(n):
        for j in range(i + 1, n):
            gap = math.hypot(c[i][0] - c[j][0], c[i][1] - c[j][1]) - c[i][2] - c[j][2]
            if gap < ACTIVE_TOL:
                pairs.append((i, j))
    return walls, pairs


def residual_and_jacobian(z, n, walls, pairs):
    """Constraints in g >= 0 form, all active (g = 0 at the optimum). z = (x0..xn-1, y0.., r0..)."""
    X, Y, R = 0, n, 2 * n
    g, rows = [], []
    for i, kind in walls:
        row = {}
        if kind == "x-":
            g.append(z[X + i] - z[R + i]); row = {X + i: D1, R + i: -D1}
        elif kind == "x+":
            g.append(D1 - z[X + i] - z[R + i]); row = {X + i: -D1, R + i: -D1}
        elif kind == "y-":
            g.append(z[Y + i] - z[R + i]); row = {Y + i: D1, R + i: -D1}
        else:
            g.append(D1 - z[Y + i] - z[R + i]); row = {Y + i: -D1, R + i: -D1}
        rows.append(row)
    for i, j in pairs:
        dx, dy, s = z[X + i] - z[X + j], z[Y + i] - z[Y + j], z[R + i] + z[R + j]
        g.append(dx * dx + dy * dy - s * s)
        rows.append({X + i: D2 * dx, X + j: -D2 * dx, Y + i: D2 * dy, Y + j: -D2 * dy,
                     R + i: -D2 * s, R + j: -D2 * s})
    return g, rows


def dense(rows, ncols):
    return [[row.get(k, D0) for k in range(ncols)] for row in rows]


def solve(a, b):
    """Gaussian elimination with partial pivoting (square a). Returns x, or None if singular."""
    n = len(a)
    m = [row[:] + [bv] for row, bv in zip(a, b)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < Decimal("1e-40"):
            return None
        m[col], m[piv] = m[piv], m[col]
        p = m[col][col]
        for r in range(col + 1, n):
            f = m[r][col] / p
            if f:
                mr, mc = m[r], m[col]
                for k in range(col, n + 1):
                    mr[k] -= f * mc[k]
    x = [D0] * n
    for r in range(n - 1, -1, -1):
        s = m[r][n] - sum(m[r][k] * x[k] for k in range(r + 1, n))
        x[r] = s / m[r][r]
    return x


def transpose(a):
    return [list(col) for col in zip(*a)]


def matmul_t(a):  # a^T a
    at = transpose(a)
    return [[sum(p * q for p, q in zip(ri, rj)) for rj in at] for ri in at]


def analyse(circles):
    n = len(circles)
    walls, pairs = active_set(circles)
    m, nv = len(walls) + len(pairs), 3 * n
    out = {"n": n, "active_walls": len(walls), "active_pairs": len(pairs), "unknowns": nv}
    if m < nv:
        out["status"] = f"under-determined: {m} active constraints for {nv} unknowns (not rigid; skipped)"
        return out
    z = [Decimal(v) for v in [c[0] for c in circles] + [c[1] for c in circles] + [c[2] for c in circles]]
    z_float = z[:]
    for it in range(30):
        g, rows = residual_and_jacobian(z, n, walls, pairs)
        res = max(abs(v) for v in g)
        if res < Decimal("1e-55"):
            break
        jac = dense(rows, nv)
        if m == nv:
            step = solve(jac, [-v for v in g])
        else:  # Gauss-Newton on the normal equations
            jt = transpose(jac)
            step = solve(matmul_t(jac), [-sum(a * b for a, b in zip(col, g)) for col in jt])
        if step is None:
            out["status"] = "singular Jacobian (degenerate contact graph)"
            return out
        z = [a + b for a, b in zip(z, step)]
    g, rows = residual_and_jacobian(z, n, walls, pairs)
    out["newton_iterations"] = it
    out["max_residual"] = f"{max(abs(v) for v in g):.3e}"
    out["max_move_from_float"] = f"{max(abs(a - b) for a, b in zip(z, z_float)):.3e}"
    total = sum(z[2 * n:])
    out["sum_radii_50_digits"] = f"{total:.50f}"
    out["min_radius"] = f"{min(z[2 * n:]):.6e}"
    # KKT: J^T lambda = -grad f, grad f = (0, 0, 1 for each r)  [maximise sum r]
    jac = dense(rows, nv)
    neg_grad = [D0] * (2 * n) + [-D1] * n
    jt = transpose(jac)
    if m == nv:
        lam = solve(jt, neg_grad)
    else:  # minimum-norm multipliers: lambda = J mu with (J^T J) mu = -grad f
        mu = solve(matmul_t(jac), neg_grad)
        lam = None if mu is None else [sum(a * b for a, b in zip(row, mu)) for row in jac]
    if lam is None:
        out["kkt"] = "could not solve for multipliers"
    else:
        lmin = min(lam)
        out["min_multiplier"] = f"{lmin:.6e}"
        out["kkt"] = ("all multipliers > 0: strict local maximum" if lmin > 0
                      else "some multiplier <= 0: NOT a strict local maximum of this contact set")
    out["certified"] = certify(z, n)
    out["solution"] = z
    return out


def certify(z, n):
    from fractions import Fraction

    from evalbench.problems.circle_packing.validator import validate_packing

    xs = [float(v) for v in z[:n]]
    ys = [float(v) for v in z[n:2 * n]]
    rs = [float(v) for v in z[2 * n:]]
    for k in range(0, 200):
        rk = rs[:]
        for _ in range(k):
            rk = [max(math.nextafter(r, 0.0), 0.0) for r in rk]
        rep = validate_packing(list(zip(xs, ys, rk)), n_expected=n)
        if rep.valid:
            exact_sum = sum(Fraction(r) for r in rk)
            return {"ulps_shrunk": k, "float_sum_fsum": repr(rep.sum_radii),
                    "exact_sum_of_float_radii": f"{Decimal(exact_sum.numerator) / Decimal(exact_sum.denominator):.30f}",
                    "gap_to_basin_optimum": f"{sum(z[2 * n:]) - Decimal(exact_sum.numerator) / Decimal(exact_sum.denominator):.3e}"}
    return {"status": "no certified float version within 200 ulps"}


def main():
    for arg in sys.argv[1:]:
        circles, label = load_circles(arg)
        res = analyse(circles)
        res.pop("solution", None)
        print(f"\n### {label}\n")
        print(f"- input float sum of radii (fsum): {math.fsum(c[2] for c in circles)!r}")
        for k, v in res.items():
            print(f"- {k}: {v}")


if __name__ == "__main__":
    main()
