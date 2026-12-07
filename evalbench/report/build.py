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


PAIRS = [("evolutionary", "random"), ("cmaes", "evolutionary"), ("multistart_slsqp", "cmaes"),
         ("multistart_slsqp", "evolutionary"), ("basin_hopping", "multistart_slsqp")]
#: Fixed before the 20-seed study was run (see the exploration plan); not tuned to the results.
CIRCLE_TARGETS = (2.63, 2.635)  # n = 26 only
N_BOOT = 10_000


def bootstrap_mean_diff(a: np.ndarray, b: np.ndarray, n_boot: int = N_BOOT, seed: int = 0) -> tuple[float, float, float]:
    """Mean(a) - mean(b) and a 95% percentile bootstrap interval (each arm resampled on its own)."""
    rng = np.random.default_rng(seed)
    d = (a[rng.integers(0, len(a), (n_boot, len(a)))].mean(1)
         - b[rng.integers(0, len(b), (n_boot, len(b)))].mean(1))
    lo, hi = np.quantile(d, [0.025, 0.975])
    return float(a.mean() - b.mean()), float(lo), float(hi)


def targets_section(traces: list[dict], targets=CIRCLE_TARGETS) -> list[str]:
    algos = sorted({t["algorithm"] for t in traces})
    out = ["### Reaching fixed targets", "",
           "Targets fixed in advance: " + ", ".join(str(t) for t in targets) + ". For each arm: runs whose best "
           "reached the target, and among those the median evaluator call and median elapsed seconds at which "
           "it was first reached.", "",
           "| algorithm | " + " | ".join(f"reached {t} | median call | median s" for t in targets) + " |",
           "|---|" + "---:|---:|---:|" * len(targets)]
    for a in algos:
        ts = [t for t in traces if t["algorithm"] == a]
        cells = []
        for target in targets:
            hits = [(next(i for i, v in enumerate(t["scores"]) if v >= target), t) for t in ts if max(t["scores"]) >= target]
            if hits:
                calls = [i + 1 for i, _ in hits]
                secs = [t["elapsed"][i] for i, t in hits]
                cells += [f"{len(hits)}/{len(ts)}", f"{np.median(calls):g}", f"{np.median(secs):.1f}"]
            else:
                cells += [f"0/{len(ts)}", "-", "-"]
        out.append(f"| {a} | " + " | ".join(cells) + " |")
    return out


