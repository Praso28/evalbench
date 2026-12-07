"""Run every (problem, algorithm, seed) job from a config and write results.

Layout of a run directory:
    manifest.json                    config, git commit, versions, machine, wall time
    <problem>/traces.jsonl           one line per (algorithm, seed): every score, in order
    <problem>/summary.json           best score / candidate per (algorithm, seed)
    <problem>/skipped.json           present instead when an optional problem is unavailable
"""

from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from evalbench.core.cache import CachedEvaluator
from evalbench.core.store import write_json, write_jsonl
from evalbench.problems.registry import ProblemUnavailable, make_problem
from evalbench.problems.circle_packing.local_search import basin_hopping, multistart_slsqp
from evalbench.search.cmaes import cmaes
from evalbench.search.base import run_search
from evalbench.search.evolutionary import evolutionary
from evalbench.search.random_search import random_search

ALGORITHMS = {"random": random_search, "evolutionary": evolutionary, "multistart_slsqp": multistart_slsqp,
              "basin_hopping": basin_hopping, "cmaes": cmaes}


def _git(*args: str) -> str | None:
    try:
        return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def _display_path(p: str | None) -> str | None:
    """Repo-relative path for the manifest, so it does not leak local directories."""
    if p is None:
        return None
    root = Path(__file__).resolve().parents[1]
    try:
        return Path(p).resolve().relative_to(root).as_posix()
    except ValueError:
        return Path(p).name


def _job(args: tuple) -> dict[str, Any]:
    problem_name, pcfg, algo_name, aparams, seed, cache_dir = args
    evaluator = make_problem(problem_name, pcfg)
    ce = CachedEvaluator(evaluator, cache_dir, tag=f"{algo_name}-seed{seed}")
    initial = []
    if pcfg.get("include_baseline") and evaluator.baseline() is not None:
        initial = [evaluator.baseline()]
    params = dict(aparams)
    if algo_name == "evolutionary" and initial:
        params["initial_population"] = initial
        initial_for_loop = []
    else:
        initial_for_loop = initial
    budget = pcfg.get("budgets", {}).get(algo_name, pcfg["budget"])
    res = run_search(ALGORITHMS[algo_name], algo_name, ce, budget=budget, seed=seed,
                     initial=initial_for_loop, **params)
    return {
        "algorithm": algo_name,
        "seed": seed,
        "budget": res.budget,
        "best_score": res.best_score,
        "best_x": res.best_x.tolist(),
        "scores": res.scores,
        "valid": res.valid,
        "elapsed": res.elapsed,
        "cache_hits": res.cache_hits,
        "wall_seconds": res.wall_seconds,
    }


def _git_state() -> dict[str, Any]:
    """Commit and uncommitted changes in the paths that affect results (evalbench/, configs/, pyproject.toml)."""
    paths = (_git("status", "--porcelain", "--", "evalbench", "configs", "pyproject.toml") or "").splitlines()
    return {"git_commit": _git("rev-parse", "HEAD"), "git_dirty": bool(paths), "git_dirty_paths": paths}


def run_config(config: dict[str, Any], out_dir: str | Path, cache_dir: str | None = ".cache",
               workers: int | None = None, only: list[str] | None = None) -> dict[str, Any]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    git_start = _git_state()  # the code that runs is the code at the start, not at the end
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    problems_out: dict[str, Any] = {}
    workers = workers or min(os.cpu_count() or 1, 16)

    for pname, pcfg in config["problems"].items():
        if only and pname not in only:
            continue
        pdir = out / pname
        pdir.mkdir(parents=True, exist_ok=True)
        try:
            evaluator = make_problem(pname, pcfg)
        except ProblemUnavailable as exc:
            write_json(pdir / "skipped.json", {"problem": pname, "reason": str(exc)})
            problems_out[pname] = {"status": "skipped", "reason": str(exc)}
            print(f"[evalbench] {pname}: skipped ({exc})", flush=True)
            continue
        seeds = pcfg.get("seeds", config["seeds"])
        jobs = [(pname, pcfg, a, ap, s, cache_dir) for a, ap in pcfg["algorithms"].items() for s in seeds]
        print(f"[evalbench] {pname}: {len(jobs)} jobs, {workers} workers", flush=True)
        tp = time.perf_counter()
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(_job, jobs))
        pwall = time.perf_counter() - tp
        write_jsonl(pdir / "traces.jsonl",
                    [{k: r[k] for k in ("algorithm", "seed", "budget", "scores", "valid", "elapsed")} for r in results])
        summary = {
            "problem": pname,
            "config": pcfg,
            "wall_seconds": pwall,
            "runs": [{k: r[k] for k in ("algorithm", "seed", "budget", "best_score", "best_x",
                                         "cache_hits", "wall_seconds")} for r in results],
        }
        extra = getattr(evaluator, "summary_extras", None)
        if extra is not None:
            summary["extras"] = extra(results)
        write_json(pdir / "summary.json", summary)
        problems_out[pname] = {"status": "ok", "wall_seconds": pwall}
        print(f"[evalbench] {pname}: done in {pwall:.1f}s", flush=True)

    import matplotlib, scipy  # noqa: E401  (versions for the manifest)

    manifest = {
        "started_utc": started,
        "wall_seconds": time.perf_counter() - t0,
        "command": " ".join([Path(sys.executable).name, "-m", "evalbench", *sys.argv[1:]]),
        "config": config,
        "cache_dir": _display_path(cache_dir),
        **git_start,
        "git_changed_during_run": _git_state() != git_start,
        "python": platform.python_version(),
        "packages": {"numpy": np.__version__, "scipy": scipy.__version__, "matplotlib": matplotlib.__version__},
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "workers": workers,
        "problems": problems_out,
    }
    write_json(out / "manifest.json", manifest)
    return manifest


def load_config(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))
