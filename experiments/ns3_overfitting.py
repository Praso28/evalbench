"""Does more search on the training split make held-out scores worse?

    python experiments/ns3_overfitting.py <run dir> [--out reports/figures/ns3_overfitting.png]

For each ns3 problem in the run, every (algorithm, seed) search is replayed
with the shared disk cache (.cache), so the evaluator calls are cache hits and
the trajectory is the committed one (checked: the replayed scores must equal
the committed trace). Each time the best-on-train score improved, that
candidate is also scored on the held-out splits. The output shows held-out
macro-F1 of the best-so-far candidate as the search goes on.
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

HELD_OUT = {"train": ["test_generated", "test_repo"], "train_stress": ["test_stress", "test_repo_stress"]}


def job(args):
    problem, pcfg, algo, aparams, seed, trace = args
    from evalbench.core.cache import CachedEvaluator
    from evalbench.problems.registry import make_problem
    from evalbench.runner import ALGORITHMS
    from evalbench.search.base import run_search

    ev = make_problem(problem, pcfg)
    ce = CachedEvaluator(ev, ROOT / ".cache", tag=f"{algo}-seed{seed}")
    initial = [ev.baseline()] if pcfg.get("include_baseline") else []
    params = dict(aparams)
    loop_initial = initial
    if algo == "evolutionary" and initial:
        params["initial_population"], loop_initial = initial, []
    budget = pcfg.get("budgets", {}).get(algo, pcfg["budget"])
    res = run_search(ALGORITHMS[algo], algo, ce, budget=budget, seed=seed, initial=loop_initial, **params)
    if res.scores != trace:
        raise RuntimeError(f"replay of {problem} {algo} seed {seed} does not match the committed trace")
    held = HELD_OUT[ev.train_split]
    points = []
    for idx, x in res.improvements:
        row = {"call": idx + 1, "train": res.scores[idx]}
        for sp in held:
            row[sp] = ev.score_split(x, sp)["macro_f1"]
        points.append(row)
    return problem, algo, seed, budget, points


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--out", default=str(ROOT / "reports" / "figures" / "ns3_overfitting.png"))
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    run = Path(a.run_dir)
    manifest = json.loads((run / "manifest.json").read_text())
    jobs = []
    for problem, pcfg in manifest["config"]["problems"].items():
        if not problem.startswith("ns3_detector") or not (run / problem / "traces.jsonl").exists():
            continue
        traces = {(t["algorithm"], t["seed"]): t["scores"]
                  for t in map(json.loads, (run / problem / "traces.jsonl").read_text().splitlines())}
        for algo, aparams in pcfg["algorithms"].items():
            for seed in pcfg.get("seeds", manifest["config"]["seeds"]):
                jobs.append((problem, pcfg, algo, aparams, seed, traces[(algo, seed)]))
    with ProcessPoolExecutor(a.workers) as ex:
        results = list(ex.map(job, jobs))

    print(f"run: {run} (commit {manifest['git_commit'][:7]}); every replay matched its committed trace\n")
    for problem in sorted({r[0] for r in results}):
        rows = [r for r in results if r[0] == problem]
        held = [k for k in rows[0][4][0] if k not in ("call", "train")]
        print(f"### {problem}\n")
        print("Held-out macro-F1 of the best-on-train candidate: at the first improvement, at the "
              "best held-out point along the way, and at the end of the budget.\n")
        print("| algorithm | seed | improvements | final train | " +
              " | ".join(f"{h} first / peak / final" for h in held) + " | peak call / final call |")
        print("|---|---:|---:|---:|" + "---|" * len(held) + "---|")
        drops = {h: [] for h in held}
        for _, algo, seed, budget, pts in sorted(rows, key=lambda r: (r[1], r[2])):
            cells = []
            for h in held:
                vals = [p[h] for p in pts]
                k = int(np.argmax(vals))
                cells.append(f"{vals[0]:.4f} / {vals[k]:.4f} / {vals[-1]:.4f}")
                drops[h].append(vals[k] - vals[-1])
            kp = int(np.argmax([p[held[0]] for p in pts]))
            print(f"| {algo} | {seed} | {len(pts)} | {pts[-1]['train']:.4f} | " + " | ".join(cells) +
                  f" | {pts[kp]['call']} / {pts[-1]['call']} |")
        print()
        for h in held:
            d = np.array(drops[h])
            print(f"- {h}: final is below the run's own peak in {int((d > 0).sum())} of {len(d)} runs; "
                  f"mean drop {d.mean():.4f}, max drop {d.max():.4f}.")
        # train-improvement vs held-out change, over all consecutive improvements
        for h in held:
            dtr, dh = [], []
            for *_, pts in rows:
                for p0, p1 in zip(pts, pts[1:]):
                    dtr.append(p1["train"] - p0["train"])
                    dh.append(p1[h] - p0[h])
            dh = np.array(dh)
            print(f"- {h}: of {len(dh)} train improvements, held-out went up in {int((dh > 0).sum())}, "
                  f"down in {int((dh < 0).sum())}, unchanged in {int((dh == 0).sum())}.")
        print()
    plot(results, Path(a.out))
    print(f"figure: {Path(a.out).relative_to(ROOT).as_posix()}")


def plot(results, path: Path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    problems = sorted({r[0] for r in results})
    fig, axes = plt.subplots(1, len(problems), figsize=(6 * len(problems), 4), squeeze=False)
    for ax, problem in zip(axes[0], problems):
        rows = [r for r in results if r[0] == problem]
        held = [k for k in rows[0][4][0] if k not in ("call", "train")]
        colors = {"random": "tab:blue", "evolutionary": "tab:orange"}
        for _, algo, seed, budget, pts in rows:
            calls = [p["call"] for p in pts] + [budget]
            for h, ls in zip(held, ("-", ":")):
                vals = [p[h] for p in pts]
                ax.step(calls, vals + [vals[-1]], where="post", ls=ls, color=colors.get(algo, "gray"), alpha=0.5, lw=1)
        ax.set_xscale("log")
        ax.set_xlabel("evaluator calls (log)")
        ax.set_ylabel("held-out macro-F1 of best-on-train candidate")
        ax.set_title(f"{problem}: solid {held[0]}, dotted {held[1]}\nblue random, orange evolutionary", fontsize=9)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    main()
