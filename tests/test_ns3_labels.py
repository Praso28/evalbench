"""Label and scorer tests. These need no ns3-agentic code."""

import json
import math
from pathlib import Path

from evalbench.problems.ns3_detector.labels import (
    confusion, detection_delays, labels_for, scores_from_confusion)

F3_NETWORK = {"name": "f3_network", "duration": 120,
              "events": [{"time": 40, "type": "network_degradation", "severity": 1.2, "duration": 25}]}


def test_f3_network_labels_hand_checked():
    y = labels_for(F3_NETWORK)
    assert len(y) == 120
    assert all(y[t] == "F3" for t in range(40, 65))
    assert all(y[t] == "NONE" for t in list(range(0, 40)) + list(range(65, 120)))


def test_node_failure_persists_to_end():
    y = labels_for({"duration": 50, "events": [{"time": 10, "type": "node_failure", "duration": 5}]})
    assert y[:10] == ["NONE"] * 10 and y[10:] == ["F1"] * 40


def test_overlap_priority():
    y = labels_for({"duration": 10, "events": [
        {"time": 0, "type": "network_degradation", "duration": 10},
        {"time": 2, "type": "traffic_spike", "duration": 3},
        {"time": 8, "type": "node_failure"}]})
    assert y == ["F3", "F3", "F2", "F2", "F2", "F3", "F3", "F3", "F1", "F1"]


def test_macro_f1_hand_computed():
    y_true = ["NONE", "NONE", "NONE", "NONE", "F2", "F2", "F3", "F3"]
    y_pred = ["NONE", "NONE", "NONE", "F2",   "F2", "F2", "F2", "F3"]
    s = scores_from_confusion(confusion(y_true, y_pred))
    # NONE: tp=3 fp=0 fn=1 -> P=1, R=0.75, F1=6/7
    # F2:   tp=2 fp=2 fn=0 -> P=0.5, R=1, F1=2/3
    # F3:   tp=1 fp=0 fn=1 -> P=1, R=0.5, F1=2/3
    # F1 has no support and is excluded from the macro average.
    assert math.isclose(s["macro_f1"], (6 / 7 + 2 / 3 + 2 / 3) / 3)
    assert math.isclose(s["false_alarm_rate"], 0.25)
    assert math.isclose(s["accuracy"], 6 / 8)


def test_detection_delays():
    y_true = ["NONE", "F2", "F2", "F2", "NONE", "F3", "F3"]
    y_pred = ["NONE", "NONE", "F2", "F2", "NONE", "F2", "F2"]
    assert detection_delays(y_true, y_pred) == [1, None]


def test_committed_scenarios_are_well_formed():
    root = Path(__file__).resolve().parents[1] / "data" / "ns3_scenarios"
    ds = json.loads((root / "datasets.json").read_text())
    for split, items in ds["splits"].items():
        for it in items:
            if "repo_scenario" in it:  # lives in the ns3-agentic repo; covered by the adapter tests
                continue
            sc = json.loads((root / it["path"]).read_text())
            y = labels_for(sc)
            assert any(c != "NONE" for c in y), it
            assert all(c == "NONE" for c in y[:ds["warmup_steps"]]), it
