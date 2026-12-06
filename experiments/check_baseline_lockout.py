"""Does a slow non-fault drift lock the ns3-agentic Observer's baseline?

The Observer only adds non-flagged samples to its baseline window, so a drift
could in principle freeze the baseline after the first false alarm. This runs
fault-free 180-step episodes through the repo's own Observer (default
thresholds) with evalbench's drift transform and counts false alarms.

    python experiments/check_baseline_lockout.py
"""

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evalbench.problems.ns3_detector.fetch import find_repo  # noqa: E402
from evalbench.problems.ns3_detector.stress import apply_stress  # noqa: E402

repo = find_repo()
sys.path.insert(0, str(repo))
from src.agent.observer import Observer  # noqa: E402
from src.collector.parser import parse_raw_record  # noqa: E402
from src.simulation.scenario_runner import ScenarioRunner  # noqa: E402
from src.utils.config import Thresholds  # noqa: E402

f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
json.dump({"name": "healthy", "duration": 180, "events": []}, f)
f.close()
for drift in (0.15, 0.3, 0.6):
    for seed in range(3):
        raw = list(ScenarioRunner(f.name, seed=seed).iter_raw_metrics())
        recs = [parse_raw_record(r) for r in apply_stress(raw, {"scales": {}, "drift": drift})]
        obs = Observer(thresholds=Thresholds())
        flags = [obs.observe(r)["anomaly"] for r in recs]
        first = next((t for t, a in enumerate(flags) if a), None)
        after = None if first is None else round(sum(flags[first:]) / len(flags[first:]), 3)
        print(f"drift {drift:+.2f} seed {seed}: false alarms {sum(flags)}/180, first at {first}, "
              f"share flagged from the first one on {after}")
os.unlink(f.name)
