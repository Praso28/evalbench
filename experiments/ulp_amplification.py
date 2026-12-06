"""Is "another platform" just "another seed"?

    python experiments/ulp_amplification.py [results/demo]

Windows and Linux give LP radii that differ in the last bits (experiments/CROSS_PLATFORM.md).
This simulates that locally: every LP radius is nudged by one ulp, up or down, with the
direction taken from a hash of the centres and a salt. Each circle-packing arm of
configs/demo.json is rerun on its seeds with no cache, for salts 1-3, and the final best
scores are compared with the committed run. If the differences are as large as the spread
across seeds, a platform change acts like a new seed: single runs are not portable, but
conclusions drawn from several seeds should be.
"""

import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SALTS = (1, 2, 3)


def _install_nudge(salt: int) -> None:
    import evalbench.problems.circle_packing.local_search as ls
    import evalbench.problems.circle_packing.problem as pr

    orig = getattr(pr, "_orig_lp_radii", pr.lp_radii)
    pr._orig_lp_radii = orig

    def nudged(centres):
        r, obj = orig(centres)
        h = hashlib.sha256(salt.to_bytes(4, "little") + np.ascontiguousarray(centres).tobytes()).digest()
        bits = np.unpackbits(np.frombuffer(h, dtype=np.uint8))[: len(r)].astype(bool)
        r = np.where(bits, np.nextafter(r, np.inf), np.nextafter(r, -np.inf))
        return np.clip(r, 0.0, None), obj

    pr.lp_radii = nudged
    ls.lp_radii = nudged


def job(args):
    salt, pcfg, algo, aparams, seed = args
    _install_nudge(salt)
    from evalbench.runner import _job

    out = _job(("circle_packing", pcfg, algo, aparams, seed, None))
    return salt, algo, seed, out["best_score"]


def main():
    run_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results" / "demo"
    manifest = json.loads((run_dir / "manifest.json").read_text())
    cfg = manifest["config"]
    pcfg = cfg["problems"]["circle_packing"]
    seeds = pcfg.get("seeds", cfg["seeds"])
    ref = {(r["algorithm"], r["seed"]): r["best_score"]
           for r in json.loads((run_dir / "circle_packing" / "summary.json").read_text())["runs"]}
    jobs = [(s, pcfg, a, ap, seed) for s in SALTS for a, ap in pcfg["algorithms"].items() for seed in seeds]
    with ProcessPoolExecutor(max_workers=manifest.get("workers")) as ex:
        res = list(ex.map(job, jobs))
    print(f"reference: {run_dir} (commit {manifest['git_commit'][:7]}); salts {SALTS}; seeds {seeds}\n")
    print("| algorithm | seed std (reference) | mean abs diff, nudged vs reference | max abs diff | runs changed | mean (reference) | mean (nudged, all salts) |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for a in pcfg["algorithms"]:
        refs = np.array([ref[(a, s)] for s in seeds])
        diffs = np.array([abs(b - ref[(al, sd)]) for _, al, sd, b in res if al == a])
        nudged = np.array([b for _, al, _, b in res if al == a])
        print(f"| {a} | {refs.std(ddof=1):.6f} | {diffs.mean():.3g} | {diffs.max():.3g} | "
              f"{int((diffs > 1e-9).sum())}/{len(diffs)} | {refs.mean():.6f} | {nudged.mean():.6f} |")
    print("\nPer run (best score):\n")
    print("| algorithm | seed | reference | " + " | ".join(f"salt {s}" for s in SALTS) + " |")
    print("|---|---:|---:|" + "---:|" * len(SALTS))
    for a in pcfg["algorithms"]:
        for sd in seeds:
            vals = [b for s in SALTS for _, al, sd2, b in res if al == a and sd2 == sd and _ == s]
            print(f"| {a} | {sd} | {ref[(a, sd)]:.6f} | " + " | ".join(f"{v:.6f}" for v in vals) + " |")


if __name__ == "__main__":
    main()
