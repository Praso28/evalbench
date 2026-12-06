"""Where do two runs of the same config (e.g. Windows vs Linux) first disagree?

    python experiments/cross_platform.py results/quick <other run dir> [...]

For every (problem, algorithm, seed) trace: the first evaluator call whose score
differs, the absolute difference at that call, the largest absolute difference
among calls *before* any search decision could have depended on a difference
(for random search: all calls, since its candidates never depend on scores),
and the difference in the final best score.
"""

import json
import sys
from pathlib import Path


def traces(run_dir: Path, problem: str):
    path = run_dir / problem / "traces.jsonl"
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        t = json.loads(line)
        out[(t["algorithm"], t["seed"])] = t["scores"]
    return out


def compare(a_dir: Path, b_dir: Path):
    rows = []
    for problem in sorted(p.name for p in a_dir.iterdir() if (p / "traces.jsonl").exists()):
        ta, tb = traces(a_dir, problem), traces(b_dir, problem)
        for key in sorted(ta):
            if key not in tb:
                rows.append((problem, *key, "missing", "", "", ""))
                continue
            sa, sb = ta[key], tb[key]
            diffs = [abs(x - y) for x, y in zip(sa, sb)]
            first = next((i for i, d in enumerate(diffs) if d != 0), None)
            best_a, best_b = max(sa), max(sb)
            if first is None:
                rows.append((problem, *key, "identical", "-", "-", "0"))
                continue
            # random search: candidates are independent of scores, so every call is comparable
            max_same_cand = max(diffs) if key[0] == "random" else diffs[first]
            rows.append((problem, *key, str(first), f"{diffs[first]:.3g}", f"{max_same_cand:.3g}",
                         f"{abs(best_a - best_b):.3g}"))
    return rows


def main():
    a = Path(sys.argv[1])
    for b in map(Path, sys.argv[2:]):
        ma = json.loads((a / "manifest.json").read_text())
        mb = json.loads((b / "manifest.json").read_text())
        print(f"\n### {a.as_posix()} ({ma['platform']}, numpy {ma['packages']['numpy']}, scipy {ma['packages']['scipy']})"
              f" vs {b.as_posix()} ({mb['platform']}, numpy {mb['packages']['numpy']}, scipy {mb['packages']['scipy']})\n")
        print("| problem | algorithm | seed | first differing call | diff there | max diff, same candidate | final best diff |")
        print("|---|---|---:|---:|---:|---:|---:|")
        for r in compare(a, b):
            print("| " + " | ".join(str(v) for v in r) + " |")


if __name__ == "__main__":
    main()