def equal_budget_section(summary: dict, nd: int = 6) -> list[str]:
    runs = summary["runs"]
    algos = sorted({r["algorithm"] for r in runs})
    seeds = sorted({r["seed"] for r in runs})
    budgets = {a: next(r["budget"] for r in runs if r["algorithm"] == a) for a in algos}
    best = {a: np.array([r["best_score"] for r in runs if r["algorithm"] == a]) for a in algos}
    wall = {a: np.array([r["wall_seconds"] for r in runs if r["algorithm"] == a]) for a in algos}
    if len(set(budgets.values())) == 1:
        out = [f"Budget: **{next(iter(budgets.values()))} evaluations per run**, same for every algorithm and seed.", ""]
    else:
        out = ["Budgets differ between arms: an SLSQP start costs one evaluator call plus many internal "
               "solver iterations, so evaluator calls are not comparable across arms. Compare the "
               "**seconds per run** column instead (measured; all runs of a problem ran in parallel).", ""]
    out += ["| algorithm | evaluator calls per run | mean seconds per run | seeds | mean best | std (ddof=1) | min | median | max |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for a in algos:
        b = best[a]
        std = _fmt(b.std(ddof=1), nd) if len(b) > 1 else "n/a"
        out.append(f"| {a} | {budgets[a]} | {wall[a].mean():.1f} | {len(b)} | {_fmt(b.mean(), nd)} | {std} | "
                   f"{_fmt(b.min(), nd)} | {_fmt(float(np.median(b)), nd)} | {_fmt(b.max(), nd)} |")
    out += ["", "Per seed (best score at the end of the budget):", "",
            "| seed | " + " | ".join(algos) + " |", "|---:|" + "---:|" * len(algos)]
    per_seed = {(r["algorithm"], r["seed"]): r["best_score"] for r in runs}
    for s_ in seeds:
        out.append(f"| {s_} | " + " | ".join(_fmt(per_seed[(a, s_)], nd) for a in algos) + " |")
    if len(seeds) > 1:
        out.append("")
        for a1, a2 in PAIRS:
            if a1 in algos and a2 in algos:
                u = mannwhitneyu(best[a1], best[a2], alternative="two-sided")
                wins = sum(per_seed[(a1, s_)] > per_seed[(a2, s_)] for s_ in seeds)
                diff, lo, hi = bootstrap_mean_diff(best[a1], best[a2])
                out.append(f"- {a1} beat {a2} on **{wins} of {len(seeds)}** seeds; Mann-Whitney U (two-sided) = "
                           f"{u.statistic:.1f}, p = {u.pvalue:.4g}; mean difference {diff:+.{nd}f}, "
                           f"95% bootstrap interval [{lo:+.{nd}f}, {hi:+.{nd}f}].")
        few = len(seeds) < 10
        out += ["", f"With {len(seeds)} seeds per arm"
                + (" the test has low power: even" if few else ", even")
                + f" when every run of one arm beats every run of the other, the exact two-sided p-value "
                f"cannot go below {2 / comb(2 * len(seeds), len(seeds)):.4g}. Bootstrap intervals: percentile "
                f"method, {N_BOOT} resamples of each arm's seeds, numpy seed 0"
                + ("; with few seeds they are rough too." if few else ".")]
    if summary.get("wall_seconds") is not None:
        hits = sum(r["cache_hits"] for r in runs)
        out += ["", f"Wall time for this problem: {summary['wall_seconds']:.1f} s (all jobs, in parallel). Cache hits: {hits}."
                + (" A cache hit costs almost no time, so the seconds columns understate the cost of an uncached run."
                   if hits else "")]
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
    plots.convergence_time(traces, f"Circle packing n={n}: best sum of radii vs time", "sum of radii",
                           figs / "circle_packing_convergence_time.png")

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
             "Candidate = n centres; radii are the LP optimum for those centres, shrunk by the "
             "smallest margin (0 to 1e-6) that an independent stdlib validator accepts; the validator decides "
             "every constraint exactly (rational arithmetic, zero tolerance). Arms: random search, "
             "evolutionary search, CMA-ES (if configured), multistart SLSQP (random start, then a gradient-based local "
             "optimiser moves centres and radii together; only its centres are kept and scored by "
             "the same evaluator), and basin hopping (keep the best 3 SLSQP layouts, jitter one, re-run SLSQP, keep "
             "it if it scores higher; same budget unit as multistart SLSQP).", ""]
    lines += equal_budget_section(summary)
    lines += ["", f"![convergence]({_rel(figs / 'circle_packing_convergence.png', report_dir)})", "",
              "Line = median best-so-far across seeds; band = min to max across seeds. Log x axis.", "",
              f"![convergence vs time]({_rel(figs / 'circle_packing_convergence_time.png', report_dir)})", "",
              "Same runs against elapsed seconds (measured, so not exactly reproducible; one line per run).", ""]
    if n == 26:  # the targets were fixed for n = 26 only
        lines += targets_section(traces)
    lines += ["",
              "### Best packing found", "",
              f"- Sum of radii: **{rep.sum_radii:.6f}** ({best['algorithm']}, seed {best['seed']}, "
              f"budget {best['budget']} evaluations)",
              f"- Re-checked here by the independent validator: **{'valid' if rep.valid else 'INVALID'}**",
              f"- Circles: `{_rel(pdir / 'best_packing.json', report_dir)}`", "",
              f"![best packing]({_rel(figs / 'circle_packing_best.png', report_dir)})", "",
              "This is not compared against published records here; no record claim is made."]
    return lines


def _mean_std(vals: list[float]) -> str:
    a = np.array(vals, dtype=float)
    return f"{a.mean():.4f} +/- {a.std(ddof=1):.4f}" if len(a) > 1 else f"{a.mean():.4f}"


def _confusion_md(m: dict) -> list[str]:
    cls = list(m)
    out = ["| true (rows) / predicted (columns) | " + " | ".join(cls) + " |", "|---|" + "---:|" * len(cls)]
    out += [f"| {t} | " + " | ".join(str(m[t][p]) for p in cls) + " |" for t in cls]
    return out


