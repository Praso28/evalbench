"""Optional adapter: tune the ns3-agentic detector thresholds.

Evaluator = ns3-agentic's own code, unmodified, from the pinned commit:
    ScenarioRunner (simulation engine, seeded)  -> raw metrics
    collector.parser.parse_raw_record           -> normalised records
    agent.observer.Observer(thresholds=...)     -> anomaly signals
    agent.diagnoser.Diagnoser                   -> predicted fault (NONE/F1/F2/F3)
scored per time step against labels from the scenario JSON (labels.py).

Open loop: no actions are executed, so the metric streams do not depend on the
candidate and are generated once. This is the SIMULATION engine, not real ns-3;
the repo's default thresholds were tuned for real ns-3.
"""

from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from evalbench.core.evaluator import EvalResult, Evaluator
from evalbench.problems.ns3_detector.fetch import PINNED_COMMIT, find_repo, repo_commit
from evalbench.problems.ns3_detector.labels import (
    TYPE_TO_CLASS, confusion, detection_delays, labels_for, scores_from_confusion)
from evalbench.problems.ns3_detector.stress import apply_stress
from evalbench.problems.registry import ProblemUnavailable

DATA = Path(__file__).resolve().parents[3] / "data" / "ns3_scenarios"

#: (field, lower, upper). Defaults live in ns3-agentic's src/utils/config.py:Thresholds.
PARAMS = [
    ("latency_ms_floor", 5.0, 100.0),
    ("latency_sigma_k", 0.5, 6.0),
    ("latency_jitter_k", 0.0, 6.0),
    ("latency_base_offset_ms", 0.0, 40.0),
    ("throughput_mbps_floor", 0.0, 100.0),
    ("throughput_drop_ratio", 0.3, 0.98),
    ("throughput_sigma_k", 0.5, 6.0),
    ("packet_loss_floor", 0.0, 0.2),
    ("packet_loss_sigma_k", 0.5, 6.0),
    ("jitter_floor", 0.0, 20.0),
    ("jitter_sigma_k", 0.5, 6.0),
]


def _import_repo(repo: Path):
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    from src.agent.diagnoser import Diagnoser
    from src.agent.observer import Observer
    from src.collector.parser import parse_raw_record
    from src.simulation.scenario_runner import ScenarioRunner
    from src.utils.config import Thresholds

    return Observer, Diagnoser, parse_raw_record, ScenarioRunner, Thresholds


@lru_cache(maxsize=None)
def load_split(repo_str: str, split: str) -> list[tuple[str, list[dict], list[str]]]:
    """[(name, records, labels)] for one split. Cached per process."""
    repo = Path(repo_str)
    _, _, parse, ScenarioRunner, _ = _import_repo(repo)
    ds = json.loads((DATA / "datasets.json").read_text(encoding="utf-8"))
    out = []
    for it in ds["splits"][split]:
        path = repo / it["repo_scenario"] if "repo_scenario" in it else DATA / it["path"]
        scenario = json.loads(path.read_text(encoding="utf-8"))
        runner = ScenarioRunner(scenario_path=str(path), seed=it["noise_seed"])
        raw = apply_stress(list(runner.iter_raw_metrics()), it.get("stress"))
        records = [parse(r) for r in raw]
        out.append((f"{scenario.get('name', path.stem)}@{it['noise_seed']}", records, labels_for(scenario)))
    return out


