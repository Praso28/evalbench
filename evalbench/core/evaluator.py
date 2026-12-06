"""Evaluator interface: candidate in, score and metrics out.

A candidate is a 1-D float vector in [lower, upper] (per coordinate). Higher
score is better. `evaluate` must be a pure function of (candidate, seed) so
results can be cached and replayed exactly.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass
class EvalResult:
    score: float
    valid: bool
    metrics: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {"score": self.score, "valid": self.valid, "metrics": self.metrics}

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "EvalResult":
        return cls(score=d["score"], valid=d["valid"], metrics=d.get("metrics", {}))


class Evaluator(ABC):
    #: Stable id, part of the cache key.
    problem_id: str = "abstract"
    #: Bump when evaluation semantics change, so old cache entries are not reused.
    version: str = "0"

    @property
    @abstractmethod
    def dim(self) -> int: ...

    @property
    @abstractmethod
    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        """(lower, upper) arrays of shape (dim,)."""

    @abstractmethod
    def evaluate(self, candidate: np.ndarray, seed: int = 0) -> EvalResult: ...

    def baseline(self) -> np.ndarray | None:
        """Optional reference candidate (e.g. the shipped default parameters)."""
        return None