def ns3_section(pdir: Path, report_dir: Path) -> list[str]:
    summary = read_json(pdir / "summary.json")
    traces = read_jsonl(pdir / "traces.jsonl")
    ex = summary["extras"]
    figs = report_dir / "figures"
    fig = figs / f"{pdir.name}_convergence.png"
    plots.convergence(traces, f"ns3-agentic detector: best macro-F1 on {ex.get('train_split', 'train')} so far",
                      "macro-F1 (searched split)", fig)
    base = ex["baseline"]
    algos = sorted({r["algorithm"] for r in ex["runs"]})
    trained_on = ex.get("train_split", "train")
    split_names = {
        "train": "generated, fixed baseline",
        "train_stress": "generated, stressed",
        "test_generated": "held-out generated, fixed baseline",
        "test_repo": "held-out: repo's 4 scenarios x 5 noise seeds",
        "test_stress": "held-out generated, stressed",
        "test_repo_stress": "held-out: repo's 4 scenarios, stressed",
    }
    splits = [(sp, split_names[sp] + (" (**searched on**)" if sp == trained_on else ""))
              for sp in split_names if sp in base]
    commit = ex.get("ns3_agentic_commit") or "unknown"
    title = ("## ns3-agentic detector threshold tuning" if trained_on == "train"
             else f"## ns3-agentic detector threshold tuning, trained on `{trained_on}`")
    lines = [title, "",
             f"Evaluator: the unmodified detector (`Observer` + `Diagnoser`) from "
             f"[Praso28/ns3-agentic](https://github.com/Praso28/ns3-agentic) at commit `{commit[:7]}`, "
             "fed by its seeded **simulation engine** (not real ns-3), open loop (no actions). "
             "Score = per-step macro-F1 over NONE/F1/F2/F3 against labels from the scenario files. "
             f"The search sees only the `{trained_on}` split. Baseline = the repo's default `Thresholds`, which is "
             "also the first candidate of every run. *Stressed* splits (evalbench's own perturbation of the "
             "simulator output, see `stress.py`) give every episode a different healthy baseline "
             "(latency, throughput, jitter and loss scaled by random factors), a slow non-fault drift, "
             "and in some scenarios overlapping F2 + F3 faults.", ""]
    lines += equal_budget_section(summary, nd=4)
    lines += ["", f"![convergence]({_rel(fig, report_dir)})", "",
              "### Default vs tuned, every split", "",
              f"Tuned = each run's best candidate on `{trained_on}`, scored once on the other splits, which the search never saw. "
              "Mean +/- std (ddof=1) across seeds.", "",
              "| split | steps | default macro-F1 | " + " | ".join(f"{a} tuned" for a in algos) + " |",
              "|---|---:|---:|" + "---:|" * len(algos)]
    for sp, label in splits:
        row = [_mean_std([r[sp]["macro_f1"] for r in ex["runs"] if r["algorithm"] == a]) for a in algos]
        lines.append(f"| {label} | {base[sp]['steps']} | {base[sp]['macro_f1']:.4f} | " + " | ".join(row) + " |")
    for sp, what in (("test_repo", "the repo's scenarios"), ("test_repo_stress", "the repo's scenarios, stressed")):
        if sp not in base:
            continue
        lines += ["", f"Per-class F1 on {what} (held out). The repo's README notes that link degradation (F3) "
                  "is often diagnosed as congestion (F2).", "",
                  "| class | default | " + " | ".join(f"{a} tuned" for a in algos) + " |",
                  "|---|---:|" + "---:|" * len(algos)]
        for c in ("NONE", "F1", "F2", "F3"):
            row = [_mean_std([r[sp]["per_class"][c]["f1"] for r in ex["runs"] if r["algorithm"] == a]) for a in algos]
            lines.append(f"| {c} | {base[sp]['per_class'][c]['f1']:.4f} | " + " | ".join(row) + " |")
        lines += ["", f"False-alarm rate (share of fault-free steps flagged as a fault) on {what}:", "",
                  f"- default: {base[sp]['false_alarm_rate']:.4f}"]
        for a in algos:
            lines.append(f"- {a} tuned: " + _mean_std([r[sp]["false_alarm_rate"] for r in ex["runs"] if r["algorithm"] == a]))
    best = max(ex["runs"], key=lambda r: r[trained_on]["macro_f1"])
    lines += ["", f"### Best run on the searched split ({best['algorithm']}, seed {best['seed']})", "",
              "macro-F1: " + "; ".join(f"{split_names[sp]} {best[sp]['macro_f1']:.4f}" for sp, _ in splits) + ".", "",
              "| threshold | default | tuned | search range |", "|---|---:|---:|---|"]
    for p in ex["params"]:
        n = p["name"]
        lines.append(f"| `{n}` | {base['thresholds'][n]:.4g} | {best['thresholds'][n]:.4g} | [{p['lower']:g}, {p['upper']:g}] |")
    lines += ["", "Confusion matrix on the repo's scenarios, default thresholds:", ""] + _confusion_md(base["test_repo"]["confusion"])
    lines += ["", "Same, best-on-train tuned thresholds:", ""] + _confusion_md(best["test_repo"]["confusion"])
    cl = ex.get("closed_loop")
    if cl:
        t = cl["tuned_from"]
        lines += ["", "### Closed loop: the repo's full detect -> act -> verify pipeline", "",
                  f"`run.py:run_system` on the repo's 4 scenarios (simulation engine, its fixed noise seed 7, "
                  f"Ollama off), default thresholds vs the best-on-train thresholds ({t['algorithm']}, seed {t['seed']}). "
                  "Counts are the repo's own summary fields; each verification (including retries) is one "
                  "`incidents` entry, ending `resolved` or `escalated`. One noise seed per scenario, so this is "
                  "a spot check, not a statistic.", "",
                  "| scenario | injected faults | default: entries / resolved / escalated (diagnosed) "
                  "| tuned: entries / resolved / escalated (diagnosed) |", "|---|---|---|---|"]

        def cell(d):
            fc = ", ".join(f"{k}x{v}" for k, v in d["fault_counts"].items() if v) or "none"
            return f"{d['incidents']} / {d['resolved']} / {d['escalated']} ({fc})"

        for name, row in cl["scenarios"].items():
            lines.append(f"| {name} | {', '.join(row['injected_faults'])} | {cell(row['default'])} | {cell(row['tuned'])} |")
    return lines


SECTIONS = {"circle_packing": circle_packing_section, "ns3_detector": ns3_section,
            "ns3_detector_robust": ns3_section}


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