class Ns3Detector(Evaluator):
    problem_id = "ns3_detector"
    version = "1"

    def __init__(self, repo: Path, train_split: str = "train"):
        self.repo = repo
        self.train_split = train_split
        # Different training data means different scores for the same candidate,
        # so the split is part of the cache key.
        self.problem_id = f"ns3_detector:{train_split}"
        self.Observer, self.Diagnoser, _, _, self.Thresholds = _import_repo(repo)
        ds = json.loads((DATA / "datasets.json").read_text(encoding="utf-8"))
        self.warmup = int(ds["warmup_steps"])
        self.commit = repo_commit(repo)

    @property
    def dim(self) -> int:
        return len(PARAMS)

    @property
    def bounds(self):
        return np.array([p[1] for p in PARAMS]), np.array([p[2] for p in PARAMS])

    def baseline(self) -> np.ndarray:
        d = self.Thresholds()
        return np.array([getattr(d, name) for name, _, _ in PARAMS], dtype=float)

    def thresholds(self, candidate) -> dict[str, float]:
        return {name: float(v) for (name, _, _), v in zip(PARAMS, candidate)}

    def predict(self, candidate, records: list[dict]) -> list[str]:
        obs = self.Observer(thresholds=self.Thresholds(**self.thresholds(candidate)))
        diag = self.Diagnoser()
        return [diag.diagnose(obs.observe(r))["fault"] for r in records]

    def score_split(self, candidate, split: str) -> dict[str, Any]:
        y_true, y_pred, delays = [], [], []
        for _, records, labels in load_split(str(self.repo), split):
            pred = self.predict(candidate, records)
            yt, yp = labels[self.warmup:], pred[self.warmup:]
            y_true += yt
            y_pred += yp
            delays += detection_delays(yt, yp)
        m = confusion(y_true, y_pred)
        s = scores_from_confusion(m)
        found = [d for d in delays if d is not None]
        s.update({"confusion": m, "episodes": len(delays), "episodes_detected": len(found),
                  "mean_detection_delay_steps": float(np.mean(found)) if found else None,
                  "steps": len(y_true)})
        return s

    def evaluate(self, candidate, seed: int = 0) -> EvalResult:
        # Deterministic: data and noise seeds are fixed by datasets.json.
        s = self.score_split(candidate, self.train_split)
        return EvalResult(s["macro_f1"], True, {
            "accuracy": s["accuracy"], "false_alarm_rate": s["false_alarm_rate"],
            "f1_per_class": {c: v["f1"] for c, v in s["per_class"].items()}})

    def summary_extras(self, results: list[dict]) -> dict[str, Any]:
        """Default vs tuned on train and both held-out splits. 'Tuned' = each run's
        best-on-train candidate; held-out data is never seen by the search."""
        splits = ["train", "train_stress", "test_generated", "test_repo", "test_stress", "test_repo_stress"]
        out: dict[str, Any] = {
            "ns3_agentic_commit": self.commit, "pinned_commit": PINNED_COMMIT, "train_split": self.train_split,
            "params": [{"name": n, "lower": lo, "upper": hi} for n, lo, hi in PARAMS],
            "baseline": {"thresholds": self.thresholds(self.baseline()),
                         **{sp: self.score_split(self.baseline(), sp) for sp in splits}},
            "runs": [],
        }
        for r in results:
            x = np.array(r["best_x"])
            out["runs"].append({"algorithm": r["algorithm"], "seed": r["seed"],
                                "thresholds": self.thresholds(x),
                                **{sp: self.score_split(x, sp) for sp in splits}})
        out["closed_loop"] = self.closed_loop(out)
        return out

    def closed_loop(self, extras: dict[str, Any]) -> dict[str, Any]:
        """Default vs best-on-train thresholds through the repo's full run_system."""
        from evalbench.problems.ns3_detector.closed_loop import run_closed_loop

        best = max(extras["runs"], key=lambda r: r[self.train_split]["macro_f1"])
        res: dict[str, Any] = {"tuned_from": {"algorithm": best["algorithm"], "seed": best["seed"]},
                               "scenarios": {}}
        for name in ("f1_failure", "f2_congestion", "f3_network", "combo"):
            path = self.repo / "scenarios" / f"{name}.json"
            sc = json.loads(path.read_text(encoding="utf-8"))
            row = {"injected_faults": [TYPE_TO_CLASS[e["type"]] for e in sc["events"]]}
            for label, th in (("default", extras["baseline"]["thresholds"]), ("tuned", best["thresholds"])):
                summ = run_closed_loop(self.repo, path, th)
                row[label] = {k: summ[k] for k in ("records_processed", "incidents", "resolved", "escalated",
                                                   "fault_counts")}
            res["scenarios"][name] = row
        return res


def make_evaluator(cfg: dict[str, Any]) -> Ns3Detector:
    repo = find_repo(cfg)
    if repo is None:
        raise ProblemUnavailable(
            "ns3-agentic repo not found (set NS3_AGENTIC_PATH or run `python -m evalbench demo`, "
            "which clones it into third_party/)")
    return Ns3Detector(repo, cfg.get("train_split", "train"))
