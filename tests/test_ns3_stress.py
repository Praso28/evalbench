import json
import math
import sys

import pytest

from evalbench.problems.ns3_detector.labels import labels_for
from evalbench.problems.ns3_detector.stress import apply_stress

RAW = [{"timestamp": t, "latency": 20.0, "throughput": 120.0, "jitter": 2.0, "packet_loss": 0.6} for t in range(11)]


def test_no_spec_is_identity():
    assert apply_stress(RAW, None) is RAW and apply_stress(RAW, {}) is RAW


def test_scales_drift_and_clipping():
    spec = {"scales": {"latency": 1.5, "throughput": 0.5, "jitter": 2.0, "packet_loss": 2.0}, "drift": 0.1}
    out = apply_stress(RAW, spec)
    assert math.isclose(out[0]["latency"], 30.0) and math.isclose(out[0]["throughput"], 60.0)
    assert math.isclose(out[-1]["latency"], 30.0 * 1.1) and math.isclose(out[-1]["throughput"], 60.0 * 0.9)
    assert out[0]["jitter"] == 4.0
    assert out[0]["packet_loss"] == 1.0  # 0.6 * 2 clipped to 1
    assert RAW[0]["latency"] == 20.0  # input not modified


def test_stressed_splits_have_specs_and_overlaps():
    from evalbench.problems.ns3_detector.adapter import DATA

    ds = json.loads((DATA / "datasets.json").read_text())
    for sp in ("train_stress", "test_stress", "test_repo_stress"):
        assert ds["splits"][sp] and all("stress" in it for it in ds["splits"][sp])
    overlaps = 0
    for it in ds["splits"]["train_stress"] + ds["splits"]["test_stress"]:
        sc = json.loads((DATA / it["path"]).read_text())
        spans = [(e["time"], e["time"] + e["duration"], e["type"]) for e in sc["events"]]
        overlaps += any(a[2] != b[2] and a[0] < b[1] and b[0] < a[1] for a in spans for b in spans)
        y = labels_for(sc)
        assert all(c == "NONE" for c in y[:ds["warmup_steps"]])
    assert overlaps > 0


def test_cache_ids_differ_by_training_split():
    from evalbench.problems.ns3_detector.fetch import find_repo

    if find_repo() is None:
        pytest.skip("ns3-agentic repo not found")
    from evalbench.problems.ns3_detector.adapter import Ns3Detector

    a, b = Ns3Detector(find_repo(), "train"), Ns3Detector(find_repo(), "train_stress")
    assert a.problem_id != b.problem_id
    assert a.evaluate(a.baseline()).score != b.evaluate(b.baseline()).score
