"""Problem registry. A factory returns (evaluator, info) or raises ProblemUnavailable."""

from __future__ import annotations

from typing import Any, Callable


class ProblemUnavailable(Exception):
    """Raised when an optional problem cannot run here (e.g. its repo is missing)."""


def _circle_packing(cfg: dict[str, Any]):
    from evalbench.problems.circle_packing.problem import CirclePacking

    return CirclePacking(cfg.get("n", 26))


def _ns3_detector(cfg: dict[str, Any]):
    from evalbench.problems.ns3_detector.adapter import make_evaluator

    return make_evaluator(cfg)


FACTORIES: dict[str, Callable] = {
    "circle_packing": _circle_packing,
    "ns3_detector": _ns3_detector,
    # Same detector, tuned on the stressed split (varied baselines, drift, overlaps).
    "ns3_detector_robust": lambda cfg: _ns3_detector({**cfg, "train_split": cfg.get("train_split", "train_stress")}),
}


def make_problem(name: str, cfg: dict[str, Any]):
    return FACTORIES[name](cfg)
