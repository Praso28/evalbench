"""Ground-truth labels and scoring for the ns3-agentic detector. No ns3-agentic code here.

Label for time step t (open loop: the agent never acts):
- F1 (node_failure): from the event time to the END of the scenario. In the
  ns3-agentic SimulationController (commit 4cd8b68) the decay step removes the
  fault entry but never sets node_up back to True; only restart_node does.
- F2 (traffic_spike) and F3 (network_degradation): active on [time, time + duration).
- Priority when events overlap: F1 > F2 > F3. Otherwise NONE.
"""

from __future__ import annotations

from typing import Any

CLASSES = ("NONE", "F1", "F2", "F3")
TYPE_TO_CLASS = {"node_failure": "F1", "traffic_spike": "F2", "network_degradation": "F3"}


def labels_for(scenario: dict[str, Any]) -> list[str]:
    n = int(scenario.get("duration", 120))
    active = [set() for _ in range(n)]
    for ev in scenario.get("events", []):
        cls = TYPE_TO_CLASS[ev["type"]]
        start = int(ev["time"])
        end = n if cls == "F1" else min(n, start + int(ev.get("duration", 10)))
        for t in range(max(start, 0), end):
            active[t].add(cls)
    out = []
    for a in active:
        out.append(next((c for c in ("F1", "F2", "F3") if c in a), "NONE"))
    return out


def confusion(y_true: list[str], y_pred: list[str]) -> dict[str, dict[str, int]]:
    m = {t: {p: 0 for p in CLASSES} for t in CLASSES}
    for t, p in zip(y_true, y_pred):
        m[t][p] += 1
    return m


def scores_from_confusion(m: dict[str, dict[str, int]]) -> dict[str, Any]:
    per_class = {}
    for c in CLASSES:
        tp = m[c][c]
        fp = sum(m[t][c] for t in CLASSES if t != c)
        fn = sum(m[c][p] for p in CLASSES if p != c)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        per_class[c] = {"precision": prec, "recall": rec, "f1": f1, "support": tp + fn}
    present = [c for c in CLASSES if per_class[c]["support"] > 0]
    macro_f1 = sum(per_class[c]["f1"] for c in present) / len(present) if present else 0.0
    none_total = sum(m["NONE"].values())
    false_alarm = (none_total - m["NONE"]["NONE"]) / none_total if none_total else 0.0
    total = sum(sum(r.values()) for r in m.values())
    acc = sum(m[c][c] for c in CLASSES) / total if total else 0.0
    return {"macro_f1": macro_f1, "accuracy": acc, "false_alarm_rate": false_alarm, "per_class": per_class}


def detection_delays(y_true: list[str], y_pred: list[str]) -> list[int | None]:
    """For each fault episode (maximal run of one non-NONE label): steps from onset
    until the detector first outputs that same class inside the episode; None if never."""
    out: list[int | None] = []
    t = 0
    while t < len(y_true):
        if y_true[t] == "NONE":
            t += 1
            continue
        c, start = y_true[t], t
        while t < len(y_true) and y_true[t] == c:
            t += 1
        hit = next((i - start for i in range(start, t) if y_pred[i] == c), None)
        out.append(hit)
    return out
