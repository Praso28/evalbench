"""How much did the exact validator (evaluator v3) change the demo's circle-packing scores?

    python experiments/v2_vs_v3.py [v2_commit]

Reads results/demo/circle_packing/traces.jsonl as committed at <v2_commit> (default c4d17d4:
evaluator v2, float validator, run at code commit bc8399b) with `git show`, and the same file
in the working tree (evaluator v3, exact validator). Same arms and seeds; CMA-ES only exists in
v3 and is skipped. A lower v3 score means the exact validator rejected a margin that the float
validator had accepted, i.e. the v2 packing at that margin overlapped or crossed a wall in exact
arithmetic.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = "results/demo/circle_packing/traces.jsonl"


def load(lines):
    return {(r["algorithm"], r["seed"]): r for r in map(json.loads, lines) if r}


def main():
    commit = sys.argv[1] if len(sys.argv) > 1 else "c4d17d4"
    old = load(subprocess.run(["git", "show", f"{commit}:{PATH}"], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.splitlines())
    new = load((ROOT / PATH).read_text().splitlines())
    print(f"v2 = {PATH} at {commit}; v3 = working tree\n")
    print("| algorithm | seed | scores | changed | lower in v3 | max abs change | final best change |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    tot = ch = low = 0
    worst = 0.0
    for key in sorted(old):
        a, b = old[key]["scores"], new[key]["scores"]
        assert len(a) == len(b), key
        d = [y - x for x, y in zip(a, b)]
        c = sum(v != 0 for v in d)
        lo = sum(v < 0 for v in d)
        m = max((abs(v) for v in d), default=0.0)
        tot, ch, low, worst = tot + len(a), ch + c, low + lo, max(worst, m)
        print(f"| {key[0]} | {key[1]} | {len(a)} | {c} | {lo} | {m:.3g} | {max(b) - max(a):.3g} |")
    print(f"\nTotal: {tot} scores, {ch} changed ({100 * ch / tot:.1f}%), {low} lower in v3, "
          f"{ch - low} higher; largest change {worst:.3g}.")


if __name__ == "__main__":
    main()
