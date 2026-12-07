"""Does a better training score mean a better held-out score? (ns3 runs, across seeds)

    python experiments/ns3_transfer.py results/study [problem]

Uses only the committed summary.json (each run's best-on-train thresholds, already scored on
every split by the runner). For each held-out split:
- evolutionary vs random: Mann-Whitney U (two-sided) and the mean difference with a percentile
  bootstrap 95% interval (10,000 resamples, numpy seed 0), as in the report;
- within each algorithm: Spearman rank correlation, across seeds, between the training score
  and the held-out score. A negative value means runs that fit training better transferred worse.
"""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import mannwhitneyu, spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evalbench.report.build import bootstrap_mean_diff  # noqa: E402


def main():
    run_dir = Path(sys.argv[1])
    problem = sys.argv[2] if len(sys.argv) > 2 else "ns3_detector_robust"
    s = json.loads((run_dir / problem / "summary.json").read_text())
    ex = s["extras"]
    train = ex["train_split"]
    splits = [k for k in ex["runs"][0] if k not in ("algorithm", "seed", "thresholds", train)]
    by = {}
    for r in ex["runs"]:
        by.setdefault(r["algorithm"], []).append(r)
    for a in by:
        by[a].sort(key=lambda r: r["seed"])
    n = len(by["evolutionary"])
    print(f"{run_dir / problem} (trained on {train}; {n} seeds per algorithm)\n")
    print("| split | evolutionary mean | random mean | MW U | p | mean diff [95% bootstrap] | "
          "Spearman train vs split, evolutionary | random |")
    print("|---|---:|---:|---:|---:|---|---:|---:|")
    for sp in [train] + splits:
        e = np.array([r[sp]["macro_f1"] for r in by["evolutionary"]])
        rd = np.array([r[sp]["macro_f1"] for r in by["random"]])
        u = mannwhitneyu(e, rd, alternative="two-sided")
        d, lo, hi = bootstrap_mean_diff(e, rd)
        cor = []
        for a in ("evolutionary", "random"):
            t = [r[train]["macro_f1"] for r in by[a]]
            h = [r[sp]["macro_f1"] for r in by[a]]
            cor.append("-" if sp == train else f"{spearmanr(t, h).statistic:+.3f} (p {spearmanr(t, h).pvalue:.3g})")
        print(f"| {sp} | {e.mean():.4f} | {rd.mean():.4f} | {u.statistic:.1f} | {u.pvalue:.4g} | "
              f"{d:+.4f} [{lo:+.4f}, {hi:+.4f}] | {cor[0]} | {cor[1]} |")


if __name__ == "__main__":
    main()
