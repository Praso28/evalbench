"""Closed-loop check: run ns3-agentic's own `run_system` (detect -> act -> verify)
on its simulation engine with given thresholds, in a separate process.

Thresholds are injected by replacing `src.agent.main.Observer` with a version
bound to the given Thresholds (AgentCore builds `Observer()` with defaults and
has no parameter for it). Nothing else in the repo is changed. Ollama is off.
The simulation runner inside `run_system` always uses noise seed 7.

    python -m evalbench.problems.ns3_detector.closed_loop REPO SCENARIO THRESHOLDS_JSON
prints the run summary as JSON on the last line of stdout.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from functools import partial
from pathlib import Path


def run_closed_loop(repo: Path, scenario: Path, thresholds: dict[str, float]) -> dict:
    with tempfile.TemporaryDirectory() as tmp:  # run_system writes reports/ into the cwd
        env = dict(os.environ, OLLAMA_ENABLED="0", PYTHONPATH=os.pathsep.join(
            [str(Path(__file__).resolve().parents[3]), os.environ.get("PYTHONPATH", "")]))
        proc = subprocess.run(
            [sys.executable, "-m", "evalbench.problems.ns3_detector.closed_loop", str(repo),
             str(scenario.resolve()), json.dumps(thresholds)],
            cwd=tmp, env=env, capture_output=True, text=True, timeout=600)
        if proc.returncode != 0:
            raise RuntimeError(f"closed loop failed: {proc.stderr[-2000:]}")
        return json.loads(proc.stdout.strip().splitlines()[-1])


def _main(repo: str, scenario: str, thresholds_json: str) -> None:
    import logging

    os.environ["OLLAMA_ENABLED"] = "0"
    sys.path.insert(0, repo)
    import src.agent.main as agent_main
    from src.agent.observer import Observer
    from src.utils.config import Thresholds

    agent_main.Observer = partial(Observer, thresholds=Thresholds(**json.loads(thresholds_json)))
    import run  # ns3-agentic/run.py

    logging.disable(logging.CRITICAL)
    summary = run.run_system(scenario_path=scenario, engine="simulation")
    print(json.dumps(summary))


if __name__ == "__main__":
    _main(*sys.argv[1:4])
