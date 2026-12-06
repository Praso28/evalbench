"""Adapter tests. Skipped when the ns3-agentic repo is not available."""

import json
import sys

import numpy as np
import pytest

from evalbench.problems.ns3_detector.fetch import find_repo
from evalbench.problems.ns3_detector.labels import labels_for

REPO = find_repo()
pytestmark = pytest.mark.skipif(REPO is None, reason="ns3-agentic repo not found (NS3_AGENTIC_PATH or third_party/)")


@pytest.fixture(scope="module")
def det():
    from evalbench.problems.ns3_detector.adapter import Ns3Detector

    return Ns3Detector(REPO)


def test_baseline_is_repo_defaults(det):
    sys.path.insert(0, str(REPO))
    from src.utils.config import Thresholds

    b = det.thresholds(det.baseline())
    assert b["latency_ms_floor"] == Thresholds().latency_ms_floor == 25.0
    lo, hi = det.bounds
    assert np.all(det.baseline() >= lo) and np.all(det.baseline() <= hi)


def test_default_score_valid_and_deterministic(det):
    a = det.evaluate(det.baseline())
    b = det.evaluate(det.baseline())
    assert a.valid and 0.0 <= a.score <= 1.0
    assert a.score == b.score and a.metrics == b.metrics


def test_labels_match_simulator_internal_state():
    """Independent labels (from scenario JSON) vs the simulator's own state at each step."""
    from evalbench.problems.ns3_detector.adapter import DATA

    sys.path.insert(0, str(REPO))
    from src.simulation.fault_profiles import parse_fault_events
    from src.simulation.scenario_runner import SimulationController

    ds = json.loads((DATA / "datasets.json").read_text())
    for it in [it for sp in ("train", "test_generated", "train_stress", "test_stress") for it in ds["splits"][sp]]:
        sc = json.loads((DATA / it["path"]).read_text())
        ctrl, events = SimulationController(seed=0), parse_fault_events(sc)
        for t, lab in enumerate(labels_for(sc)):
            for ev in events:
                if ev.time == t:
                    ctrl.apply_fault_event(ev)
            state = ("F1" if not ctrl.node_up else "F2" if ctrl.load_multiplier > 1.0
                     else "F3" if ctrl.degradation > 0 else "NONE")
            assert state == lab, (it["path"], t)
            ctrl.step(t)


def test_bad_thresholds_score_lower(det):
    """Thresholds at the extreme low end flag everything; macro-F1 must drop."""
    lo, _ = det.bounds
    assert det.evaluate(lo).score < det.evaluate(det.baseline()).score
