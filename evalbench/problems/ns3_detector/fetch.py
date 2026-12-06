"""Locate or fetch the ns3-agentic repo at a pinned commit.

Lookup order: $NS3_AGENTIC_PATH, then third_party/ns3-agentic. `ensure_repo`
clones https://github.com/Praso28/ns3-agentic into third_party/ and checks out
the pinned commit when neither exists.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REPO_URL = "https://github.com/Praso28/ns3-agentic.git"
PINNED_COMMIT = "4cd8b68dec87cf6eeb0386e1ff0c836b95d7c382"
DEFAULT_DIR = ROOT / "third_party" / "ns3-agentic"


def find_repo(cfg: dict | None = None) -> Path | None:
    for cand in (os.environ.get("NS3_AGENTIC_PATH"), (cfg or {}).get("repo_path"), DEFAULT_DIR):
        if cand and (Path(cand) / "src" / "agent" / "observer.py").exists():
            return Path(cand).resolve()
    return None


def repo_commit(path: Path) -> str | None:
    try:
        return subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:
        return None


def ensure_repo(cfg: dict | None = None) -> Path | None:
    found = find_repo(cfg)
    if found is not None:
        return found
    print(f"[evalbench] cloning {REPO_URL} @ {PINNED_COMMIT[:7]} into {DEFAULT_DIR}", flush=True)
    DEFAULT_DIR.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(["git", "clone", "--quiet", REPO_URL, str(DEFAULT_DIR)], check=True)
        subprocess.run(["git", "-C", str(DEFAULT_DIR), "checkout", "--quiet", PINNED_COMMIT], check=True)
    except Exception as exc:  # network down, git missing, ...
        print(f"[evalbench] could not fetch ns3-agentic: {exc}", flush=True)
        return None
    return find_repo(cfg)
