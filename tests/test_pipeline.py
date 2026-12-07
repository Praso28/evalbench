"""End-to-end: tiny config -> run -> report -> drift."""

import copy
import json

from evalbench.core.drift import compare_runs
from evalbench.core.store import read_json, read_jsonl, write_jsonl
from evalbench.report.build import build_report
from evalbench.runner import run_config

TINY = {
    "seeds": [0, 1],
    "problems": {
        "circle_packing": {
            "n": 26,
            "budget": 40,
            "algorithms": {"random": {}, "evolutionary": {"pop_size": 8, "block": 2}},
        }
    },
}


def test_run_report_and_exact_replay(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    run_config(copy.deepcopy(TINY), a, cache_dir=None, workers=2)
    run_config(copy.deepcopy(TINY), b, cache_dir=None, workers=2)

    traces = read_jsonl(a / "circle_packing" / "traces.jsonl")
    assert len(traces) == 4 and all(len(t["scores"]) == 40 for t in traces)

    d = compare_runs(a, b)
    assert d["verdict"] == "no drift"
    assert d["problems"]["circle_packing"]["identical_traces"] == 4

    report = build_report(a, tmp_path / "rep").read_text(encoding="utf-8")
    assert "40 evaluations per run" in report
    assert "independent validator: **valid**" in report
    best = read_json(a / "circle_packing" / "best_packing.json")
    assert best["valid"] and f"{best['sum_radii']:.6f}" in report
    assert (tmp_path / "rep" / "figures" / "circle_packing_convergence.png").stat().st_size > 0


def test_drift_is_flagged_when_a_trace_changes(tmp_path):
    a = tmp_path / "a"
    run_config(copy.deepcopy(TINY), a, cache_dir=None, workers=2)
    b = tmp_path / "b" / "circle_packing"
    traces = read_jsonl(a / "circle_packing" / "traces.jsonl")
    traces[0]["scores"][-1] += 0.5  # perturb one evaluation
    write_jsonl(b / "traces.jsonl", traces)
    d = compare_runs(a, tmp_path / "b")
    assert d["verdict"] == "DRIFT"
    assert d["problems"]["circle_packing"]["identical_traces"] == 3
    # a missing (algorithm, seed) pair is drift too
    write_jsonl(b / "traces.jsonl", read_jsonl(a / "circle_packing" / "traces.jsonl")[:3])
    assert compare_runs(a, tmp_path / "b")["verdict"] == "DRIFT"


def test_drift_tolerance(tmp_path):
    a = tmp_path / "a"
    run_config(copy.deepcopy(TINY), a, cache_dir=None, workers=2)
    traces = read_jsonl(a / "circle_packing" / "traces.jsonl")
    for t in traces:
        t["scores"] = [s + 1e-12 for s in t["scores"]]
    write_jsonl(tmp_path / "b" / "circle_packing" / "traces.jsonl", traces)
    assert compare_runs(a, tmp_path / "b")["verdict"] == "DRIFT"
    assert compare_runs(a, tmp_path / "b", tol=1e-9)["verdict"] == "no drift"


def test_ns3_end_to_end_report(tmp_path):
    import pytest

    from evalbench.problems.ns3_detector.fetch import find_repo

    if find_repo() is None:
        pytest.skip("ns3-agentic repo not found")
    cfg = {"seeds": [0], "problems": {"ns3_detector": {
        "budget": 3, "include_baseline": True,
        "algorithms": {"random": {}, "evolutionary": {"pop_size": 2, "elites": 1, "tournament": 2}}}}}
    run_config(cfg, tmp_path / "run", cache_dir=None, workers=2)
    traces = read_jsonl(tmp_path / "run" / "ns3_detector" / "traces.jsonl")
    ex = read_json(tmp_path / "run" / "ns3_detector" / "summary.json")["extras"]
    # first evaluation of every run is the repo default
    assert all(t["scores"][0] == ex["baseline"]["train"]["macro_f1"] for t in traces)
    assert set(ex["closed_loop"]["scenarios"]) == {"f1_failure", "f2_congestion", "f3_network", "combo"}
    report = build_report(tmp_path / "run", tmp_path / "rep").read_text(encoding="utf-8")
    assert "Closed loop" in report and f"{ex['baseline']['test_repo']['macro_f1']:.4f}" in report


def test_skipped_problem_is_reported(tmp_path, monkeypatch):
    monkeypatch.setenv("NS3_AGENTIC_PATH", str(tmp_path / "nowhere"))
    import evalbench.problems.ns3_detector.fetch as fetch

    monkeypatch.setattr(fetch, "DEFAULT_DIR", tmp_path / "nowhere")
    cfg = {"seeds": [0], "problems": {"ns3_detector": {"budget": 3, "algorithms": {"random": {}}}}}
    run_config(cfg, tmp_path / "run", cache_dir=None, workers=1)
    report = build_report(tmp_path / "run", tmp_path / "rep").read_text(encoding="utf-8")
    assert "**Not run:** ns3-agentic repo not found" in report


def test_manifest_records_git_state_at_start(tmp_path, monkeypatch):
    """A commit or edit made while a run is going must not be recorded as the code that ran."""
    import evalbench.runner as runner

    states = iter([{"git_commit": "aaa", "git_dirty": False, "git_dirty_paths": []},
                   {"git_commit": "bbb", "git_dirty": True, "git_dirty_paths": [" M evalbench/x.py"]}])
    monkeypatch.setattr(runner, "_git_state", lambda: next(states))
    cfg = copy.deepcopy(TINY)
    cfg["seeds"] = [0]
    run_config(cfg, tmp_path / "run", cache_dir=None, workers=1)
    m = read_json(tmp_path / "run" / "manifest.json")
    assert (m["git_commit"], m["git_dirty"], m["git_dirty_paths"]) == ("aaa", False, [])
    assert m["git_changed_during_run"] is True
