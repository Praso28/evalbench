"""Stress transforms for the ns3-agentic simulator's raw output (evalbench's own
perturbation; the ns3-agentic repo is not modified).

The simulator has a fixed healthy baseline (20 ms latency, 120 Mbps throughput,
1% loss, 2 ms jitter) in every episode, so thresholds can be tuned to sit just
above those constants. A stress spec changes that per episode:

- scales: multiply latency / throughput / jitter / loss by a per-episode factor.
  The simulator's metrics are baseline x (1 + fault terms) + noise, so scaling
  is equivalent to a different healthy baseline (noise scales with it).
- drift: a slow linear ramp across the episode, latency x (1 + d * t / T) and
  throughput x (1 - d * t / T). Drift is not a fault, so labels stay NONE.

Applied to raw records BEFORE the repo's parse_raw_record. Labels are unchanged
(the fault schedule is the same).
"""

from __future__ import annotations

from typing import Any


def apply_stress(raw: list[dict], spec: dict[str, Any] | None) -> list[dict]:
    if not spec:
        return raw
    s = spec.get("scales", {})
    drift = float(spec.get("drift", 0.0))
    n = max(len(raw) - 1, 1)
    out = []
    for t, r in enumerate(raw):
        ramp = drift * t / n
        q = dict(r)
        q["latency"] = r["latency"] * s.get("latency", 1.0) * (1 + ramp)
        q["throughput"] = max(0.0, r["throughput"] * s.get("throughput", 1.0) * (1 - ramp))
        q["jitter"] = r["jitter"] * s.get("jitter", 1.0)
        q["packet_loss"] = min(1.0, r["packet_loss"] * s.get("packet_loss", 1.0))
        out.append(q)
    return out


def random_spec(rng) -> dict[str, Any]:
    """rng: random.Random. Ranges are evalbench's choice, recorded in each dataset entry."""
    return {
        "scales": {
            "latency": round(rng.uniform(0.6, 1.8), 3),
            "throughput": round(rng.uniform(0.5, 1.5), 3),
            "jitter": round(rng.uniform(0.6, 1.8), 3),
            "packet_loss": round(rng.uniform(0.5, 2.0), 3),
        },
        "drift": round(rng.uniform(-0.15, 0.15), 3),
    }
