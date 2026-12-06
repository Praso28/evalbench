"""Build a Markdown report from a run directory. Every number in the report is
computed here from the files the runner wrote; nothing is typed by hand."""

from __future__ import annotations

import os
from math import comb
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import mannwhitneyu

from evalbench.core.store import read_json, read_jsonl, write_json
from evalbench.report import plots


def _fmt(v: float, nd: int = 6) -> str:
    return f"{v:.{nd}f}"


def _rel(path: Path, start: Path) -> str:
    return Path(os.path.relpath(path, start)).as_posix()


def equal_budget_section(summary: dict, nd: int = 6) -> list[str]:
    runs = summary["runs"]
    algos = sorted({r["algorithm"] for r in runs})
    budget = runs[0]["budget"]
    best = {a: np.array([r["best_score"] for r in runs if r["algorithm"] == a]) for a in algos}
    seeds = sorted({r["seed"] for r in runs})
    out = [f"Budget: **{budget} evaluations per run**, same for every algorithm and seed.", "",
           "| algorithm | seeds | mean best | std (ddof=1) | min | median | max |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    for a in algos:
        b = best[a]
        std = _fmt(b.std(ddof=1), nd) if len(b) > 1 else "n/a"
        out.append(f"| {a} | {len(b)} | {_fmt(b.mean(), nd)} | {std} | {_fmt(b.min(), nd)} | "
                   f"{_fmt(float(np.median(b)), nd)} | {_fmt(b.max(), nd)} |")
    out += ["", "Per seed (best score at the end of the budget):", "",
            "| seed | " + " | ".join(algos) + " |", "|---:|" + "---:|" * len(algos)]
    for s in seeds:
        row = [next(r["best_score"] for r in runs if r["algorithm"] == a and r["seed"] == s) for a in algos]
        out.append(f"| {s} | " + " | ".join(_fmt(v, nd) for v in row) + " |")
    if set(algos) == {"random", "evolutionary"} and len(seeds) > 1:
        u = mannwhitneyu(best["evolutionary"], best["random"], alternative="two-sided")
        wins = int(sum(e > r for e, r in zip(
            [next(x["best_score"] for x in runs if x["algorithm"] == "evolutionary" and x["seed"] == s) for s in seeds],
            [next(x["best_score"] for x in runs if x["algorithm"] == "random" and x["seed"] == s) for s in seeds])))
        out += ["", f"Evolutionary beat random on **{wins} of {len(seeds)}** seeds. "
                f"Mann-Whitney U (two-sided) = {u.statistic:.1f}, p = {u.pvalue:.4g}. "
                f"With {len(seeds)} seeds per arm the test has low power: even when every run of one arm "
                f"beats every run of the other, the exact two-sided p-value cannot go below "
                f"{2 / comb(2 * len(seeds), len(seeds)):.4g}."]
    wall = summary.get("wall_seconds")
    if wall is not None:
        hits = sum(r["cache_hits"] for r in runs)
        out += ["", f"Wall time for this problem: {wall:.1f} s (all jobs, in parallel). Cache hits: {hits}."]
    return out


def circle_packing_section(pdir: Path, report_dir: Path) -> list[str]:
    from evalbench.problems.circle_packing.problem import CirclePacking
    from evalbench.problems.circle_packing.validator import validate_packing

    summary = read_json(pdir / "summary.json")
    traces = read_jsonl(pdir / "traces.jsonl")
    n = summary["config"].get("n", 26)
    figs = report_dir / "figures"
    plots.convergence(traces, f"Circle packing n={n}: best sum of radii so far", "sum of radii",
                      figs / "circle_packing_convergence.png")

    best = max(summary["runs"], key=lambda r: r["best_score"])
    circles = CirclePacking(n).circles(np.array(best["best_x"]))
    rep = validate_packing(circles.tolist(), n_expected=n)
    write_json(pdir / "best_packing.json", {
        "n": n, "sum_radii": rep.sum_radii, "valid": rep.valid, "algorithm": best["algorithm"],
        "seed": best["seed"], "budget": best["budget"],
        "circles": [{"x": x, "y": y, "r": r} for x, y, r in circles.tolist()],
    })
    plots.packing(circles, f"Best found: sum r = {rep.sum_radii:.6f} ({best['algorithm']}, seed {best['seed']})",
                  figs / "circle_packing_best.png")

    lines = [f"## Circle packing, n = {n}", "",
             "Maximise the sum of radii of n non-overlapping circles inside the unit square. "
             "Candidate = n centres; radii are the LP optimum for those centres, shrunk by 1e-6 "
             "and checked by an independent stdlib validator (zero tolerance).", ""]
    lines += equal_budget_section(summary)
    lines += ["", f"![convergence]({_rel(figs / 'circle_packing_convergence.png', report_dir)})", "",
              "Line = median best-so-far across seeds; band = min to max across seeds. Log x axis.", "",
              "### Best packing found", "",
              f"- Sum of radii: **{rep.sum_radii:.6f}** ({best['algorithm']}, seed {best['seed']}, "
              f"budget {best['budget']} evaluations)",
              f"- Re-checked here by the independent validator: **{'valid' if rep.valid else 'INVALID'}**",
              f"- Circles: `{_rel(pdir / 'best_packing.json', report_dir)}`", "",
              f"![best packing]({_rel(figs / 'circle_packing_best.png', report_dir)})", "",
              "This is not compared against published records here; no record claim is made."]
    return lines


SECTIONS = {"circle_packing": circle_packing_section}


def build_report(run_dir: str | Path, report_dir: str | Path) -> Path:
    run_dir, report_dir = Path(run_dir), Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    m = read_json(run_dir / "manifest.json")
    lines = ["# evalbench report", "",
             "Generated by `evalbench/report/build.py`; do not edit by hand. "
             "Every number below is computed from the files in "
             f"`{_rel(run_dir, report_dir)}`.", ""]
    for pname in m["config"]["problems"]:
        pdir = run_dir / pname
        if (pdir / "skipped.json").exists():
            reason = read_json(pdir / "skipped.json")["reason"]
            lines += [f"## {pname}", "", f"**Not run:** {reason}", ""]
        elif (pdir / "summary.json").exists() and pname in SECTIONS:
            lines += SECTIONS[pname](pdir, report_dir) + [""]
    drift = run_dir / "drift.json"
    if drift.exists():
        lines += drift_section(read_json(drift)) + [""]
    lines += manifest_section(m)
    path = report_dir / "REPORT.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return path


def drift_section(d: dict[str, Any]) -> list[str]:
    lines = ["## Reproducibility (drift check)", "",
             f"Compared `{d['run_a']}` with `{d['run_b']}`: **{d['verdict']}**.", ""]
    for p, info in d["problems"].items():
        lines.append(f"- {p}: {info['identical_traces']} of {info['compared']} (algorithm, seed) traces "
                     f"identical; max |best-score difference| = {info['max_abs_best_diff']:.3g}")
    return lines


def manifest_section(m: dict[str, Any]) -> list[str]:
    commit = m.get("git_commit") or "unknown"
    dirty = " (with uncommitted changes)" if m.get("git_dirty") else ""
    pk = ", ".join(f"{k} {v}" for k, v in m["packages"].items())
    return ["## How this was produced", "",
            f"- Command: `{m['command']}`",
            f"- Code: commit `{commit}`{dirty}",
            f"- Started (UTC): {m['started_utc']}; total wall time {m['wall_seconds']:.1f} s "
            f"with {m['workers']} worker processes on {m['cpu_count']} logical CPUs",
            f"- Python {m['python']}; {pk}",
            f"- Platform: {m['platform']}",
            f"- Evaluation cache: `{m['cache_dir']}`" if m.get("cache_dir") else "- Evaluation cache: off"]
