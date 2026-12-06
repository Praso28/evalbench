"""Drift check: compare two run directories.

For every (problem, algorithm, seed) present in both runs, checks whether the
full score traces are identical (exact replay) and how far the final best scores
differ. Verdict is "no drift" when every trace is identical, or every best-score
difference is within `tol`; anything missing or different beyond `tol` is DRIFT.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from evalbench.core.store import read_jsonl


def _traces(run_dir: Path) -> dict[str, dict[tuple[str, int], dict]]:
    out = {}
    for f in sorted(Path(run_dir).glob("*/traces.jsonl")):
        out[f.parent.name] = {(t["algorithm"], t["seed"]): t for t in read_jsonl(f)}
    return out


def compare_runs(run_a: str | Path, run_b: str | Path, tol: float = 0.0) -> dict[str, Any]:
    ta, tb = _traces(Path(run_a)), _traces(Path(run_b))
    problems: dict[str, Any] = {}
    drift = False
    for p in sorted(set(ta) | set(tb)):
        if p not in ta or p not in tb:
            problems[p] = {"compared": 0, "identical_traces": 0, "max_abs_best_diff": float("inf"),
                           "note": f"only in {'A' if p in ta else 'B'}"}
            drift = True
            continue
        keys = sorted(set(ta[p]) | set(tb[p]))
        missing = [list(k) for k in keys if k not in ta[p] or k not in tb[p]]
        common = [k for k in keys if k in ta[p] and k in tb[p]]
        identical = sum(ta[p][k]["scores"] == tb[p][k]["scores"] for k in common)
        diffs = [abs(max(ta[p][k]["scores"]) - max(tb[p][k]["scores"])) for k in common]
        max_diff = max(diffs) if diffs else float("inf")
        problems[p] = {"compared": len(common), "identical_traces": identical,
                       "max_abs_best_diff": max_diff, "missing": missing}
        if missing or (identical < len(common) and max_diff > tol) or not common:
            drift = True
    return {"run_a": Path(run_a).as_posix(), "run_b": Path(run_b).as_posix(), "tol": tol,
            "verdict": "DRIFT" if drift else "no drift", "problems": problems}
