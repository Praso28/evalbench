"""Command line: python -m evalbench demo|run|report|drift"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evalbench")
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("demo", help="run every problem and write the report (one command)")
    d.add_argument("--quick", action="store_true", help="tiny budget, for CI and smoke tests")
    d.add_argument("--out", default=None, help="run directory (default results/demo or results/quick)")
    d.add_argument("--report-dir", default=None, help="default reports/ or reports/quick/")
    d.add_argument("--no-cache", action="store_true", help="recompute every evaluation")
    d.add_argument("--no-fetch", action="store_true", help="do not clone ns3-agentic if it is missing")
    d.add_argument("--workers", type=int, default=None)

    r = sub.add_parser("run", help="run a config")
    r.add_argument("config")
    r.add_argument("--out", required=True)
    r.add_argument("--no-cache", action="store_true")
    r.add_argument("--workers", type=int, default=None)

    rp = sub.add_parser("report", help="build REPORT.md from a run directory")
    rp.add_argument("run_dir")
    rp.add_argument("--report-dir", required=True)

    dr = sub.add_parser("drift", help="compare two run directories")
    dr.add_argument("run_a")
    dr.add_argument("run_b")
    dr.add_argument("--tol", type=float, default=0.0, help="allowed |best-score difference|")
    dr.add_argument("--write", action="store_true", help="save drift.json into run_b")

    a = ap.parse_args(argv)
    from evalbench.report.build import build_report
    from evalbench.runner import load_config, run_config

    if a.cmd == "demo":
        cfg_path = ROOT / "configs" / ("quick.json" if a.quick else "demo.json")
        out = a.out or str(ROOT / "results" / ("quick" if a.quick else "demo"))
        rdir = a.report_dir or str(ROOT / "reports" / ("quick" if a.quick else ""))
        cfg = load_config(cfg_path)
        if "ns3_detector" in cfg["problems"] and not a.no_fetch:
            from evalbench.problems.ns3_detector.fetch import ensure_repo

            ensure_repo(cfg["problems"]["ns3_detector"])
        run_config(cfg, out, cache_dir=None if a.no_cache else str(ROOT / ".cache"), workers=a.workers)
        print(f"[evalbench] report: {build_report(out, rdir)}")
        return 0
    if a.cmd == "run":
        run_config(load_config(a.config), a.out, cache_dir=None if a.no_cache else ".cache", workers=a.workers)
        return 0
    if a.cmd == "report":
        print(build_report(a.run_dir, a.report_dir))
        return 0
    if a.cmd == "drift":
        from evalbench.core.drift import compare_runs

        res = compare_runs(a.run_a, a.run_b, tol=a.tol)
        if a.write:
            from evalbench.core.store import write_json

            write_json(Path(a.run_b) / "drift.json", res)
        print(f"[evalbench] drift: {res['verdict']}")
        for p, info in res["problems"].items():
            print(f"  {p}: {info}")
        return 0 if res["verdict"] == "no drift" else 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
