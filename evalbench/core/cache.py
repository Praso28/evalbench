"""On-disk evaluation cache.

Key = sha256(problem_id, version, seed, candidate as float64 bytes). Each writer
appends to its own JSONL file (one per tag) so parallel processes never
interleave lines; all files in the directory are read on start.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from evalbench.core.evaluator import EvalResult, Evaluator


def cache_key(problem_id: str, version: str, seed: int, candidate: np.ndarray) -> str:
    h = hashlib.sha256()
    h.update(f"{problem_id}|{version}|{seed}|".encode())
    h.update(np.ascontiguousarray(candidate, dtype=np.float64).tobytes())
    return h.hexdigest()


class CachedEvaluator:
    """Wraps an Evaluator. `cache_dir=None` keeps the cache in memory only."""

    def __init__(self, evaluator: Evaluator, cache_dir: str | Path | None = None, tag: str = "default"):
        self.evaluator = evaluator
        self.hits = 0
        self.misses = 0
        self._mem: dict[str, dict] = {}
        self._path: Path | None = None
        if cache_dir is not None:
            safe_id = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in evaluator.problem_id)
            d = Path(cache_dir) / f"{safe_id}-v{evaluator.version}"
            d.mkdir(parents=True, exist_ok=True)
            for f in sorted(d.glob("*.jsonl")):
                for line in f.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        rec = json.loads(line)
                        self._mem[rec["key"]] = rec["result"]
            self._path = d / f"{tag}.jsonl"

    def evaluate(self, candidate: np.ndarray, seed: int = 0) -> tuple[EvalResult, bool]:
        """Returns (result, cache_hit)."""
        key = cache_key(self.evaluator.problem_id, self.evaluator.version, seed, candidate)
        if key in self._mem:
            self.hits += 1
            return EvalResult.from_dict(self._mem[key]), True
        self.misses += 1
        res = self.evaluator.evaluate(candidate, seed)
        d = res.to_dict()
        self._mem[key] = d
        if self._path is not None:
            with self._path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"key": key, "result": d}) + "\n")
        return res, False
