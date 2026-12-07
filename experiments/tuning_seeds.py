"""Were the tuning seeds lucky? Basin hopping's success rate on tuning vs unseen seeds.

    python experiments/tuning_seeds.py results/tuning_check results/study results/bh_seeds

For every committed circle-packing run of basin hopping in the given run directories: did its
final best reach 2.635 (the better basin, 2.635983...) and 2.63? Seeds 100-102 are the tuning
seeds (TUNING_LOG run 4); every other seed was never used for tuning. Prints the counts, a
Clopper-Pearson 95% interval for the unseen-seed success rate, the probability of 3 of 3 at
that rate, and Fisher's exact test of tuning vs unseen seeds. Then: does success already show
after the 10 initial SLSQP starts (best score among the first 10 calls)?
"""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.stats import binomtest, fisher_exact, mannwhitneyu

TUNING = {100, 101, 102}
T_HI, T_LO, N_INIT = 2.635, 2.63, 10
T_BASIN = 2.63598  # the best basin seen, 2.6359830849...


def main():
    runs = {}
    for d in map(Path, sys.argv[1:]):
        p = d / "circle_packing"
        summ = {(r["algorithm"], r["seed"]): r for r in json.loads((p / "summary.json").read_text())["runs"]}
        for line in (p / "traces.jsonl").read_text().splitlines():
            t = json.loads(line)
            if t["algorithm"] != "basin_hopping":
                continue
            best = summ[("basin_hopping", t["seed"])]["best_score"]
            runs[t["seed"]] = {"src": d.name, "best": best, "first10": max(t["scores"][:N_INIT])}
    tun = [r for s, r in runs.items() if s in TUNING]
    new = [r for s, r in runs.items() if s not in TUNING]
    print("| seeds | runs | reached 2.63 | reached 2.635 | mean best | best after the 10 initial starts (mean) |")
    print("|---|---:|---:|---:|---:|---:|")
    for name, rs in (("tuning (100-102)", tun), ("unseen", new)):
        if rs:
            print(f"| {name} | {len(rs)} | {sum(r['best'] >= T_LO for r in rs)} | {sum(r['best'] >= T_HI for r in rs)} "
                  f"| {np.mean([r['best'] for r in rs]):.6f} | {np.mean([r['first10'] for r in rs]):.6f} |")
    by_src = {}
    for s, r in runs.items():
        if s not in TUNING:
            by_src.setdefault(r["src"], []).append(r["best"] >= T_HI)
    print("\nunseen seeds by run directory: " + ", ".join(f"{k}: {sum(v)}/{len(v)}" for k, v in by_src.items()))
    k, n = sum(r["best"] >= T_HI for r in new), len(new)
    ci = binomtest(k, n).proportion_ci(method="exact")
    p = k / n
    print(f"\nunseen-seed rate of reaching 2.635: {k}/{n} = {p:.4f}, Clopper-Pearson 95% [{ci.low:.4f}, {ci.high:.4f}]")
    print(f"P(3 of 3 tuning seeds) at that rate: {p ** 3:.3g}; at the interval's upper end: {ci.high ** 3:.3g}")
    kt = sum(r["best"] >= T_HI for r in tun)
    res = fisher_exact([[kt, len(tun) - kt], [k, n - k]])
    print(f"Fisher exact, tuning {kt}/{len(tun)} vs unseen {k}/{n}: two-sided p = {res.pvalue:.4g}")
    kb = sum(r["best"] >= T_BASIN for r in new)
    kbt = sum(r["best"] >= T_BASIN for r in tun)
    res = fisher_exact([[kbt, len(tun) - kbt], [kb, n - kb]])
    print(f"the 2.635983 basin itself (best >= {T_BASIN}): tuning {kbt}/{len(tun)}, unseen {kb}/{n}; "
          f"Fisher exact two-sided p = {res.pvalue:.4g}")
    common = Counter(round(r["best"], 6) for r in new).most_common(6)
    print("most common final bests, unseen seeds: " + ", ".join(f"{v:.6f} x{c}" for v, c in common))
    hit = [r["first10"] for r in new if r["best"] >= T_HI]
    miss = [r["first10"] for r in new if r["best"] < T_HI]
    if hit and miss:
        u = mannwhitneyu(hit, miss, alternative="two-sided")
        print(f"\nbest after 10 initial starts, unseen seeds: runs that reached 2.635 mean {np.mean(hit):.6f} "
              f"(n={len(hit)}), runs that did not {np.mean(miss):.6f} (n={len(miss)}); "
              f"Mann-Whitney U = {u.statistic:.1f}, p = {u.pvalue:.4g}")
    print("tuning seeds, best after 10 initial starts: " +
          ", ".join(f"{s}: {runs[s]['first10']:.6f}" for s in sorted(TUNING) if s in runs))


if __name__ == "__main__":
    main()
